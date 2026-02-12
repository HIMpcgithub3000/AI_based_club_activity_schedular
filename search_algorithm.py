# search_algorithm.py
"""
Simplified A* implementation for scheduling alternatives.
"""

import heapq
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
from knowledge_base import KnowledgeBase
from inference_engine import SchedulingInferenceEngine
from astar_visualizer import SearchNode, VisualSearchLogger
from openrouter_client import fetch_deepseek_explanation
import os

class AlternativeSlotFinder:
    def __init__(self, kb: KnowledgeBase):
        self.kb = kb
        self.inference_engine = SchedulingInferenceEngine(kb)
        self.visual_logger = VisualSearchLogger()

    def find_alternatives(self,
                          original_request: Dict,
                          max_alternatives: int = 5,
                          search_days: int = 3,
                          same_venue_preferred: bool = True,
                          visualize: bool = False
                          ) -> Tuple[List[Tuple[Dict,int,List[str]]], Optional[Dict]]:

        if visualize:
            self.visual_logger.enable()
        else:
            self.visual_logger.disable()

        # generate candidates
        candidates = self._generate_candidate_slots(original_request, search_days, same_venue_preferred)

        # priority queue: (f_cost, counter, node)
        pq = []
        counter = 0
        visited = set()
        alternatives: List[Tuple[Dict,int,List[str]]] = []

        # Add initial candidates
        for c in candidates:
            g = self._calculate_g_cost(original_request, c)
            h = self._calculate_h_cost(c)
            # compute soft_penalty roughly
            soft_penalty = 0
            # small soft: non-prime hours
            prime_s, prime_e = self.kb.rules['soft_constraints']['prime_hours']
            if not (prime_s <= c['start'].hour < prime_e):
                soft_penalty += self.kb.rules['soft_constraints']['non_prime_penalty'] if 'non_prime_penalty' in self.kb.rules['soft_constraints'] else 5
            node = SearchNode(c, g, h, soft_penalty)
            # validate hard constraints
            is_valid, conflicts, warnings = self.inference_engine.validate_request(c)
            if is_valid:
                heapq.heappush(pq, (node.f_cost, counter, node))
                counter += 1
                self.visual_logger.log_node_added_to_open(node)
            else:
                # still add node to viz as conflict
                self.visual_logger.log_conflict_detected(node, conflicts)

        iteration = 0
        max_iterations = 1000

        while pq and len(alternatives) < max_alternatives and iteration < max_iterations:
            iteration += 1
            f, _, current = heapq.heappop(pq)
            key = (current.event['venue'], current.event['start'])
            # skip if visited
            if key in visited:
                continue
            visited.add(key)
            # expand
            self.visual_logger.log_node_expansion(current)
            # double-check validity
            is_valid, conflicts, warnings = self.inference_engine.validate_request(current.event)
            if is_valid:
                # we found one
                alternatives.append((current.event, current.f_cost, warnings))
                # log solution if it's first (for viz)
                if len(alternatives) == 1:
                    self.visual_logger.log_solution_found(current)
                else:
                    # mark closed anyway
                    self.visual_logger.log_node_moved_to_closed(current)
                # optionally continue to find more
                continue
            else:
                # mark conflict and move to closed so it is shown
                self.visual_logger.log_conflict_detected(current, conflicts)
                self.visual_logger.log_node_moved_to_closed(current)

            # generate neighbor candidates: shift +/- granularity and change venue
            step_minutes = self.kb.rules['hard_constraints']['time_granularity']
            duration = int((current.event['end'] - current.event['start']).total_seconds() / 60)
            # time shifts
            for delta in (-step_minutes, step_minutes):
                ns = current.event['start'] + timedelta(minutes=delta)
                ne = ns + timedelta(minutes=duration)
                cand = current.event.copy()
                cand['start'] = ns
                cand['end'] = ne
                # uniqueness key
                k2 = (cand['venue'], cand['start'])
                if k2 in visited:
                    continue
                g2 = self._calculate_g_cost(original_request, cand) + current.g_cost
                h2 = self._calculate_h_cost(cand)
                soft2 = 0
                node2 = SearchNode(cand, g2, h2, soft2)
                is_valid2, conflicts2, warnings2 = self.inference_engine.validate_request(cand)
                if is_valid2:
                    heapq.heappush(pq, (node2.f_cost, counter, node2))
                    counter += 1
                    self.visual_logger.log_node_added_to_open(node2)
                else:
                    self.visual_logger.log_conflict_detected(node2, conflicts2)

            # other venues same time
            for v_id in self.kb.venues.keys():
                if v_id == current.event['venue']:
                    continue
                cand = current.event.copy()
                cand['venue'] = v_id
                k2 = (cand['venue'], cand['start'])
                if k2 in visited:
                    continue
                g2 = self._calculate_g_cost(original_request, cand) + current.g_cost
                h2 = self._calculate_h_cost(cand)
                node2 = SearchNode(cand, g2, h2, 0)
                is_valid2, conflicts2, warnings2 = self.inference_engine.validate_request(cand)
                if is_valid2:
                    heapq.heappush(pq, (node2.f_cost, counter, node2))
                    counter += 1
                    self.visual_logger.log_node_added_to_open(node2)
                else:
                    self.visual_logger.log_conflict_detected(node2, conflicts2)

        # sort alternatives by cost
        alternatives.sort(key=lambda x: x[1])
        viz_data = self.visual_logger.get_visualization_data() if self.visual_logger.enabled else None
        return alternatives, viz_data

    def _generate_candidate_slots(self, original: Dict, search_days: int, same_venue_preferred: bool) -> List[Dict]:
        candidates = []
        duration_mins = int((original['end'] - original['start']).total_seconds() / 60)
        orig_date = original['start'].date()

        venues_to_search = [original['venue']] if same_venue_preferred else list(self.kb.venues.keys())
        # add similar capacity venues
        if same_venue_preferred:
            orig_cap = self.kb.venues[original['venue']]['capacity']
            for v,k in self.kb.venues.items():
                if v != original['venue'] and k['capacity'] >= original.get('expected_attendance',0):
                    venues_to_search.append(v)

        for day_offset in range(0, search_days+1):
            date = orig_date + timedelta(days=day_offset)
            for v in venues_to_search:
                venue = self.kb.venues[v]
                is_weekend = date.weekday() in (5,6)
                start_hour = venue['open_time']
                end_hour = venue['weekend_close_time'] if is_weekend else venue['close_time']
                current = datetime.combine(date, start_hour)
                end_dt = datetime.combine(date, end_hour)
                gran = self.kb.rules['hard_constraints']['time_granularity']
                while current + timedelta(minutes=duration_mins) <= end_dt:
                    cand = original.copy()
                    cand['start'] = current
                    cand['end'] = current + timedelta(minutes=duration_mins)
                    cand['venue'] = v
                    candidates.append(cand)
                    current += timedelta(minutes=gran)
        return candidates

    def _calculate_g_cost(self, original: Dict, candidate: Dict) -> int:
        cost = 0
        time_diff_hours = abs((candidate['start'] - original['start']).total_seconds())/3600.0
        cost += int(time_diff_hours*10)
        if candidate['venue'] != original['venue']:
            cost += 20
        if candidate['start'].date() != original['start'].date():
            day_diff = abs((candidate['start'].date() - original['start'].date()).days)
            cost += day_diff*15
        return cost

    def _calculate_h_cost(self, candidate: Dict) -> int:
        cost = 0
        # heuristic: more events on that day in venue -> higher cost
        venue_events = self.kb.get_events_by_venue(candidate['venue'], candidate['start'])
        cost += len(venue_events)*2
        hour = candidate['start'].hour
        if hour > 15:
            cost += 5
        if candidate['start'].weekday() in (5,6):
            cost += 8
        return cost

    def generate_explanation(self, original: Dict, alternative: Dict, cost: int, warnings: List[str]) -> str:
        """Generate short human-friendly explanation for an alternative.
        Use OpenRouter Deepseek model if OPENROUTER_API_KEY is set; fall back to a
        local explanation otherwise.
        """
        # Try OpenRouter if key is present
        if os.environ.get("OPENROUTER_API_KEY"):
            try:
                return fetch_deepseek_explanation(original, alternative)
            except Exception:
                # ignore and fall back
                pass

        parts = []
        if alternative['start'] != original['start']:
            delta = alternative['start'] - original['start']
            days = delta.days
            hours = delta.seconds // 3600
            if days > 0:
                parts.append(f"moved {days} day(s) later")
            elif days < 0:
                parts.append(f"moved {abs(days)} day(s) earlier")
            if hours:
                parts.append(f"time shifted to {alternative['start'].strftime('%H:%M')}-{alternative['end'].strftime('%H:%M')}")

        if alternative.get('venue') != original.get('venue'):
            parts.append(f"venue changed from {original.get('venue')} to {alternative.get('venue')}")

        if cost < 30:
            quality = "Excellent alternative"
        elif cost < 60:
            quality = "Good alternative"
        elif cost < 100:
            quality = "Acceptable alternative"
        else:
            quality = "Distant alternative"

        explanation = f"{quality}: " + (", ".join(parts) if parts else "minor adjustments")
        if warnings:
            explanation += "\nSoft notes: " + ", ".join(warnings)

        return explanation

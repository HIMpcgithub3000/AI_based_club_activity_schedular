# inference_engine.py
from datetime import timedelta
from typing import Tuple, List, Dict
from knowledge_base import KnowledgeBase

class SchedulingInferenceEngine:
    """
    Simple inference engine that validates hard constraints and computes soft warnings.
    """

    def __init__(self, kb: KnowledgeBase):
        self.kb = kb

    def validate_request(self, request: Dict) -> Tuple[bool, List[str], List[str]]:
        """
        Validate the request against hard rules.
        Returns: (is_valid, conflict_messages, soft_warnings)
        """
        conflicts = []
        warnings = []

        # Hard constraint: operating hours
        venue = self.kb.venues.get(request['venue'])
        if not venue:
            conflicts.append("Requested venue does not exist")
            return False, conflicts, warnings

        start = request['start']
        end = request['end']
        # determine allowed closing
        is_weekend = start.weekday() in (5,6)
        close_time = venue['weekend_close_time'] if is_weekend else venue['close_time']
        open_time = venue['open_time']
        # combine to datetime compare via time objects
        if start.time() < open_time or end.time() > close_time:
            conflicts.append("Requested time outside venue operating hours")

        # Hard constraint: capacity
        expected = request.get('expected_attendance', 0)
        cap = venue.get('capacity', 0)
        if expected > cap * self.kb.rules['hard_constraints']['capacity_utilization_limit']:
            conflicts.append("Expected attendance exceeds venue capacity")

        # Hard constraint: buffer between events in same venue
        buffer_mins = self.kb.rules['hard_constraints']['setup_buffer_min']
        existing_same_day = self.kb.get_events_by_venue(request['venue'], request['start'])
        for ev in existing_same_day:
            # check overlap with buffer
            # if ev.end + buffer > req.start OR req.end + buffer > ev.start -> conflict
            if (ev['end'] + timedelta(minutes=buffer_mins) > start) and (end + timedelta(minutes=buffer_mins) > ev['start']):
                conflicts.append(f"Venue already booked at overlapping time ({ev['start'].strftime('%H:%M')} - {ev['end'].strftime('%H:%M')})")
                break

        # Hard constraint: resource exclusivity (basic)
        for ev in self.kb.events:
            if ev['start'].date() != start.date():
                continue
            # any shared resource used overlapping?
            for res in request.get('resources', []):
                if res in ev.get('resources', []) and not (end <= ev['start'] or start >= ev['end']):
                    conflicts.append(f"Resource {res} is in use at that time")
                    break
            if conflicts:
                break

        # Soft warnings
        # same-club daily limit
        club_events_today = self.kb.get_events_by_club_on_day(request['club'], start.date())
        if len(club_events_today) >= self.kb.clubs[request['club']]['max_events_per_day']:
            warnings.append("Club has reached daily maximum events (soft)")

        # non-prime hour warning
        prime_start, prime_end = self.kb.rules['soft_constraints']['prime_hours']
        if not (prime_start <= start.hour < prime_end):
            warnings.append("Scheduled in non-prime hours (soft preference)")

        is_valid = len(conflicts) == 0
        return is_valid, conflicts, warnings

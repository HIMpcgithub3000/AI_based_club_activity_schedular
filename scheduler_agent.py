# scheduler_agent.py

from datetime import datetime
from typing import Dict, Any
from knowledge_base import KnowledgeBase
from search_algorithm import AlternativeSlotFinder
from llm_conflict_summary import ConflictSummarizer


class SchedulingAgent:
    def __init__(self):
        # LLM summarizer (uses OpenRouter when configured via OPENROUTER_API_KEY)
        self.conflict_summarizer = ConflictSummarizer()

        self.kb = KnowledgeBase()
        self.finder = AlternativeSlotFinder(self.kb)

        # UI Metrics
        self.total_requests_processed = 0
        self.scheduled_events = 0
        self.conflicts_detected = 0

    def get_performance_report(self) -> Dict[str, Any]:
        total = self.total_requests_processed
        success_rate = (self.scheduled_events / total * 100) if total > 0 else 100.0
        
        return {
            'total_requests_processed': total,
            'success_rate': f"{success_rate:.1f}%",
            'current_scheduled_events': len(self.kb.events),
            'conflicts_detected': self.conflicts_detected
        }

    # ==========================================================
    # MAIN LOGIC USED BY STREAMLIT
    # ==========================================================
    def process_request(self, request: Dict, visualize: bool = True) -> Dict:

        self.total_requests_processed += 1

        # Ensure ID + basic fields
        request = request.copy()
        request.setdefault('id', f"REQ_{self.total_requests_processed}")
        request.setdefault('resources', [])

        # ----------- FIRST: Rule-based validation -----------
        is_valid, conflicts, warnings = (
            self.finder.inference_engine.validate_request(request)
        )

        timestamp = datetime.now().isoformat()

        # ------------------------------------------------------
        # CASE 1 — APPROVED (NO CONFLICTS)
        # ------------------------------------------------------
        if is_valid:
            self.kb.add_event(request)
            self.scheduled_events += 1

            return {
                'decision': 'APPROVE',
                'message': 'Event scheduled successfully',
                'original_request': {
                    'date': request['start'].date().isoformat(),
                    'time': f"{request['start'].strftime('%H:%M')} - {request['end'].strftime('%H:%M')}",
                    'venue': request['venue']
                },
                'warnings': warnings,
                'timestamp': timestamp
            }

        # ------------------------------------------------------
        # CASE 2 — CONFLICT (RUN A*)
        # ------------------------------------------------------
        self.conflicts_detected += 1

        alternatives, viz_data = self.finder.find_alternatives(
            request,
            max_alternatives=5,
            visualize=visualize
        )

        # Format A* alternatives for UI
        formatted_alts = []
        for alt_event, cost, alt_warnings in alternatives:
            formatted_alts.append({
                'date': alt_event['start'].date().isoformat(),
                'time': f"{alt_event['start'].strftime('%H:%M')} - {alt_event['end'].strftime('%H:%M')}",
                'venue': alt_event['venue'],
                'quality_score': cost,
                'notes': alt_warnings
            })

        # ======================================================
        # ⭐ ADDING LLM SUMMARY (GROK API)
        # ======================================================
        summary = self.conflict_summarizer.summarize_conflicts(
            conflicts=conflicts,
            alternatives=[
                {
                    "date": alt_event['start'].strftime('%Y-%m-%d'),
                    "time": f"{alt_event['start'].strftime('%H:%M')}-{alt_event['end'].strftime('%H:%M')}",
                    "venue": alt_event['venue']
                }
                for alt_event, _, _ in alternatives
            ]
        )

        # ======================================================
        # FINAL REJECT RESPONSE
        # ======================================================
        return {
            'decision': 'REJECT',
            'message': 'Conflict detected with the requested slot',
            'conflicts': conflicts,
            'visualization_data': viz_data,
            'alternatives': formatted_alts,
            'timestamp': timestamp,
            'original_request': {
                'date': request['start'].date().isoformat(),
                'time': f"{request['start'].strftime('%H:%M')} - {request['end'].strftime('%H:%M')}",
                'venue': request['venue']
            },
            'warnings': warnings,
            'llm_summary': summary     # 🔥 NEW FIELD ADDED HERE
        }

    # ==========================================================
    # Helper Functions (used by tabs)
    # ==========================================================
    def get_schedule_view(self, venue=None, club=None, date=None):
        events = self.kb.events
        results = []

        for e in events:
            if venue and e['venue'] != venue:
                continue
            if club and e['club'] != club:
                continue
            if date and e['start'].date() != date.date():
                continue
            results.append(e)

        return results

    def export_schedule(self):
        out = []
        for e in self.kb.events:
            out.append(
                f"{e['start'].date().isoformat()} "
                f"{e['start'].strftime('%H:%M')}-{e['end'].strftime('%H:%M')} | "
                f"{e['title']} | {e['club']} | {e['venue']}"
            )
        return "\n".join(out)

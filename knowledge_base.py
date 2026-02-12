# knowledge_base.py
from datetime import time, datetime
from typing import Dict, List

class KnowledgeBase:
    def __init__(self):
        # Venues: id -> info
        self.venues: Dict[str, Dict] = {
            "Auditorium_A": {
                "id": "Auditorium_A",
                "name": "Auditorium A",
                "capacity": 250,
                "supported_layouts": ["theatre", "conference"],
                "open_time": time(9,0),
                "close_time": time(17,0),
                "weekend_close_time": time(23,30),
                "location": "Main Block"
            },
            "Seminar_Hall_B": {
                "id": "Seminar_Hall_B",
                "name": "Seminar Hall B",
                "capacity": 120,
                "supported_layouts": ["classroom","theatre"],
                "open_time": time(9,0),
                "close_time": time(17,0),
                "weekend_close_time": time(22,0),
                "location": "Block B"
            },
            "Lab_C": {
                "id": "Lab_C",
                "name": "Computer Lab C",
                "capacity": 40,
                "supported_layouts": ["lab"],
                "open_time": time(9,0),
                "close_time": time(17,0),
                "weekend_close_time": time(20,0),
                "location": "Block C"
            }
        }

        # Clubs
        self.clubs: Dict[str, Dict] = {
            "Tech_Club": {"id":"Tech_Club","name":"Tech Club","priority_level":2,"max_events_per_day":2, "preferred_venues":["Seminar_Hall_B"]},
            "Drama_Club": {"id":"Drama_Club","name":"Drama Club","priority_level":1,"max_events_per_day":2, "preferred_venues":["Auditorium_A"]},
            "Photography_Club": {"id":"Photography_Club","name":"Photography Club","priority_level":1,"max_events_per_day":2, "preferred_venues":["Seminar_Hall_B"]}
        }

        # Resources
        self.resources: Dict[str, Dict] = {
            "proj-1": {"name":"Projector 1"},
            "mic-1": {"name":"Mic Set 1"},
            "whiteboard-1": {"name":"Whiteboard"}
        }

        # Rules
        self.rules = {
            "hard_constraints": {
                "time_granularity": 30,  # minutes
                "setup_buffer_min": 20,  # minutes
                "capacity_utilization_limit": 0.95
            },
            "soft_constraints": {
                "prime_hours": (10, 16),  # prefer between 10 and 16
                "same_club_gap_mins": 120,
                "underutilization_penalty": 8,
                "non_prime_penalty": 5
            }
        }

        # Events store (list of event dicts)
        self.events: List[Dict] = []
        # for quick querying we keep events as list; helper methods below

    def add_event(self, event: Dict):
        self.events.append(event)

    def get_events_by_venue(self, venue_id: str, for_datetime: datetime = None):
        """Return events in same venue on same day (if for_datetime given)"""
        if for_datetime is None:
            return [e for e in self.events if e['venue']==venue_id]
        day = for_datetime.date()
        return [e for e in self.events if e['venue']==venue_id and e['start'].date()==day]

    def get_events_by_club_on_day(self, club_id: str, day_date):
        return [e for e in self.events if e['club']==club_id and e['start'].date()==day_date]

    def list_venues(self):
        return list(self.venues.keys())

    def list_clubs(self):
        return list(self.clubs.keys())

import json
import uuid
import logging
from datetime import datetime
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

class CalendarManager:
    def __init__(self, file_path='calendar.json'):
        self.file_path = file_path
        self.events = self.load_events()

    def load_events(self) -> List[Dict]:
        try:
            with open(self.file_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            return []
        except json.JSONDecodeError:
            return []

    def save_events(self):
        try:
            with open(self.file_path, 'w') as f:
                json.dump(self.events, f, indent=4)
        except Exception as e:
            logger.error(f"Failed to save calendar events: {e}")

    def add_event(self, username: str, title: str, start: datetime, end: datetime) -> str:
        event_id = str(uuid.uuid4())
        event = {
            "id": event_id,
            "username": username,
            "title": title,
            "start": start.isoformat(),
            "end": end.isoformat()
        }
        self.events.append(event)
        self.save_events()
        return event_id

    def remove_event(self, event_id: str) -> bool:
        initial_len = len(self.events)
        self.events = [e for e in self.events if e['id'] != event_id]
        if len(self.events) < initial_len:
            self.save_events()
            return True
        return False

    def get_events_by_month(self, year: int, month: int) -> List[Dict]:
        month_events = []
        for event in self.events:
            try:
                start_dt = datetime.fromisoformat(event['start'])
                if start_dt.year == year and start_dt.month == month:
                    month_events.append(event)
            except ValueError:
                continue
        
        # Sort by start time
        month_events.sort(key=lambda x: x['start'])
        return month_events

    def get_all_events(self) -> List[Dict]:
        # Sort by start time
        self.events.sort(key=lambda x: x['start'])
        return self.events

    def get_events_by_date(self, date: datetime.date) -> List[Dict]:
        day_events = []
        for event in self.events:
            try:
                start_dt = datetime.fromisoformat(event['start'])
                if start_dt.date() == date:
                    day_events.append(event)
            except ValueError:
                continue
        
        # Sort by start time
        day_events.sort(key=lambda x: x['start'])
        return day_events

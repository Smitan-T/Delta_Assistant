import datetime
import time
import threading
import re

class AlarmManager:
    def __init__(self):
        self.alarms = []
        self.lock = threading.Lock()

    def add_alarm(self, time_str, message=None):
        """
        Adds an alarm.
        time_str formats supported:
        - "5:00 PM" / "5:00 pm"
        - "17:00"
        - "in 10 minutes"
        - "10 minutes from now"
        """
        try:
            now = datetime.datetime.now()
            alarm_time = None
            time_str = time_str.lower().strip()
            
            # Check for relative time
            relative_match = re.search(r'(\d+)\s*(minute|hour|second)s?', time_str)
            if "in " in time_str or "from now" in time_str or "for " in time_str:
                if relative_match:
                    amount = int(relative_match.group(1))
                    unit = relative_match.group(2)
                    
                    if "minute" in unit:
                        alarm_time = now + datetime.timedelta(minutes=amount)
                    elif "hour" in unit:
                        alarm_time = now + datetime.timedelta(hours=amount)
                    elif "second" in unit:
                        alarm_time = now + datetime.timedelta(seconds=amount)
                    
                    # Round to nearest second
                    alarm_time = alarm_time.replace(microsecond=0)
            
            if not alarm_time:
                # Try parsing with AM/PM
                try:
                    parsed_time = datetime.datetime.strptime(time_str, "%I:%M %p")
                    alarm_time = now.replace(hour=parsed_time.hour, minute=parsed_time.minute, second=0, microsecond=0)
                except ValueError:
                    # Try parsing 24-hour format
                    try:
                        parsed_time = datetime.datetime.strptime(time_str, "%H:%M")
                        alarm_time = now.replace(hour=parsed_time.hour, minute=parsed_time.minute, second=0, microsecond=0)
                    except ValueError:
                        return f"Could not understand time format: {time_str}. Try '5:00 PM' or 'in 10 minutes'."

            # If absolute alarm time is in the past, schedule for tomorrow
            # Only apply this logic if it wasn't a relative time (relative times are always future)
            if "in " not in time_str and "from now" not in time_str and "for " not in time_str:
                if alarm_time <= now:
                    alarm_time += datetime.timedelta(days=1)

            with self.lock:
                # Store tuple (time, message)
                self.alarms.append((alarm_time, message))
                # Sort alarms to always check the earliest one first
                self.alarms.sort(key=lambda x: x[0])
            
            msg_str = f" for '{message}'" if message else ""
            return f"Alarm set for {alarm_time.strftime('%I:%M %p')}{msg_str}."

        except Exception as e:
            return f"Error setting alarm: {e}"

    def check_alarms(self):
        """
        Checks if any alarms have triggered.
        Returns a list of triggered messages, or empty list.
        """
        triggered = []
        now = datetime.datetime.now()
        
        with self.lock:
            # Iterate copy to safely modify list
            for alarm_entry in self.alarms[:]:
                alarm_time, message = alarm_entry
                if now >= alarm_time:
                    msg_str = f"Reminder: {message}" if message else f"Alarm for {alarm_time.strftime('%I:%M %p')} is ringing!"
                    triggered.append(msg_str)
                    self.alarms.remove(alarm_entry)
        
        return triggered

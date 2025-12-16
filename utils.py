import datetime
import re

def get_current_week():
    start_date = datetime.date(2025, 9, 1)
    today = datetime.date.today()
    
    days_diff = (today - start_date).days
    if days_diff < 0:
        return "1"
    
    week_number = (days_diff // 7) + 1
    return "1" if week_number % 2 == 1 else "2"

def get_week_type_by_date(date):
    start_date = datetime.date(2025, 9, 1)
    days_diff = (date - start_date).days
    
    if days_diff < 0:
        return "1"
    
    week_number = (days_diff // 7) + 1
    return "1" if week_number % 2 == 1 else "2"

def get_tomorrow_week_type():
    today = datetime.date.today()
    tomorrow = today + datetime.timedelta(days=1)
    
    if today.weekday() == 6:
        current = get_current_week()
        return "2" if current == "1" else "1"
    
    return get_week_type_by_date(tomorrow)

def parse_day_input(day_text):
    day_map = {
        "понедельник": "monday", "пн": "monday",
        "вторник": "tuesday", "вт": "tuesday",
        "среда": "wednesday", "ср": "wednesday",
        "четверг": "thursday", "чт": "thursday",
        "пятница": "friday", "пт": "friday",
        "суббота": "saturday", "сб": "saturday",
        "воскресенье": "sunday", "вс": "sunday",
        "monday": "monday", "mon": "monday",
        "tuesday": "tuesday", "tue": "tuesday",
        "wednesday": "wednesday", "wed": "wednesday",
        "thursday": "thursday", "thu": "thursday",
        "friday": "friday", "fri": "friday",
        "saturday": "saturday", "sat": "saturday",
        "sunday": "sunday", "sun": "sunday"
    }
    
    return day_map.get(day_text.lower().strip())

def validate_group_number(group_number):
    return re.match(r'^\d{4}$', str(group_number)) is not None
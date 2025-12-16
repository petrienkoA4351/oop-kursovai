import requests
from config import API_BASE_URL, SCHEDULE_ENDPOINT
from utils import get_current_week

class ScheduleAPI:
    @staticmethod
    def get_schedule(group_number, week_type=None, day=None):
        try:
            url = f"{API_BASE_URL}{SCHEDULE_ENDPOINT}"
            
            params = {"groupNumber": group_number}
            
            if week_type:
                params["week"] = [week_type]
            
            if day:
                day_mapping = {
                    "monday": "MON",
                    "tuesday": "TUE", 
                    "wednesday": "WED",
                    "thursday": "THU",
                    "friday": "FRI",
                    "saturday": "SAT",
                    "sunday": "SUN"
                }
                api_day = day_mapping.get(day)
                if api_day:
                    params["weekDay"] = [api_day]
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code != 200:
                return None
            
            return response.json()
            
        except Exception as e:
            print(f"Ошибка API: {e}")
            return None

    @staticmethod
    def format_schedule_for_day(data, day_abbr):
        if not data or not isinstance(data, dict):
            return "Ошибка получения расписания."
        
        day_num_mapping = {
            "MON": "0", "TUE": "1", "WED": "2",
            "THU": "3", "FRI": "4", "SAT": "5", "SUN": "6"
        }
        
        day_number = day_num_mapping.get(day_abbr)
        if not day_number:
            return "Неверный день недели."
        
        for group_data in data.values():
            if "days" not in group_data:
                continue
            
            days_data = group_data["days"]
            day_info = days_data.get(day_number)
            
            if not day_info:
                return "Занятий нет."
            
            lessons = day_info.get("lessons", [])
            if not lessons:
                return "Занятий нет."
            
            day_name = day_info.get("name", f"День {day_number}")
            formatted = [f"{day_name}:"]
            
            for i, lesson in enumerate(lessons, 1):
                start_time = lesson.get("start_time", "")
                end_time = lesson.get("end_time", "")
                time = f"{start_time}-{end_time}" if start_time and end_time else "—"
                
                subject = lesson.get("name", "—")
                classroom = lesson.get("room", "—")
                teacher = lesson.get("teacher", "—")
                
                formatted.append(f"{i}. {time} - {subject}")
                if classroom and classroom != "—":
                    formatted.append(f"   Аудитория: {classroom}")
                if teacher and teacher != "—":
                    formatted.append(f"   Преподаватель: {teacher}")
                
                subject_type = lesson.get("subjectType", "")
                if subject_type:
                    formatted.append(f"   Тип: {subject_type}")
                
                formatted.append("")
            
            return "\n".join(formatted)
        
        return "Данные не найдены."

    @staticmethod
    def format_full_week(data):
        if not data or not isinstance(data, dict):
            return "Ошибка получения расписания."
        
        for group_data in data.values():
            if "days" not in group_data:
                continue
            
            days_data = group_data["days"]
            if not days_data:
                return "Расписания на неделю нет."
            
            formatted = []
            
            day_order = ["0", "1", "2", "3", "4", "5", "6"]
            
            for day_num in day_order:
                if day_num not in days_data:
                    continue
                
                day_info = days_data[day_num]
                lessons = day_info.get("lessons", [])
                
                if not lessons:
                    continue
                
                day_name = day_info.get("name", f"День {day_num}")
                formatted.append(f"\n{day_name}:")
                
                for i, lesson in enumerate(lessons, 1):
                    start_time = lesson.get("start_time", "")
                    end_time = lesson.get("end_time", "")
                    time = f"{start_time}-{end_time}" if start_time and end_time else "—"
                    
                    subject = lesson.get("name", "—")
                    classroom = lesson.get("room", "—")
                    teacher = lesson.get("teacher", "—")
                    
                    formatted.append(f"{i}. {time} - {subject}")
                    if classroom and classroom != "—":
                        formatted.append(f"   Аудитория: {classroom}")
                    if teacher and teacher != "—":
                        formatted.append(f"   Преподаватель: {teacher}")
                    
                    subject_type = lesson.get("subjectType", "")
                    if subject_type:
                        formatted.append(f"   Тип занятия: {subject_type}")
                    
                    formatted.append("")
            
            if formatted:
                return "\n".join(formatted)
        
        return "Расписание не найдено."

    @staticmethod
    def get_near_lesson(group_number):
        from datetime import datetime
        
        today_idx = datetime.now().weekday()
        today_en = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"][today_idx]
        
        week_type = get_current_week()
        data = ScheduleAPI.get_schedule(group_number, week_type, today_en)
        
        if data:
            current_time = datetime.now().strftime("%H:%M")
            nearest_lesson = None
            min_time_diff = float('inf')
            
            for group_data in data.values():
                if "days" not in group_data:
                    continue
                
                days_data = group_data["days"]
                day_info = days_data.get(str(today_idx))
                
                if not day_info:
                    continue
                
                lessons = day_info.get("lessons", [])
                
                for lesson in lessons:
                    start_time = lesson.get("start_time", "")
                    if not start_time:
                        continue
                    
                    if start_time >= current_time:
                        time_diff = (int(start_time[:2]) * 60 + int(start_time[3:5])) - \
                                    (int(current_time[:2]) * 60 + int(current_time[3:5]))
                        
                        if time_diff < min_time_diff and time_diff >= 0:
                            min_time_diff = time_diff
                            nearest_lesson = lesson
            
            if nearest_lesson:
                return {"lesson": nearest_lesson, "day": today_idx, "week": week_type}
        
        tomorrow_idx = (today_idx + 1) % 7
        tomorrow_en = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"][tomorrow_idx]
        
        if today_idx == 6:
            week_type = "2" if week_type == "1" else "1"
        
        data = ScheduleAPI.get_schedule(group_number, week_type, tomorrow_en)
        
        if data:
            for group_data in data.values():
                if "days" not in group_data:
                    continue
                
                days_data = group_data["days"]
                day_info = days_data.get(str(tomorrow_idx))
                
                if not day_info:
                    continue
                
                lessons = day_info.get("lessons", [])
                if lessons:
                    return {"lesson": lessons[0], "day": tomorrow_idx, "week": week_type}
        
        return None

    @staticmethod
    def format_near_lesson(data):
        if not data or "lesson" not in data:
            return "Ближайших занятий не найдено."
        
        lesson = data["lesson"]
        day_idx = data["day"]
        week_type = data["week"]
        
        day_names = ["ПОНЕДЕЛЬНИК", "ВТОРНИК", "СРЕДА", "ЧЕТВЕРГ", "ПЯТНИЦА", "СУББОТА", "ВОСКРЕСЕНЬЕ"]
        day_name = day_names[day_idx] if day_idx < len(day_names) else f"День {day_idx}"
        week_name = "нечётная" if week_type == "1" else "чётная"
        
        start_time = lesson.get("start_time", "")
        end_time = lesson.get("end_time", "")
        time = f"{start_time}-{end_time}" if start_time and end_time else "—"
        
        subject = lesson.get("name", "—")
        classroom = lesson.get("room", "—")
        teacher = lesson.get("teacher", "—")
        
        formatted = []
        formatted.append(f"{day_name}:")
        formatted.append(f"{time} - {subject}")

        
        if classroom and classroom != "—":
            formatted.append(f"Аудитория: {classroom}")
        if teacher and teacher != "—":
            formatted.append(f"Преподаватель: {teacher}")
        
        subject_type = lesson.get("subjectType", "")
        if subject_type:
            formatted.append(f"Тип занятия: {subject_type}")
        
        from datetime import datetime
        current_time = datetime.now().strftime("%H:%M")
        
        if start_time > current_time:
            start_minutes = int(start_time[:2]) * 60 + int(start_time[3:5])
            current_minutes = int(current_time[:2]) * 60 + int(current_time[3:5])
            minutes_left = start_minutes - current_minutes
            
            if minutes_left > 60:
                hours = minutes_left // 60
                minutes = minutes_left % 60
                formatted.append(f"Начнётся через: {hours}ч {minutes}мин")
            else:
                formatted.append(f"Начнётся через: {minutes_left} мин")
        
        return "\n".join(formatted)
import logging
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackContext
from config import BOT_TOKEN, DAYS_RU, DAYS_EN
from utils import get_current_week, get_tomorrow_week_type, validate_group_number, parse_day_input
from schedule_api import ScheduleAPI

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

def get_main_keyboard():
    keyboard = [
        [KeyboardButton("Ближайшее занятие")],
        [KeyboardButton("Сегодня"), KeyboardButton("Завтра")],
        [KeyboardButton("На неделю")],
        [KeyboardButton("Помощь")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

async def start(update: Update, context: CallbackContext):
    welcome_text = """
Привет! Я бот с расписанием ЛЭТИ.

📌 Как пользоваться:
1. Отправь номер группы (например, 4351)
2. Используй кнопки для быстрого доступа

📌 Кнопки:
• Ближайшее занятие
• Сегодня
• Завтра
• На неделю

📌 Команды:
/today 4351 - расписание на сегодня
/tomorrow 4351 - расписание на завтра
/all 4351 - расписание на всю неделю
/near_lesson 4351 - ближайшее занятие

📌 Узнать расписание на любой день:
Сообщение формата: день неделя группа
    
"""
    await update.message.reply_text(welcome_text, reply_markup=get_main_keyboard())

async def help_command(update: Update, context: CallbackContext):
    help_text = """
📖 Полная справка:

1. Сначала отправь номер группы
2. Используй кнопки для быстрого доступа или команды

📌 Кнопки:
• Ближайшее занятие - самое близкое занятие
• Сегодня - расписание на сегодня
• Завтра - расписание на завтра
• На неделю - всё расписание на неделю

📌 Команды:
/start - начать диалог
/help - получить справку
/today 4351 - расписание на сегодня
/tomorrow 4351 - расписание на завтра
/all 4351 - вся неделя
/near_lesson 4351 - ближайшее занятие

📌 Узнать расписание на любой день:
Формат: день неделя группа
Примеры:
• понедельник 1 4351  (пн 1 4351)
• вторник 2 4351     (вт 2 4351)
• воскресенье 1 4351 (вс 1 4351)

"""
    await update.message.reply_text(help_text)

async def handle_message(update: Update, context: CallbackContext):
    try:
        text = update.message.text.strip()
        
        if not text:
            return
        
        # Если это номер группы
        if text.isdigit() and validate_group_number(text):
            context.user_data["group"] = text
            await update.message.reply_text(f"Группа {text} сохранена!", reply_markup=get_main_keyboard())
            return
        
        # Формат: день неделя группа (например: понедельник 1 4351)
        parts = text.split()
        if len(parts) == 3:
            day_input = parse_day_input(parts[0])
            week_input = parts[1]
            group_number = parts[2]
            
            if not day_input:
                await update.message.reply_text("Неверный день недели. Используй: понедельник, вторник, ...")
                return
            
            if not validate_group_number(group_number):
                await update.message.reply_text("Неверный номер группы. Используй 4 цифры.")
                return
            
            if week_input not in ["1", "2"]:
                await update.message.reply_text("Неверный номер недели. Используй: 1 (нечётная) или 2 (чётная)")
                return
            
            # Сохраняем группу
            context.user_data["group"] = group_number
            
            # Конвертируем день в формат API
            day_mapping = {
                "monday": "MON", "tuesday": "TUE", "wednesday": "WED",
                "thursday": "THU", "friday": "FRI", "saturday": "SAT", "sunday": "SUN"
            }
            day_abbr = day_mapping.get(day_input, "MON")
            
            # Получаем расписание
            data = ScheduleAPI.get_schedule(group_number, week_input, day_input)
            formatted = ScheduleAPI.format_schedule_for_day(data, day_abbr)
            
            # Находим русское название дня
            day_ru = "понедельник"
            if day_input in DAYS_EN:
                day_ru = DAYS_RU[DAYS_EN.index(day_input)]
            
            week_name = "нечётная" if week_input == "1" else "чётная"
            await update.message.reply_text(f"{day_ru} ({week_name} неделя):\n\n{formatted}")
            return
        
        # Проверяем сохранённую группу
        if "group" not in context.user_data:
            await update.message.reply_text("Сначала отправь номер группы (например, 4351)")
            return
        
        group_number = context.user_data["group"]
        
        # Обработка кнопок
        if text == "Ближайшее занятие":
            data = ScheduleAPI.get_near_lesson(group_number)
            formatted = ScheduleAPI.format_near_lesson(data) if data else "Ошибка получения расписания."
            await update.message.reply_text(f"Ближайшее занятие:\n\n{formatted}")
        
        elif text == "Сегодня":
            from datetime import datetime
            today_idx = datetime.now().weekday()
            today_en = DAYS_EN[today_idx]
            week_type = get_current_week()

            day_mapping = {
                "monday": "MON", "tuesday": "TUE", "wednesday": "WED",
                "thursday": "THU", "friday": "FRI", "saturday": "SAT", "sunday": "SUN"
            }
            day_abbr = day_mapping.get(today_en, "MON")
    
            data = ScheduleAPI.get_schedule(group_number, week_type, today_en)
            formatted = ScheduleAPI.format_schedule_for_day(data, day_abbr)
    
            await update.message.reply_text(f"Сегодня ({DAYS_RU[today_idx]}, {week_type} неделя):\n\n{formatted}")

        elif text == "Завтра":
            from datetime import datetime, timedelta
            tomorrow = datetime.now() + timedelta(days=1)
            tomorrow_idx = tomorrow.weekday()
            tomorrow_en = DAYS_EN[tomorrow_idx]
            week_type = get_tomorrow_week_type()
            
            day_mapping = {
                "monday": "MON", "tuesday": "TUE", "wednesday": "WED",
                "thursday": "THU", "friday": "FRI", "saturday": "SAT", "sunday": "SUN"
            }
            day_abbr = day_mapping.get(tomorrow_en, "MON")
            
            data = ScheduleAPI.get_schedule(group_number, week_type, tomorrow_en)
            formatted = ScheduleAPI.format_schedule_for_day(data, day_abbr)
            
            await update.message.reply_text(f"Завтра ({DAYS_RU[tomorrow_idx]}, {week_type} неделя):\n\n{formatted}")
        
        elif text == "На неделю":
            week_type = get_current_week()
            data = ScheduleAPI.get_schedule(group_number, week_type)
            formatted = ScheduleAPI.format_full_week(data) if data else "Ошибка получения расписания."
            
            await update.message.reply_text(f"Вся неделя ({week_type} неделя):{formatted}")
        
        elif text == "Помощь":
            await help_command(update, context)
        
        else:
            await update.message.reply_text("Не понимаю команду. Нажми кнопку или напиши /help")
    
    except Exception as e:
        logger.error(f"Ошибка обработки сообщения: {e}")
        await update.message.reply_text("Произошла ошибка. Попробуйте позже.")

async def handle_command(update: Update, context: CallbackContext):
    try:
        text = update.message.text
        parts = text.split()
        
        if len(parts) < 2:
            if parts[0] == "/near_lesson" and "group" in context.user_data:
                group_number = context.user_data["group"]
                data = ScheduleAPI.get_near_lesson(group_number)
                formatted = ScheduleAPI.format_near_lesson(data) if data else "Ошибка получения расписания."
                await update.message.reply_text(f"Ближайшее занятие для группы {group_number}:\n\n{formatted}")
                return
            else:
                await update.message.reply_text("Укажи номер группы! Пример: /today 4351")
                return
        
        command = parts[0]
        group_number = parts[1]
        
        if not validate_group_number(group_number):
            await update.message.reply_text("Неверный номер группы. Используй 4 цифры.")
            return
        
        context.user_data["group"] = group_number
        
        from datetime import datetime, timedelta
        
        if command == "/today":
            today_idx = datetime.now().weekday()
            today_en = DAYS_EN[today_idx]
            week_type = get_current_week()
            
            day_mapping = {
                "monday": "MON", "tuesday": "TUE", "wednesday": "WED",
                "thursday": "THU", "friday": "FRI", "saturday": "SAT", "sunday": "SUN"
            }
            day_abbr = day_mapping.get(today_en, "MON")
            
            data = ScheduleAPI.get_schedule(group_number, week_type, today_en)
            formatted = ScheduleAPI.format_schedule_for_day(data, day_abbr)
            
            await update.message.reply_text(f"Сегодня ({DAYS_RU[today_idx]}, {week_type} неделя):\n\n{formatted}")
        
        elif command == "/tomorrow":
            tomorrow = datetime.now() + timedelta(days=1)
            tomorrow_idx = tomorrow.weekday()
            tomorrow_en = DAYS_EN[tomorrow_idx]
            week_type = get_tomorrow_week_type()
            
            day_mapping = {
                "monday": "MON", "tuesday": "TUE", "wednesday": "WED",
                "thursday": "THU", "friday": "FRI", "saturday": "SAT", "sunday": "SUN"
            }
            day_abbr = day_mapping.get(tomorrow_en, "MON")
            
            data = ScheduleAPI.get_schedule(group_number, week_type, tomorrow_en)
            formatted = ScheduleAPI.format_schedule_for_day(data, day_abbr)
            
            await update.message.reply_text(f"Завтра ({DAYS_RU[tomorrow_idx]}, {week_type} неделя):\n\n{formatted}")
        
        elif command == "/all":
            week_type = get_current_week()
            data = ScheduleAPI.get_schedule(group_number, week_type)
            formatted = ScheduleAPI.format_full_week(data) if data else "Ошибка получения расписания."
            
            await update.message.reply_text(f"Вся неделя ({week_type} неделя):{formatted}")
        
        elif command == "/near_lesson":
            data = ScheduleAPI.get_near_lesson(group_number)
            formatted = ScheduleAPI.format_near_lesson(data) if data else "Ошибка получения расписания."
            await update.message.reply_text(f"Ближайшее занятие для группы {group_number}:\n\n{formatted}")
        
        else:
            await update.message.reply_text("Неизвестная команда. Используй /help")
    
    except Exception as e:
        logger.error(f"Ошибка обработки команды: {e}")
        await update.message.reply_text("Произошла ошибка. Попробуйте позже.")

def main():
    application = Application.builder().token(BOT_TOKEN).build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("today", handle_command))
    application.add_handler(CommandHandler("tomorrow", handle_command))
    application.add_handler(CommandHandler("all", handle_command))
    application.add_handler(CommandHandler("near_lesson", handle_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    print("Бот запущен...")
    application.run_polling()

if __name__ == "__main__":
    main()
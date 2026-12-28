# Remind.py
import asyncio
import json
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from aiogram import Bot, Router
from aiogram.filters import Command
from aiogram.types import Message

from datebase import datebase as database

router = Router()

REMIND_FILE = "reminders_storage.json"

def load_reminders():
    if os.path.exists(REMIND_FILE):
        try:
            with open(REMIND_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                # Convert user_id keys back to int
                return {int(k): v for k, v in data.items()}
        except Exception:
            pass
    return {}

def save_reminders(data):
    with open(REMIND_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

# Structure of reminders_db:
# {
#    user_id: [
#       {
#           "name": str,
#           "surname": str,
#           "days_before": int,
#           "birthday_date": "DD-MM",
#           "notified_year": int | None
#       },
#       ...
#    ]
# }
reminders_db = load_reminders()

@router.message(Command("remind"))
async def cmd_remind(message: Message):
    if not message.from_user:
        return
        
    user_id = message.from_user.id
    if message.text:
        args = message.text.strip().split()
    
    # Format: /remind Name Surname days  OR  /remind Name - days
    if len(args) < 3:
        await message.answer(
            "<b>❌ Неверный формат команды!</b>\n\n"
            "Используйте: <code>/remind Имя Фамилия ДнейЗаранее</code>\n"
            "<i>Пример с фамилией:</i> <code>/remind Иван Иванов 3</code>\n"
            "<i>Пример без фамилии:</i> <code>/remind Иван - 5</code>",
            parse_mode="HTML"
        )
        return
        
    try:
        days_before = int(args[-1])
    except ValueError:
        await message.answer(
            "❌ Последним параметром должно быть число дней (например, <code>3</code>).",
            parse_mode="HTML"
        )
        return
        
    name = args[1]
    raw_surname = args[2] if len(args) > 3 else "-"
    surname = "" if raw_surname in "-/.,\\;:-*/!@#$%&()*-_~`" else raw_surname
    
    # Search for person in database across chats
    found = False
    person_birthday = None # "DD-MM"
    
    for chat_id, members in database.items():
        for (db_name, db_surname), (date_str, year_str) in members.items():
            # Match name and surname
            name_match = db_name.lower() == name.lower()
            surname_match = (db_surname.lower() == surname.lower()) or (not surname and not db_surname)
            if name_match and surname_match:
                found = True
                person_birthday = date_str
                break
        if found:
            break
            
    if not found:
        full_searched = f"{name} {surname}".strip() if surname else name
        await message.answer(
            f"❌ Человек <b>{full_searched}</b> не найден в базе данных.\n"
            "Сначала добавьте его с помощью команды <code>/date</code>.",
            parse_mode="HTML"
        )
        return
        
    # Add to reminders
    if user_id not in reminders_db:
        reminders_db[user_id] = []
        
    # Check if identical reminder already exists
    exists = False
    for rem in reminders_db[user_id]:
        if rem["name"].lower() == name.lower() and rem["surname"].lower() == surname.lower():
            rem["days_before"] = days_before
            rem["birthday_date"] = person_birthday
            exists = True
            break
            
    if not exists:
        reminders_db[user_id].append({
            "name": name,
            "surname": surname,
            "days_before": days_before,
            "birthday_date": person_birthday,
            "notified_year": None
        })
        
    save_reminders(reminders_db)
    
    full_name_str = f"{name} {surname}".strip() if surname else name
    await message.answer(
        f"✅ <b>Напоминание установлено!</b>\n"
        f"👤 Именинник: <b>{full_name_str}</b>\n"
        f"📅 День рождения: <b>{person_birthday}</b>\n"
        f"⏰ Напомнить за: <b>{days_before} дн.</b> до даты.",
        parse_mode="HTML"
    )

async def check_reminders(bot: Bot):
    while True:
        try:
            tz_moscow = ZoneInfo("Europe/Moscow")
            now = datetime.now(tz=tz_moscow)
            current_date_str = now.strftime("%d-%m")
            current_year = now.year
            
            # Parse current date to datetime for delta calculations
            current_date_obj = datetime.strptime(f"{current_date_str}-{current_year}", "%d-%m-%Y").date()
            
            for user_id, rem_list in reminders_db.items():
                for rem in rem_list:
                    b_day, b_month = map(int, rem["birthday_date"].split("-"))
                    
                    # Create birthday date object for current year
                    try:
                        bday_this_year = datetime(current_year, b_month, b_day, tzinfo=tz_moscow).date()
                    except ValueError:
                        continue # handle leap year edge cases if needed
                        
                    # If birthday already passed this year, look at next year
                    if bday_this_year < current_date_obj:
                        try:
                            bday_this_year = datetime(current_year + 1, b_month, b_day, tzinfo=tz_moscow).date()
                        except ValueError:
                            continue
                            
                    # Target notification date = birthday - days_before
                    notify_date = bday_this_year - timedelta(days=rem["days_before"])
                    
                    # Check if today is the notify date and we haven't notified for this birthday yet
                    if current_date_obj == notify_date:
                        last_notified_year = rem.get("notified_year")
                        if last_notified_year != bday_this_year.year:
                            full_name = f"{rem['name']} {rem['surname']}".strip() if rem['surname'] else rem['name']
                            text = (
                                f"⏰ <b>Напоминание о дне рождения!</b>\n"
                                f"Через <b>{rem['days_before']} дн.</b> ({rem['birthday_date']}) "
                                f"будет день рождения у <b>{full_name}</b>! 🎂"
                            )
                            try:
                                await bot.send_message(chat_id=user_id, text=text, parse_mode="HTML")
                                rem["notified_year"] = bday_this_year.year
                                save_reminders(reminders_db)
                            except Exception as e:
                                print(f"Ошибка отправки напоминания пользователю {user_id}: {e}")
        except Exception as e:
            print(f"Ошибка в check_reminders: {e}")
            
        # Check every 1 hour
        await asyncio.sleep(3600)

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.types.callback_query import CallbackQuery

from configur import ADMIN
from datebase import datebase
from saver import async_save_date

AD = ADMIN
db = datebase
router = Router()

@router.message(Command("remove"))
async def cmd_remove_person(message: Message):
    chat_id = message.chat.id
    if not message.text:
        return
        
    args = message.text.strip().split(maxsplit=3)
    if len(args) < 2:
        await message.answer(
            "<b>❌ Неверный формат!</b>\n"
            "Используйте: <code>/remove Имя Фамилия</code> или <code>/remove Имя -</code>",
            parse_mode="HTML"
        )
        return
        
    name = args[1]
    surname = args[2] if len(args) > 2 else ""
    if surname in "-/.,\\;:-*/!@#$%&()*-_~`":
        surname = ""
        
    if chat_id not in db or not db[chat_id]:
        await message.answer("❌ В этом чате нет записей в базе данных.")
        return
        
    # Find matching key
    target_key = None
    for (db_name, db_surname) in db[chat_id].keys():
        if db_name.lower() == name.lower() and (db_surname.lower() == surname.lower() or not surname):
            target_key = (db_name, db_surname)
            break
            
    if not target_key:
        await message.answer(f"❌ Запись для <b>{name} {surname}</b> не найдена.", parse_mode="HTML")
        return
        
    del db[chat_id][target_key]
    await async_save_date()
    
    await message.answer(
        f"✅ <b>Запись успешно удалена!</b>\n"
        f"Имя: {target_key[0]} {target_key[1]}",
        parse_mode="HTML"
    )

@router.callback_query(F.data == '/remove')
async def remove_person(callback: CallbackQuery):
    
    if not isinstance(callback.message , Message):
        await callback.answer('the Message is not available',
            show_alert=True)
        return
        
    message_text = callback.message.text
    chat_id = callback.message.chat.id
    name = None
    surname = None
    date = None

#"<b>Имя:</b> {name}\n<b>Фамилия:</b> {surname}\n<b>Дата рождения:</b> {str_date}-{str_year}\n"
    
    if( not message_text):
        return
    arr_text = message_text.split("\n")
    del arr_text[0]

    for len in arr_text :
        arr_info = len.split('</b>')
        if("<b>Имя:" in arr_info[0]):
            name = arr_info[1].strip()
        elif("<b>Дата рождения:" in arr_info[0]):
            date_arr = arr_info[1].strip().split('-')
            date = (f"{date_arr[0]}-{date_arr[1]}", f"{date_arr[2]}")
        elif("<b>Фамилия:" in arr_info[0]):
            surname = arr_info[1].strip()

    if((name , surname) not in db[chat_id]):
        await callback.answer("Record not found")
        return
    
    if (name and surname and chat_id):
        del db[chat_id][(name , surname)]
        await async_save_date()

    text = ""
    if (surname != "-"):
        text = (
            "<b>Record deleted</b>"
            f"<b>Name</b> {name}"
            f"<b>Surname</b> {surname}"
            
        )
        
    await callback.answer(text=text)
    
    

  
    
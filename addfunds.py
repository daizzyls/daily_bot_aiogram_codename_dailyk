# from aiogram import Router
# from aiogram.filters import Command
# from aiogram.types import InlineKeyboardButton, Message
# from aiogram.types.callback_query import CallbackQuery
# from aiogram.utils.keyboard import InlineKeyboardBuilder

# from Balance import Balance

# router = Router()

# # EUR
# # RUB
# # USD
# # BYN

# @router.message(Command("zp"))
# async def show_balance(message : Message ):
#     global Balance
    
#     if message.text:
      
#         type = message.text.split(" ",maxsplit=2)[2]
#         if(type):
            
            
#             salary = message.text.split(" ",maxsplit=2)[1]
#             Balance += int(salary)
        
        

#     if message:

#         builder = InlineKeyboardBuilder()
#         builder.add(InlineKeyboardButton(
#             text="add funds",
#             callback_data="/addfunds")
#         )
    
#         await message.answer(
#             text="",
#             reply_markup=builder.as_markup(),
#             parse_mode="HTML"
#         )
# finance.py
import json
import os

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from configur import ADMIN

router = Router()

DATA_FILE = "finance_storage.json"

def load_finance_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                # keys in json are strings, we convert chat_id keys to int
                data = json.load(f)
                return {int(k): v for k, v in data.items()}
        except Exception as e:
            print(e)
    return {}

def save_finance_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

# Structure per chat_id:
# {
#    "balance": float,
#    "currency": str,
#    "history": [{"type": "zp"|"spend", "amount": float, "desc": str, "date": str}],
#    "deposits": [{"initial": float, "rate": float, "months": int, "monthly_topup": float}]
# }
finance_db = load_finance_data()

def get_user_fin(user_id: int):
    if user_id not in finance_db:
        finance_db[user_id] = {
            "balance": 0.0,
            "currency": "BYN",
            "history": [],
            "deposits": []
        }
    return finance_db[user_id]

@router.message(Command("zp", "salary"))
async def cmd_zp(message: Message):
    user_id = None
    if message.text and message.from_user:
        user_id = message.from_user.id
        args = message.text.split(maxsplit=2)
    
    if len(args) < 2:
        await message.answer(
            "<b>Use:</b> <code>/zp count description</code>\n"
            "<i><b>Example:</b></i> <code>/zp 2500 I don't care if Pound drops, I'm still getting pounded</code>\n",
            parse_mode="HTML"
        )
        return
    
    try:
        amount = float(args[1].replace(',', '.'))
        default_desc = "I don't care if Pound drops, I'm still getting pounded"
        desc = 
    except ValueError:
        await message.answer("Incorrect format. Type number, example: <code>/zp 1500</code>", parse_mode="HTML")
        return
    if user_id:
        fin = get_user_fin(user_id)
        fin["balance"] += amount
        fin["history"].append({
            "type": "zp", 
            "amount": amount, 
            "desc": default_desc if user_id == ADMIN else desc
        })
        save_finance_data(finance_db)
    
    await message.answer(
        f"✔️🎉<b>SALARY is HERE !!!</b>💰\n"
        f"Amount: <code>+{amount}</code>\n"
        f"Description: <i>{desc}</i>\n"
        f"💰Current: <code>{fin['balance']:.2f}</code> BYN",
        parse_mode="HTML"
    )

@router.message(Command("spend", "expense", "minus", "трата"))
async def cmd_spend(message: Message):
    if not message.from_user:
        return
    user_id = message.from_user.id
    if message.text:
        args = message.text.split(maxsplit=2)
    
    if len(args) < 2:
        await message.answer(
            "<b>Money spending:</b>\n\n"
            "Use: <code>/spend amount description</code>\n"
            "<i>Пример:</i> <code>/spend 150.05 contraceptives (condoms)</code>",
            parse_mode="HTML"
        )
        return
        
    try:
        amount = float(args[1].replace(',', '.'))
    except ValueError:
        await message.answer(text=(
            "Incorrect amount format.\n "
            "Example: <code>/spend 9.99 Woman</code>")
            , parse_mode="HTML")
        return
        
    desc = args[2] if len(args) > 2 else "Condoms"
    
    fin = get_user_fin(user_id)
    fin["balance"] -= amount
    fin["history"].append({"type": "spend", "amount": amount, "desc": desc})
    save_finance_data(finance_db)
    
    await message.answer(
        f"<b>Spending seccessefuly written!</b>\n"
        f"Amount: <code>-{amount}</code>\n"
        f"Description: {desc}\n"
        f"💰Current: <code>{fin['balance']:.2f}</code>",
        parse_mode="HTML"
    )

@router.message(Command("balance", "bal", "баланс" , "балик "))
async def cmd_balance(message: Message):
    if not message.from_user:
        return
    user_id = message.from_user.id
    fin = get_user_fin(user_id)
    
    history_lines = []
    for item in fin["history"][-10:]: # last 10 operations
        sign = "+" if item["type"] == "zp" else "-"
        history_lines.append(f"{sign} {item['amount']} — {item['desc']}")
        
    hist_text = "\n".join(history_lines) if history_lines else "History is empty."
    
    await message.answer(
        f"<b>Finance state:</b>\n\n"
        f"<blockquote><b>Balacne</b>: <code>{fin['balance']:.2f}</code>\n\n"
        f"<b>Latest operations:</b>\n"
        f"<pre>{hist_text}</pre></blockquote>",
        parse_mode="HTML"
    )

@router.message(Command("deposit", "dep", "депозит" , "деп"))
async def cmd_deposit(message: Message):

    if message.text:
        args = message.text.split()
    
    # /deposit amount rate_annual months 
    if len(args) < 4:
        await message.answer(
            "<b>Deposit Calculator:</b>\n\n"
            "Calculate profit per month, top-ups and total amount.\n"
            "Use: <code>/deposit [amount] [year percent %] [months count] </code>\n"
            "<i>Example:</i> <code>/deposit 10000 13.5 12 </code>\n"
            "(10 000 start, 12% annual, 12 months)",
            parse_mode="HTML"
        )
        return
        
    try:
        principal = float(args[1].replace(',', '.'))
        annual_rate = float(args[2].replace(',', '.'))
        total_months = int(args[3])
        monthly_topup = float(args[4].replace(',', '.')) if len(args) > 4 else 0.0
    except ValueError:
        await message.answer("❌ Ошибка в параметрах. Убедитесь, что числа указаны верно.", parse_mode="HTML")
        return
        
    monthly_rate = annual_rate / 100.0 / 12.0
    current_amount = principal
    total_interest = 0.0
    
    schedule = []
    for m in range(1, total_months + 1):
        interest_earned = current_amount * monthly_rate
        total_interest += interest_earned
        current_amount += interest_earned
        
        if m > 1 and monthly_topup > 0:
            current_amount += monthly_topup
            
        schedule.append(f"Месяц {m:2d}: +{interest_earned:.2f} (Прибыль) | Баланс: {current_amount:.2f}")
        
    sched_text = "\n".join(schedule[:12]) # show first 12 months
    if len(schedule) > 12:
        sched_text += f"\n... и еще {len(schedule) - 12} месяцев."
        
    await message.answer(
        f"📊 <b>Deposit analysis:</b>\n"
        f"• Стартовая сумма: <code>{principal}</code>\n"
        f"• Годовая ставка: <code>{annual_rate}%</code>\n"
        f"• Срок: <code>{total_months} мес.</code>\n"
        f"• Пополнение в месяц: <code>{monthly_topup}</code>\n\n"
        f"💰 <b>Итоговая сумма:</b> <code>{current_amount:.2f}</code>\n"
        f"📈 <b>Чистая прибыль:</b> <code>{total_interest:.2f}</code>\n\n"
        f"📅 <b>Динамика по месяцам:</b>\n"
        f"<pre>{sched_text}</pre>",
        parse_mode="HTML"
    )

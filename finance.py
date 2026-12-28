# finance.py
import json
import os

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from configur import ADMIN, VIKI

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
            "deposits": {}
        }
    elif isinstance(finance_db[user_id].get('deposits') , list):
        finance_db[user_id]['deposits'] = {}
        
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
        desc = ""
        if len(args) > 2 :
            desc = args[2]
        else :
            desc = default_desc if (user_id == int(ADMIN) or user_id == int(VIKI)) else "money"
            
    except ValueError:
        await message.answer("Incorrect format.\nType number, example: <code>/zp 1500 Poo Poo</code>\n", parse_mode="HTML")
        return
        
    if user_id:
        fin = get_user_fin(user_id)
        fin["balance"] += amount
        fin["history"].append({
            "type": "zp", 
            "amount": amount, 
            "desc": desc,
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
            "<i>Example:</i> <code>/spend 150.05 contraceptives (condoms)</code>",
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

@router.message(Command("balance", "bal", "баланс" , "балик"))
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
    if not message.text or not message.from_user:
        return

    args = []
    if message.text:
        args = message.text.split(maxsplit=4)

    user_id = message.from_user.id
    fin = get_user_fin(user_id)

    if len(args) == 2:
        dep_name = args[1]
        if dep_name not in fin["deposits"]:
            await message.answer(f"Deposit <b>{dep_name}</b> not found.", parse_mode="HTML")
            return

        dep = fin["deposits"][dep_name]
        current_amount = dep["amount"]
        annual_rate = dep["rate"]
        
        monthly_profit = current_amount * (annual_rate / 100.0 / 12.0)
        next_month_total = current_amount + monthly_profit

        await message.answer(
            f"<b>Deposit: «{dep_name}»</b>\n\n"
            f"• Current: <code>{current_amount:.2f}</code>\n"
            f"• Annual percent: <code>{annual_rate}%</code>\n"
            f"• Mounth: <code>{dep['months']} months</code>\n\n"
            f"<b>Next supplement:</b> <code>+{monthly_profit:.2f}</code>\n"
            f"<b>Next month start with:</b> <code>{next_month_total:.2f}</code>",
            parse_mode="HTML"
        )
        return

    if len(args) == 3:
        dep_name = args[1]
        if dep_name not in fin["deposits"]:
            await message.answer(f"Deposit <b>{dep_name}</b> not found.", parse_mode="HTML")
            return

        try:
            topup_amount = float(args[2].replace(',', '.'))
        except ValueError:
            await message.answer("Incorrect format.\nExample: <code>/dep SoosAnus 500</code>", parse_mode="HTML")
            return

        fin["deposits"][dep_name]["amount"] += topup_amount
        save_finance_data(finance_db)

        new_amount = fin["deposits"][dep_name]["amount"]
        rate = fin["deposits"][dep_name]["rate"]
        next_profit = new_amount * (rate / 100.0 / 12.0)

        await message.answer(
            f"Deposit <b>«{dep_name}»</b> was topped-up by <code>+{topup_amount:.2f}</code>\n"
            f"Current: <code>{new_amount:.2f}</code>\n"
            f"Next month supplement: <code>+{next_profit:.2f}</code>",
            parse_mode="HTML"
        )
        return

    if len(args) == 5:
        try:
            dep_name = args[1]
            principal = float(args[2].replace(',', '.'))
            annual_rate = float(args[3].replace(',', '.'))
            total_months = int(args[4])
        except ValueError:
            await message.answer("Error with parameters. Check the correct input.", parse_mode="HTML")
            return

        # Сохраняем депозит в базу пользователя
        fin["deposits"][dep_name] = {
            "amount": principal,
            "rate": annual_rate,
            "months": total_months
        }
        save_finance_data(finance_db)

        # Считаем прогноз на весь срок для вывода при создании
        monthly_rate = annual_rate / 100.0 / 12.0
        current_amount = principal
        total_interest = 0.0
        schedule = []

        for m in range(1, total_months + 1):
            interest_earned = current_amount * monthly_rate
            total_interest += interest_earned
            current_amount += interest_earned
            schedule.append(f"Month {m:2d}: +{interest_earned:.2f} | Balance: {current_amount:.2f}")

        sched_text = "\n".join(schedule[:12])
        if len(schedule) > 12:
            sched_text += f"\n... и еще {len(schedule) - 12} месяцев."

        await message.answer(
            f"<b>Deposit «{dep_name.upper()}» was created:</b>\n"
            f"• Start: <code>{principal:.2f} byn</code>\n"
            f"• Annual: <code>{annual_rate}%</code>\n"
            f"• Term: <code>{total_months} мес.</code>\n\n"
            f"<b>Total after {total_months} months:</b> <code>{current_amount:.2f}</code>\n"
            f"<b>total supplement:</b> <code>{total_interest:.2f}</code>\n\n"
            f"<b>Funds Dynamic (without top-ups):</b>\n"
            f"<pre>{sched_text}</pre>",
            parse_mode="HTML"
        )
        return

    await message.answer(
            "<b>Deposit management:</b>\n\n"
            "1️⃣ <b>Create new:</b>\n"
            "<code>/dep [name] [amount] [annual%] [months]</code>\n"
            "<i>Example:</i> <code>/dep SoosAnus 10000 13.5 12</code>\n\n"
            "2️⃣ <b>Top-Up deposit:</b>\n"
            "<code>/dep [name] [amount]</code>\n"
            "<i>Example:</i> <code>/dep SoosAnus 1500</code>\n\n"
            "3️⃣ <b>Next month supplement:</b>\n"
            "<code>/dep [name]</code>\n"
            "<i>Example:</i> <code>/dep SoosAnus</code>\n\n"
            "<i>⚠️ The Deposit Name - ONLY ONE WORD.</i>",
            parse_mode="HTML"
        )
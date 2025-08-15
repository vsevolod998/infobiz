import asyncio
import re
import io
import csv
from aiogram import Bot, Dispatcher, types
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.dispatcher import FSMContext
from aiogram.utils import executor

from config import BOT_TOKEN, ADMIN_ID, PROVIDER_TOKEN, WEBHOOK_URL, WEBHOOK_PATH, WEBAPP_HOST, WEBAPP_PORT
from keyboards import main_menu, cancel_kb, pay_kb
from states import LeadForm
from texts import WELCOME, EDU, COURSES, CONTACT, FORM_START, ASK_PHONE, ASK_EMAIL, FORM_DONE, CANCELLED, DRIP_1, DRIP_2, DRIP_3, DRIP_4
import database
import payments

# --- Basic checks ---
if not BOT_TOKEN:
    raise SystemExit("BOT_TOKEN is not set. Put it into .env")
if not WEBHOOK_URL:
    print("WARNING: WEBHOOK_URL is empty. Set it in .env for webhook mode.")

# --- Init ---
database.init_db()
bot = Bot(token=BOT_TOKEN, parse_mode=types.ParseMode.HTML)
dp = Dispatcher(bot, storage=MemoryStorage())

# --- Helpers ---
phone_rx = re.compile(r"[+()\d\s-]{6,}")
email_rx = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def is_admin(user_id: int) -> bool:
    return ADMIN_ID and user_id == ADMIN_ID

# --- Drip worker ---
async def drip_worker():
    # aiogram v2 Bot doesn't have wait_until_ready; simple delay on startup
    await asyncio.sleep(2)
    while True:
        try:
            due = database.due_drips(limit=50)
            for row in due:
                drip_id, tg_id, step, send_at, payload = row
                text = {1: DRIP_1, 2: DRIP_2, 3: DRIP_3, 4: DRIP_4}.get(step, "")
                if text:
                    try:
                        await bot.send_message(tg_id, text, disable_web_page_preview=True)
                    except Exception as e:
                        print("Send drip error:", e)
                database.mark_drip_sent(drip_id)
        except Exception as e:
            # Log error
            print("Drip error:", e)
        await asyncio.sleep(30)  # check every 30s

# --- Commands ---
@dp.message_handler(commands=['start', 'menu'])
async def cmd_start(message: types.Message):
    await message.answer(WELCOME, reply_markup=main_menu())

@dp.message_handler(commands=['export'])
async def cmd_export(message: types.Message):
    if not is_admin(message.from_user.id):
        return await message.reply("Команда доступна только админу.")
    rows = database.fetch_leads()
    if not rows:
        return await message.reply("Пока нет заявок.")
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["id","tg_id","username","name","phone","email","source","created_at"])
    writer.writerows(rows)
    output.seek(0)
    await message.reply_document(types.InputFile(io.BytesIO(output.getvalue().encode('utf-8')), filename="leads.csv"))

@dp.message_handler(commands=['pay'])
async def cmd_pay(message: types.Message):
    if not payments.can_pay():
        return await message.answer("Платёжный провайдер не настроен. Добавь PROVIDER_TOKEN в .env.")
    await bot.send_invoice(
        chat_id=message.chat.id,
        title=payments.TITLE,
        description=payments.DESCRIPTION,
        provider_token=PROVIDER_TOKEN,
        currency=payments.CURRENCY,
        prices=payments.PRICES,
        payload="roomly_course_basic"
    )

@dp.pre_checkout_query_handler(lambda q: True)
async def process_pre_checkout_query(pre_checkout_q: types.PreCheckoutQuery):
    await bot.answer_pre_checkout_query(pre_checkout_q.id, ok=True)

@dp.message_handler(content_types=types.ContentTypes.SUCCESSFUL_PAYMENT)
async def got_payment(message: types.Message):
    pay = message.successful_payment
    text = (
        "✅ Оплата прошла успешно!\n\n"
        "Доступ к материалам: https://t.me/your_channel_or_link\n"
        "Чек-листы: https://t.me/your_link_2\n\n"
        "Если что-то не открывается — напиши @vsevolod_38"
    )
    await message.answer(text, disable_web_page_preview=True)
    # Уведомим админа
    if ADMIN_ID:
        try:
            amount = pay.total_amount/100.0
            await bot.send_message(ADMIN_ID, f"💳 Новый платёж: {amount:.2f} {pay.currency} от @{message.from_user.username or message.from_user.id}")
        except Exception:
            pass

# --- Menu buttons ---
@dp.message_handler(lambda m: m.text in ['🎓 Обучение'])
async def btn_edu(message: types.Message):
    await message.answer(EDU)

@dp.message_handler(lambda m: m.text in ['🏘 Курсы по аренде'])
async def btn_courses(message: types.Message):
    await message.answer(COURSES)

@dp.message_handler(lambda m: m.text in ['📞 Связаться'])
async def btn_contact(message: types.Message):
    await message.answer(CONTACT)

@dp.message_handler(lambda m: m.text in ['✍️ Оставить заявку'])
async def btn_lead(message: types.Message):
    await LeadForm.name.set()
    await message.answer(FORM_START, reply_markup=cancel_kb())

@dp.message_handler(lambda m: m.text in ['💳 Купить курс'])
async def btn_buy(message: types.Message):
    await cmd_pay(message)

# --- Form flow ---
@dp.message_handler(lambda m: m.text and m.text.lower() == 'отмена', state='*')
async def cancel_form(message: types.Message, state: FSMContext):
    await state.finish()
    await message.answer(CANCELLED, reply_markup=main_menu())

@dp.message_handler(state=LeadForm.name)
async def form_name(message: types.Message, state: FSMContext):
    name = message.text.strip()
    if len(name) < 2:
        return await message.reply("Имя слишком короткое. Введи ещё раз.")
    await state.update_data(name=name)
    await LeadForm.phone.set()
    await message.answer(ASK_PHONE)

@dp.message_handler(state=LeadForm.phone)
async def form_phone(message: types.Message, state: FSMContext):
    phone = message.text.strip()
    if not phone_rx.search(phone):
        return await message.reply("Кажется, это не похоже на номер. Попробуй снова.")
    await state.update_data(phone=phone)
    await LeadForm.email.set()
    await message.answer(ASK_EMAIL)

@dp.message_handler(state=LeadForm.email)
async def form_email(message: types.Message, state: FSMContext):
    email = message.text.strip()
    if email.lower() == 'нет':
        email = ''
    elif not email_rx.match(email):
        return await message.reply("Похоже на неверный email. Можешь написать «нет».")
    data = await state.get_data()
    data['email'] = email

    # Save to DB
    database.add_lead(
        tg_id=message.from_user.id,
        username=message.from_user.username or '',
        name=data['name'],
        phone=data['phone'],
        email=data['email'],
        source='bot'
    )

    # Notify admin
    if ADMIN_ID:
        txt = (
            f"🆕 Новая заявка\n"
            f"Имя: <b>{data['name']}</b>\n"
            f"Телефон: <b>{data['phone']}</b>\n"
            f"Email: <b>{data['email'] or '—'}</b>\n"
            f"От: @{message.from_user.username or message.from_user.id}"
        )
        try:
            await bot.send_message(ADMIN_ID, txt)
        except Exception:
            pass

    await message.answer(FORM_DONE + "\n\nМожешь продолжить: /pay", reply_markup=main_menu())
    await state.finish()

# --- Fallbacks ---
@dp.message_handler(content_types=types.ContentTypes.ANY)
async def fallback(message: types.Message):
    await message.answer("Выбери пункт в меню 👇", reply_markup=main_menu())

# --- Webhook setup ---
async def on_startup(dp):
    # set webhook
    if WEBHOOK_URL:
        await bot.set_webhook(WEBHOOK_URL, drop_pending_updates=True)
    # start background drip worker
    dp.loop.create_task(drip_worker())

async def on_shutdown(dp):
    await bot.session.close()

if __name__ == '__main__':
    # Run webhook server
    executor.start_webhook(
        dispatcher=dp,
        webhook_path=WEBHOOK_PATH,
        on_startup=on_startup,
        on_shutdown=on_shutdown,
        skip_updates=True,
        host=WEBAPP_HOST,
        port=WEBAPP_PORT,
    )

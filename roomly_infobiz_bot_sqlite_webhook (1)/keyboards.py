from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

def main_menu():
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(KeyboardButton('🎓 Обучение'))
    kb.add(KeyboardButton('🏘 Курсы по аренде'))
    kb.add(KeyboardButton('✍️ Оставить заявку'))
    kb.add(KeyboardButton('💳 Купить курс'))
    kb.add(KeyboardButton('📞 Связаться'))
    return kb

def cancel_kb():
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(KeyboardButton('Отмена'))
    return kb

def pay_kb():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton('Оплатить сейчас', callback_data='pay_now'))
    return kb

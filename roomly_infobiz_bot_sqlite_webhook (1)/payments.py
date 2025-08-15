from aiogram import types
from config import PROVIDER_TOKEN

TITLE = "ROOMLY: Стартовый курс по аренде"
DESCRIPTION = "Доступ к курсу + чек-листы и скрипты. Мгновенно после оплаты."
CURRENCY = "rub"  # 'rub' or 'usd' — зависит от провайдера
PRICES = [types.LabeledPrice(label="Доступ к курсу", amount=499000)]  # 4990.00 RUB

def can_pay():
    return bool(PROVIDER_TOKEN)

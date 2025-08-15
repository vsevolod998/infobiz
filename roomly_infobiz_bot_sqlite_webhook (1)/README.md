# ROOMLY Infobiz Bot — Payments + Webhook + Drip (SQLite)

Готовый Telegram-бот (aiogram 2.x) с:
- 💳 Telegram Payments (через PROVIDER_TOKEN)
- 🔔 Webhook сервер (для nginx/SSL или Render/Railway)
- 🔁 Автоворонка (drip) из 4 сообщений с расписанием в SQLite
- 📥 Сбор заявок (SQLite) + уведомления админу + /export

## Быстрый старт на Render/Railway (с телефона реально)
1. Создай Web Service и подключи репозиторий с этими файлами (или загрузи их в новый репо на GitHub).
2. Переменные окружения из `.env.example` (добавь в панели):
   - `BOT_TOKEN`, `ADMIN_ID`, `PROVIDER_TOKEN`
   - `WEBHOOK_URL` = внешний URL сервиса + `/bot/secret-path`
   - `WEBAPP_HOST=0.0.0.0`, `WEBAPP_PORT=8080`
3. Команда запуска: `python main.py`
4. После первого старта бот выставит webhook и начнёт принимать апдейты.

## VPS + nginx + SSL
- Пример `nginx.conf.example` внутри — замени домен и пути сертификата Let’s Encrypt.
- Прокси `/bot/` на `127.0.0.1:8080/bot/`.

## Платежи
- Получи `PROVIDER_TOKEN` у @BotFather (Stripe/ЮKassa).
- Команда `/pay` или кнопка «💳 Купить курс» — откроет встроенный счёт.
- Обработчик SUCCESSFUL_PAYMENT выдаёт ссылки на материалы и шлёт уведомление админу.

## Автоворонка
- При создании заявки пишем 4 отложенных сообщения в `drip_queue`: 0ч, 24ч, 48ч, 72ч.
- Фоновый воркер проверяет очередь каждые 30с и отправляет просроченные.
- Тексты правь в `texts.py` (DRIP_1..DRIP_4).

Удачного запуска!

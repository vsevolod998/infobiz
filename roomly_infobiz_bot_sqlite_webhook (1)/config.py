import os
from dotenv import load_dotenv
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
PROVIDER_TOKEN = os.getenv("PROVIDER_TOKEN", "")
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "").rstrip('/')
WEBAPP_HOST = os.getenv("WEBAPP_HOST", "0.0.0.0")
WEBAPP_PORT = int(os.getenv("WEBAPP_PORT", "8080"))
# Derive path from URL
if WEBHOOK_URL:
    parts = WEBHOOK_URL.split('/')
    WEBHOOK_PATH = '/' + '/'.join(parts[3:]) if len(parts) > 3 else '/bot'
else:
    WEBHOOK_PATH = '/bot'

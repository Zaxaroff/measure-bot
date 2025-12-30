import os 
from dotenv import load_dotenv

# Загрузить переменные окружения из .env
load_dotenv()

# Токен от BotFather
API_TOKEN = os.getenv("API_TOKEN")
DATABASE_URL = os.getenv("DATABASE_URL")
import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
OPENROUTER_API_KEY = os.getenv('OPENROUTER_API_KEY')
TASKS_FILE = 'tasks.json'
AI_MODEL = "deepseek/deepseek-r1"
MORNING_SUMMARY_TIME = "09:00"
NIGHT_SUMMARY_TIME = "21:00"

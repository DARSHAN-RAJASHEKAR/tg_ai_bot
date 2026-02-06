# AI Task Assistant Telegram Bot

A personal AI-powered Telegram bot for managing daily tasks and notes with automatic reminders and summaries.

## Features

- 🤖 AI-powered natural language task parsing
- 📝 Task management (add, list, complete, delete)
- ⏰ Automatic reminders at specified times
- 🌅 Morning summary (8:00 AM)
- 🌙 Evening summary (8:00 PM)
- 💬 Natural language interaction

## Setup

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Create a Telegram Bot:**
   - Talk to [@BotFather](https://t.me/botfather) on Telegram
   - Create a new bot with `/newbot`
   - Copy the bot token

3. **Get OpenAI API Key:**
   - Go to [OpenAI Platform](https://platform.openai.com/)
   - Create an API key

4. **Configure environment:**
```bash
cp .env.example .env
```
Edit `.env` and add your tokens:
```
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
OPENROUTER_API_KEY=your_openrouter_api_key
```

5. **Run the bot:**
```bash
python main.py
```

## Usage

### Commands

- `/start` - Start the bot and see help
- `/add <task>` - Add a new task
- `/list` - View all pending tasks
- `/complete <id>` - Mark task as complete
- `/delete <id>` - Delete a task
- `/help` - Show help message

### Natural Language Examples

Just type naturally:
- "Remind me to call mom tomorrow at 3pm"
- "Add buy groceries to my list"
- "Task: finish report by Friday 5pm"

## Automatic Features

- **Morning Summary (8:00 AM):** Daily overview of pending tasks
- **Evening Summary (8:00 PM):** End-of-day task review
- **Smart Reminders:** Get notified automatically when tasks are due (checked every minute)

### How Reminders Work

When you say:
- "Remind me at 5am" → If it's before 5am today, reminds today at 5am. Otherwise, tomorrow at 5am
- "Remind me tomorrow at 3pm" → Reminds tomorrow at 3pm
- "Call John at 2pm" → Sets reminder for 2pm

The bot checks every minute and sends you a message when a task is due!

## Customization

Edit `config.py` to change:
- Summary times
- Task storage location
- Other settings

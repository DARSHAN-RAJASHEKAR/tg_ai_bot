import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from task_manager import TaskManager
from ai_assistant import AIAssistant
from conversation_manager import ConversationManager
from config import TELEGRAM_BOT_TOKEN

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

task_manager = TaskManager()
ai_assistant = AIAssistant()
conversation_manager = ConversationManager()
scheduler = None  # Will be set by main.py

def set_scheduler(sched):
    """Set the scheduler instance"""
    global scheduler
    scheduler = sched

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start command handler"""
    user_id = str(update.effective_user.id)
    
    # Register user for reminders and summaries
    if scheduler:
        scheduler.register_user(user_id)
    
    welcome_msg = """👋 Hey! I'm your personal task assistant.

Just chat with me naturally:
• "Remind me to call mom tomorrow at 3pm"
• "What's on my list?"
• "I finished task 1"
• "Delete the second task"
• "Add buy groceries"

I'll help you stay organized! 📝"""
    await update.message.reply_text(welcome_msg)

async def test_reminder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Test reminder system - manually trigger check"""
    user_id = str(update.effective_user.id)
    
    if scheduler:
        await scheduler.check_reminders()
        await update.message.reply_text("✅ Manually triggered reminder check. Check console for debug info.")
    else:
        await update.message.reply_text("❌ Scheduler not initialized")

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle button clicks from inline keyboard"""
    query = update.callback_query
    user_id = str(update.effective_user.id)
    
    await query.answer()  # Acknowledge the button click
    
    # Parse callback data: "complete_5" or "snooze_5"
    action, task_id = query.data.split('_')
    task_id = int(task_id)
    
    if action == 'complete':
        result = task_manager.complete_task(user_id, task_id)
        await query.edit_message_text(f"✅ Task completed!\n\n{query.message.text.split('📌 ')[1]}")
        
    elif action == 'snooze':
        from datetime import datetime, timedelta
        
        # Get the task
        tasks = task_manager.tasks.get(user_id, [])
        task = next((t for t in tasks if t['id'] == task_id), None)
        
        if task:
            # Calculate new time (15 minutes from now)
            now = datetime.now()
            new_time = now + timedelta(minutes=15)
            new_date = new_time.strftime("%Y-%m-%d")
            new_time_str = new_time.strftime("%H:%M")
            
            # Update task with new time and reset triggered
            task['due_date'] = new_date
            task['due_time'] = new_time_str
            task['triggered'] = False
            task_manager.save_tasks()
            
            await query.edit_message_text(
                f"💤 Snoozed for 15 minutes!\n\n📌 {task['task']}\n⏰ New reminder: {new_time_str}"
            )
        else:
            await query.edit_message_text("❌ Task not found")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle all natural language messages"""
    user_id = str(update.effective_user.id)
    message = update.message.text
    
    # Register user for reminders and summaries
    if scheduler:
        scheduler.register_user(user_id)
    
    try:
        # Get current tasks for context
        tasks = task_manager.get_tasks(user_id)
        
        # Get conversation history
        conversation_history = conversation_manager.get_recent_messages(user_id, days=7)
        
        # Save user message
        conversation_manager.add_message(user_id, 'user', message)
        
        # Process message with AI
        result = ai_assistant.process_message(message, tasks, conversation_history)
        intent = result.get('intent')
        
        if intent == 'add_task':
            task_manager.add_task(
                user_id,
                result['task'],
                result.get('due_date'),
                result.get('due_time')
            )
            await update.message.reply_text(result['response'])
        
        elif intent == 'add_multiple_tasks':
            count = 0
            for task_data in result.get('tasks', []):
                task_manager.add_task(
                    user_id,
                    task_data['task'],
                    task_data.get('due_date'),
                    task_data.get('due_time')
                )
                count += 1
            await update.message.reply_text(result['response'])
        
        elif intent == 'list_tasks':
            if not tasks:
                await update.message.reply_text("📝 You have no pending tasks!")
            else:
                message_text = "📋 Your Tasks:\n\n"
                for i, task in enumerate(tasks, 1):
                    due_info = ""
                    if task.get('due_date'):
                        due_info = f" (Due: {task['due_date']}"
                        if task.get('due_time'):
                            due_info += f" at {task['due_time']}"
                        due_info += ")"
                    message_text += f"{i}. {task['task']}{due_info}\n"
                await update.message.reply_text(message_text)
        
        elif intent == 'complete_task':
            task_num = result.get('task_number', 0)
            if 1 <= task_num <= len(tasks):
                task_id = tasks[task_num - 1]['id']
                task_manager.complete_task(user_id, task_id)
                await update.message.reply_text(result['response'])
            else:
                await update.message.reply_text("❌ Task number not found. Try 'show my tasks' first.")
        
        elif intent == 'complete_multiple_tasks':
            task_numbers = result.get('task_numbers', [])
            completed = []
            for task_num in task_numbers:
                if 1 <= task_num <= len(tasks):
                    task_id = tasks[task_num - 1]['id']
                    task_manager.complete_task(user_id, task_id)
                    completed.append(str(task_num))
            
            if completed:
                await update.message.reply_text(f"✅ Completed tasks: {', '.join(completed)}")
            else:
                await update.message.reply_text("❌ No valid task numbers found.")
        
        elif intent == 'delete_task':
            task_num = result.get('task_number', 0)
            if 1 <= task_num <= len(tasks):
                task_id = tasks[task_num - 1]['id']
                task_manager.delete_task(user_id, task_id)
                await update.message.reply_text(result['response'])
            else:
                await update.message.reply_text("❌ Task number not found. Try 'show my tasks' first.")
        
        elif intent == 'update_task':
            task_num = result.get('task_number', 0)
            if 1 <= task_num <= len(tasks):
                task_id = tasks[task_num - 1]['id']
                task_manager.update_task(
                    user_id, 
                    task_id,
                    result.get('task'),
                    result.get('due_date'),
                    result.get('due_time')
                )
                await update.message.reply_text(result['response'])
            else:
                await update.message.reply_text("❌ Task number not found. Try 'show my tasks' first.")
        
        else:  # chat
            response_text = result['response']
            await update.message.reply_text(response_text)
            # Save assistant response
            conversation_manager.add_message(user_id, 'assistant', response_text)
    
    except Exception as e:
        logging.error(f"Error processing message: {e}")
        await update.message.reply_text("Sorry, I had trouble understanding that. Can you rephrase?")

def get_application():
    """Create and configure the application"""
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    
    # Command handlers (only start/help)
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("test", test_reminder))
    
    # Callback query handler for button clicks
    application.add_handler(CallbackQueryHandler(button_callback))
    
    # Message handler for everything else
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    return application

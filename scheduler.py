import asyncio
import schedule
import time
import logging
from datetime import datetime
from task_manager import TaskManager
from ai_assistant import AIAssistant
from config import MORNING_SUMMARY_TIME, NIGHT_SUMMARY_TIME
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

logger = logging.getLogger(__name__)

class TaskScheduler:
    def __init__(self, bot_application, task_manager_instance):
        self.bot = bot_application.bot
        self.task_manager = task_manager_instance  # Use shared instance
        self.ai_assistant = AIAssistant()
        self.user_ids = set()
        self._load_existing_users()
    
    def _load_existing_users(self):
        """Load existing users from tasks file"""
        for user_id in self.task_manager.tasks.keys():
            self.user_ids.add(user_id)
            logger.info(f"Loaded user {user_id} from tasks file")
    
    def register_user(self, user_id: str):
        """Register user for scheduled summaries"""
        if user_id not in self.user_ids:
            self.user_ids.add(user_id)
            logger.info(f"Registered new user: {user_id}")
    
    async def send_summary(self, time_of_day: str):
        """Send task summary to all registered users"""
        logger.info(f"Sending {time_of_day} summary to {len(self.user_ids)} users")
        
        for user_id in self.user_ids:
            # Reload to get fresh data
            self.task_manager.tasks = self.task_manager.load_tasks()
            tasks = self.task_manager.get_tasks(user_id)
            
            if time_of_day == "morning":
                greeting = "☀️ Good morning! Here's your pending tasks for today:"
            else:
                greeting = "🌙 Good evening! Here's your pending tasks summary:"
            
            try:
                if not tasks:
                    message = f"{greeting}\n\n🎉 You have no pending tasks! Great job staying on top of things."
                else:
                    # Build task list
                    task_list = "\n\n".join([
                        f"{i+1}. 📌 {t['task']}" + 
                        (f"\n   ⏰ Due: {t['due_date']} at {t['due_time']}" if t.get('due_date') and t.get('due_time') else "")
                        for i, t in enumerate(tasks)
                    ])
                    
                    summary = self.ai_assistant.summarize_tasks(tasks)
                    message = f"{greeting}\n\n{task_list}\n\n💭 {summary}\n\n📊 Total pending: {len(tasks)} tasks"
                
                await self.bot.send_message(chat_id=user_id, text=message)
                logger.info(f"Sent {time_of_day} summary to user {user_id} ({len(tasks)} tasks)")
            except Exception as e:
                logger.error(f"Error sending summary to {user_id}: {e}")
    
    async def check_reminders(self):
        """Check and send reminders for due tasks (5 seconds before scheduled time)"""
        # Reload tasks from file to get latest data
        self.task_manager.tasks = self.task_manager.load_tasks()
        
        now = datetime.now()
        current_second = now.second
        
        # Only process when we're at the 55-second mark (window: 53-57 seconds)
        # This ensures consistent 5-second early triggering
        if not (53 <= current_second <= 57):
            return
        
        from datetime import timedelta
        
        # Look 1 minute ahead (since we're at 55 seconds, this gives us 5 sec buffer)
        next_minute = now + timedelta(minutes=1)
        next_date = next_minute.strftime("%Y-%m-%d")
        next_time = next_minute.strftime("%H:%M")
        
        # Also check current minute for tasks created very late
        current_date = now.strftime("%Y-%m-%d")
        current_time = now.strftime("%H:%M")
        
        logger.info(f"[{now.strftime('%H:%M:%S')}] Checking reminders at 55-sec mark (next: {next_time}, current: {current_time})")
        
        for user_id in self.user_ids:
            # Reload to get fresh data
            self.task_manager.tasks = self.task_manager.load_tasks()
            tasks = self.task_manager.tasks.get(user_id, [])
            
            for task in tasks:
                task_date = task.get('due_date')
                task_time = task.get('due_time')
                
                # Check if task is due in next minute (5 sec early) OR current minute (late creation)
                is_due_next = (task_date == next_date and task_time == next_time)
                is_due_now = (task_date == current_date and task_time == current_time)
                
                # Send if due and not already triggered/completed
                if ((is_due_next or is_due_now) and
                    not task.get('completed', False) and 
                    not task.get('triggered', False)):
                    
                    try:
                        message = f"⏰ Reminder!\n\n📌 {task['task']}"
                        
                        # Create inline keyboard with Complete and Snooze buttons
                        keyboard = [
                            [
                                InlineKeyboardButton("✅ Complete", callback_data=f"complete_{task['id']}"),
                                InlineKeyboardButton("💤 Snooze 15min", callback_data=f"snooze_{task['id']}")
                            ]
                        ]
                        reply_markup = InlineKeyboardMarkup(keyboard)
                        
                        await self.bot.send_message(
                            chat_id=user_id, 
                            text=message,
                            reply_markup=reply_markup
                        )
                        
                        # Mark as triggered so we don't send again
                        self.task_manager.mark_triggered(user_id, task['id'])
                        
                        timing = "5sec-early" if is_due_next else "immediate"
                        trigger_time = now.strftime('%H:%M:%S')
                        logger.info(f"Sent reminder ({timing}) to {user_id}: {task['task']} (scheduled: {task_time}, sent: {trigger_time})")
                    except Exception as e:
                        logger.error(f"Error sending reminder to {user_id}: {e}")
    
    def schedule_jobs(self):
        """Schedule all periodic jobs"""
        logger.info(f"Scheduling jobs: Morning at {MORNING_SUMMARY_TIME}, Night at {NIGHT_SUMMARY_TIME}")
        
        # Parse summary times
        self.morning_hour, self.morning_minute = map(int, MORNING_SUMMARY_TIME.split(':'))
        self.night_hour, self.night_minute = map(int, NIGHT_SUMMARY_TIME.split(':'))
        
        logger.info("Jobs configured - will check every 10 seconds")
    
    async def run(self):
        """Run the scheduler"""
        self.schedule_jobs()
        logger.info("Scheduler started and running...")
        
        last_summary_check = None
        
        while True:
            try:
                now = datetime.now()
                current_time = now.strftime("%H:%M")
                
                # Check for morning summary
                if (now.hour == self.morning_hour and now.minute == self.morning_minute and 
                    last_summary_check != f"morning-{current_time}"):
                    await self.send_summary("morning")
                    last_summary_check = f"morning-{current_time}"
                
                # Check for night summary
                if (now.hour == self.night_hour and now.minute == self.night_minute and 
                    last_summary_check != f"night-{current_time}"):
                    await self.send_summary("night")
                    last_summary_check = f"night-{current_time}"
                
                # Check reminders every 10 seconds
                await self.check_reminders()
                
                await asyncio.sleep(10)
            except Exception as e:
                logger.error(f"Scheduler error: {e}")
                await asyncio.sleep(10)


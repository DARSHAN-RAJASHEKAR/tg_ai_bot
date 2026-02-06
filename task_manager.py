import json
import os
from datetime import datetime
from typing import List, Dict
from config import TASKS_FILE

class TaskManager:
    def __init__(self):
        self.tasks_file = TASKS_FILE
        self.tasks = self.load_tasks()
    
    def load_tasks(self) -> Dict:
        if os.path.exists(self.tasks_file):
            with open(self.tasks_file, 'r') as f:
                return json.load(f)
        return {}
    
    def save_tasks(self):
        with open(self.tasks_file, 'w') as f:
            json.dump(self.tasks, f, indent=2)
    
    def add_task(self, user_id: str, task: str, due_date: str = None, due_time: str = None) -> str:
        if user_id not in self.tasks:
            self.tasks[user_id] = []
        
        task_data = {
            'id': len(self.tasks[user_id]) + 1,
            'task': task,
            'due_date': due_date,
            'due_time': due_time,
            'completed': False,
            'triggered': False,
            'triggered_at': None,
            'created_at': datetime.now().isoformat()
        }
        
        self.tasks[user_id].append(task_data)
        self.save_tasks()
        return f"✅ Task added: {task}"
    
    def get_tasks(self, user_id: str, include_completed: bool = False) -> List[Dict]:
        if user_id not in self.tasks:
            return []
        
        tasks = self.tasks[user_id]
        if not include_completed:
            tasks = [t for t in tasks if not t['completed']]
        return tasks
    
    def complete_task(self, user_id: str, task_id: int) -> str:
        if user_id not in self.tasks:
            return "❌ No tasks found"
        
        for task in self.tasks[user_id]:
            if task['id'] == task_id:
                task['completed'] = True
                self.save_tasks()
                return f"✅ Task completed: {task['task']}"
        
        return "❌ Task not found"
    
    def delete_task(self, user_id: str, task_id: int) -> str:
        if user_id not in self.tasks:
            return "❌ No tasks found"
        
        self.tasks[user_id] = [t for t in self.tasks[user_id] if t['id'] != task_id]
        self.save_tasks()
        return "🗑️ Task deleted"
    
    def update_task(self, user_id: str, task_id: int, task: str = None, due_date: str = None, due_time: str = None) -> str:
        if user_id not in self.tasks:
            return "❌ No tasks found"
        
        for t in self.tasks[user_id]:
            if t['id'] == task_id:
                if task:
                    t['task'] = task
                if due_date is not None:
                    t['due_date'] = due_date
                if due_time is not None:
                    t['due_time'] = due_time
                self.save_tasks()
                return f"✅ Task updated: {t['task']}"
        
        return "❌ Task not found"
    
    def get_pending_reminders(self, user_id: str) -> List[Dict]:
        now = datetime.now()
        current_date = now.strftime("%Y-%m-%d")
        current_time = now.strftime("%H:%M")
        
        # Also check 1 minute ahead to account for processing delays
        from datetime import timedelta
        next_minute = now + timedelta(minutes=1)
        next_date = next_minute.strftime("%Y-%m-%d")
        next_time = next_minute.strftime("%H:%M")
        
        reminders = []
        for task in self.get_tasks(user_id):
            # Check if task is due now or in the next minute
            task_due_date = task.get('due_date')
            task_due_time = task.get('due_time')
            
            is_due_now = (task_due_date == current_date and task_due_time == current_time)
            is_due_next = (task_due_date == next_date and task_due_time == next_time)
            
            # Only send reminder if not completed and not already triggered
            if ((is_due_now or is_due_next) and 
                not task.get('completed', False) and 
                not task.get('triggered', False)):
                reminders.append(task)
        
        return reminders
    
    def mark_triggered(self, user_id: str, task_id: int):
        """Mark a task as triggered so reminder isn't sent again"""
        if user_id not in self.tasks:
            return
        
        for task in self.tasks[user_id]:
            if task['id'] == task_id:
                task['triggered'] = True
                task['triggered_at'] = datetime.now().isoformat()
                self.save_tasks()
                break

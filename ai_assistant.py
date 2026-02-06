from openai import OpenAI
from config import OPENROUTER_API_KEY, AI_MODEL
import json

class AIAssistant:
    def __init__(self):
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=OPENROUTER_API_KEY
        )
        self.model = AI_MODEL
    
    def process_message(self, message: str, tasks: list) -> dict:
        """Process user message and determine intent and action"""
        from datetime import datetime, timedelta
        
        today = datetime.now().strftime("%Y-%m-%d")
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        current_time = datetime.now().strftime("%H:%M")
        
        tasks_context = ""
        if tasks:
            tasks_context = "\n\nCurrent tasks:\n" + "\n".join([
                f"{i+1}. {t['task']}" + 
                (f" (Due: {t['due_date']} at {t['due_time']})" if t.get('due_date') else "")
                for i, t in enumerate(tasks)
            ])
        
        prompt = f"""You are a personal task assistant. Analyze this message and respond with JSON.

Current date: {today}
Current time: {current_time}
Tomorrow's date: {tomorrow}

User message: "{message}"
{tasks_context}

IMPORTANT DATE/TIME RULES:
- If user says "at 5am" or "at 5pm" without a date, assume they mean TODAY if that time hasn't passed yet, otherwise TOMORROW
- "tomorrow at 5am" = {tomorrow} at 05:00
- "today at 5pm" = {today} at 17:00
- "in 2 days" = calculate the date
- If only time is mentioned and it's already passed today, use tomorrow's date
- Use 24-hour format for time (e.g., 5am = 05:00, 5pm = 17:00)

Determine the intent and extract information:
- If adding ONE task: {{"intent": "add_task", "task": "description", "due_date": "YYYY-MM-DD or null", "due_time": "HH:MM or null", "response": "friendly confirmation with date and time"}}
- If adding MULTIPLE tasks (user mentions multiple times like "at 1am and 1:05am"): {{"intent": "add_multiple_tasks", "tasks": [{{"task": "description", "due_date": "YYYY-MM-DD or null", "due_time": "HH:MM or null"}}], "response": "friendly confirmation listing all tasks"}}
- If updating/editing a task: {{"intent": "update_task", "task_number": number, "task": "new description or null", "due_date": "YYYY-MM-DD or null", "due_time": "HH:MM or null", "response": "friendly confirmation"}}
- If listing tasks: {{"intent": "list_tasks", "response": "friendly message"}}
- If completing a task: {{"intent": "complete_task", "task_number": number, "response": "friendly confirmation"}}
- If deleting a task: {{"intent": "delete_task", "task_number": number, "response": "friendly confirmation"}}
- If general chat: {{"intent": "chat", "response": "helpful friendly response"}}

Respond ONLY with valid JSON, no other text."""

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3
        )
        
        content = response.choices[0].message.content.strip()
        # Remove markdown code blocks if present
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
            content = content.strip()
        
        return json.loads(content)
    
    def summarize_tasks(self, tasks: list) -> str:
        """Generate AI summary of tasks"""
        if not tasks:
            return "🎉 You have no pending tasks! Great job staying on top of things."
        
        tasks_text = "\n".join([
            f"- {t['task']}" + 
            (f" (Due: {t['due_date']} at {t['due_time']})" if t.get('due_date') else "")
            for t in tasks
        ])
        
        prompt = f"""Summarize these tasks in a friendly, motivating way:

{tasks_text}

Keep it brief and encouraging."""

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=200
        )
        
        return response.choices[0].message.content

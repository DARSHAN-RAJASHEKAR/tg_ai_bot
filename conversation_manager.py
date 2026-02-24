import json
import os
from datetime import datetime, timedelta
from typing import List, Dict

class ConversationManager:
    def __init__(self, history_file='conversation_history.json'):
        self.history_file = history_file
        self.history = self.load_history()
        self.cleanup_old_messages()
    
    def load_history(self) -> Dict:
        if os.path.exists(self.history_file):
            with open(self.history_file, 'r') as f:
                return json.load(f)
        return {}
    
    def save_history(self):
        with open(self.history_file, 'w') as f:
            json.dump(self.history, f, indent=2)
    
    def add_message(self, user_id: str, role: str, content: str):
        """Add a message to conversation history"""
        if user_id not in self.history:
            self.history[user_id] = []
        
        message = {
            'role': role,  # 'user' or 'assistant'
            'content': content,
            'timestamp': datetime.now().isoformat()
        }
        
        self.history[user_id].append(message)
        self.save_history()
    
    def get_recent_messages(self, user_id: str, days: int = 7) -> List[Dict]:
        """Get messages from last N days"""
        if user_id not in self.history:
            return []
        
        cutoff_date = datetime.now() - timedelta(days=days)
        recent_messages = []
        
        for msg in self.history[user_id]:
            msg_date = datetime.fromisoformat(msg['timestamp'])
            if msg_date >= cutoff_date:
                recent_messages.append({
                    'role': msg['role'],
                    'content': msg['content']
                })
        
        return recent_messages
    
    def cleanup_old_messages(self):
        """Remove messages older than 7 days"""
        cutoff_date = datetime.now() - timedelta(days=7)
        
        for user_id in self.history:
            self.history[user_id] = [
                msg for msg in self.history[user_id]
                if datetime.fromisoformat(msg['timestamp']) >= cutoff_date
            ]
        
        self.save_history()
    
    def get_conversation_summary(self, user_id: str) -> str:
        """Get a summary of recent conversation for context"""
        messages = self.get_recent_messages(user_id, days=7)
        
        if not messages:
            return "No recent conversation history."
        
        # Return last 10 messages for context
        recent = messages[-10:] if len(messages) > 10 else messages
        summary = "\n".join([f"{m['role']}: {m['content'][:100]}" for m in recent])
        return summary

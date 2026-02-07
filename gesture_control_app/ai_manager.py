"""
AI Manager Module
Handles interactions with Groq AI API
"""

import os
from groq import Groq
from typing import List, Dict, Optional

class AiManager:
    """Manages AI chat interactions using Groq"""
    
    def __init__(self, api_key: str):
        """
        Initialize the AI manager
        
        Args:
            api_key: Groq API key
        """
        self.client = Groq(api_key=api_key)
        self.model = "llama-3.3-70b-versatile"
        self.history: List[Dict[str, str]] = [
            {
                "role": "system",
                "content": "You are a helpful AI assistant integrated into a Hand Gesture Control System. "
                           "You help users configure gestures, troubleshoot issues, and understand how the app works. "
                           "The app uses MediaPipe for hand tracking and PyAutoGUI for executing actions like scrolling, "
                           "keyboard shortcuts, and mouse clicks. Keep your responses concise and helpful."
            }
        ]
        
    def get_response(self, user_message: str) -> str:
        """
        Get a response from Groq AI
        
        Args:
            user_message: The message from the user
            
        Returns:
            AI's response string
        """
        # Add user message to history
        self.history.append({"role": "user", "content": user_message})
        
        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=self.history,
                temperature=0.7,
                max_tokens=1024,
                top_p=1,
                stream=False,
                stop=None,
            )
            
            response_content = completion.choices[0].message.content
            
            # Add AI response to history
            self.history.append({"role": "assistant", "content": response_content})
            
            return response_content
            
        except Exception as e:
            error_msg = f"Error communicating with AI: {str(e)}"
            print(error_msg)
            return error_msg

    def clear_history(self):
        """Reset chat history to system prompt only"""
        system_prompt = self.history[0]
        self.history = [system_prompt]

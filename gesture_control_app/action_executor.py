"""
Action Executor Module
Executes system actions based on detected gestures using PyAutoGUI
"""

import pyautogui
import time
import pygetwindow as gw
from typing import Dict, Optional, List


class ActionExecutor:
    """Executes keyboard, mouse, and scroll actions"""
    
    def __init__(self):
        """Initialize action executor"""
        # Set PyAutoGUI safety features
        pyautogui.FAILSAFE = True  # Move mouse to corner to abort
        pyautogui.PAUSE = 0.05  # Small pause between actions
        
        self.last_action_time = 0
        self.action_cooldown = 0.3  # Minimum time between actions (seconds)
        self.target_window_title = None  # Track which window to send actions to
        
    def execute_action(self, action_config: Dict) -> bool:
        """
        Execute an action based on configuration
        
        Args:
            action_config: Dictionary with action details
                {
                    "action": "scroll" | "keyboard" | "click" | "move",
                    "direction": "up" | "down" | "left" | "right",  # for scroll
                    "speed": int,  # scroll speed
                    "key": str,  # keyboard key or combination
                    "button": "left" | "right" | "middle",  # mouse button
                    "x": int, "y": int  # for mouse move
                }
        
        Returns:
            True if action executed successfully
        """
        # Check cooldown
        current_time = time.time()
        if current_time - self.last_action_time < self.action_cooldown:
            return False
        
        action_type = action_config.get("action")
        
        try:
            # No need to activate window - scroll goes to window under cursor
            # User should hover mouse over Instagram/YouTube
            
            if action_type == "scroll":
                self._execute_scroll(action_config)
            elif action_type == "keyboard":
                self._execute_keyboard(action_config)
            elif action_type == "click":
                self._execute_click(action_config)
            elif action_type == "move":
                self._execute_move(action_config)
            elif action_type == "none":
                return False
            else:
                return False
            
            self.last_action_time = current_time
            return True
            
        except Exception as e:
            print(f"Error executing action: {e}")
            return False
    
    def _execute_scroll(self, config: Dict):
        """Execute scroll action"""
        direction = config.get("direction", "up")
        speed = config.get("speed", 3)
        
        # PyAutoGUI scroll: positive = up, negative = down
        scroll_amount = speed * 100
        
        if direction == "up":
            pyautogui.scroll(scroll_amount)
        elif direction == "down":
            pyautogui.scroll(-scroll_amount)
        elif direction == "left":
            pyautogui.hscroll(-scroll_amount)
        elif direction == "right":
            pyautogui.hscroll(scroll_amount)
    
    def _execute_keyboard(self, config: Dict):
        """Execute keyboard action"""
        key = config.get("key", "")
        
        if not key:
            return
        
        # Handle key combinations (e.g., "ctrl+c", "shift+n")
        if "+" in key:
            keys = key.split("+")
            pyautogui.hotkey(*keys)
        else:
            pyautogui.press(key)
    
    def _execute_click(self, config: Dict):
        """Execute mouse click action"""
        button = config.get("button", "left")
        clicks = config.get("clicks", 1)
        
        pyautogui.click(button=button, clicks=clicks)
    
    def _execute_move(self, config: Dict):
        """Execute mouse move action"""
        x = config.get("x", 0)
        y = config.get("y", 0)
        duration = config.get("duration", 0.2)
        
        pyautogui.moveTo(x, y, duration=duration)
    
    def _activate_target_window(self):
        """Click on target window to ensure focus without minimizing our app"""
        try:
            if not self.target_window_title:
                return
            
            # Find the target window
            all_windows = gw.getAllWindows()
            for window in all_windows:
                if window.title == self.target_window_title:
                    if not window.isMinimized and window.visible:
                        # Get window position and click on it to give it focus
                        # This won't minimize our app
                        try:
                            # Click in the center of the window
                            center_x = window.left + (window.width // 2)
                            center_y = window.top + (window.height // 2)
                            
                            # Store current mouse position
                            original_pos = pyautogui.position()
                            
                            # Quick click on target window
                            pyautogui.click(center_x, center_y)
                            pyautogui.moveTo(original_pos[0], original_pos[1], duration=0)
                            
                            time.sleep(0.02)  # Tiny delay for focus
                            print(f"🎯 Focused on: {self.target_window_title}")
                        except:
                            pass
                        return
        except Exception as e:
            print(f"⚠️ Could not focus window: {e}")
    
    def set_target_window(self, window_title: str):
        """Set the target window for actions"""
        self.target_window_title = window_title
    
    def get_active_window_title(self) -> str:
        """
        Get the title of the currently active window (excluding gesture control app)
        
        Returns:
            Window title as string
        """
        try:
            # Get all windows
            all_windows = gw.getAllWindows()
            
            # Filter out our own app window and find the top window
            our_app_keywords = ["Hand Gesture Control", "gesture_control_app"]
            
            for window in all_windows:
                if not window.title:
                    continue
                    
                # Skip our own window
                is_our_app = any(keyword.lower() in window.title.lower() for keyword in our_app_keywords)
                if is_our_app:
                    continue
                
                # Skip minimized windows
                if window.isMinimized:
                    continue
                
                # Get the first valid window that's not our app
                # This will be the window the user is actually looking at
                if window.visible and window.title.strip():
                    title = window.title
                    # Debug: Print window title occasionally
                    import random
                    if random.randint(1, 30) == 1:
                        print(f"📺 Detected Window: '{title}'")
                    return title
            
            # Fallback: try getting active window
            active_window = gw.getActiveWindow()
            if active_window and active_window.title:
                return active_window.title
                
            return ""
        except Exception as e:
            print(f"❌ Error getting active window: {e}")
            return ""
    
    def is_application_active(self, app_keywords: List[str]) -> bool:
        """
        Check if an application is currently active
        
        Args:
            app_keywords: List of keywords to match in window title
            
        Returns:
            True if any keyword matches active window
        """
        active_title = self.get_active_window_title().lower()
        
        for keyword in app_keywords:
            if keyword.lower() in active_title:
                return True
        
        return False
    
    def set_cooldown(self, cooldown_seconds: float):
        """Set action cooldown period"""
        self.action_cooldown = cooldown_seconds

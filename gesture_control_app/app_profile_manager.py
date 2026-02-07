"""
Application Profile Manager
Manages gesture-to-action mappings for different applications
"""

import json
import os
from typing import Dict, Optional, List


class ProfileManager:
    """Manages application-specific gesture profiles"""
    
    def __init__(self, config_path: str = "config/profiles.json"):
        """
        Initialize profile manager
        
        Args:
            config_path: Path to profiles configuration file
        """
        self.config_path = config_path
        self.profiles: Dict = {}
        self.current_profile = "Global"
        self.load_profiles()
    
    def load_profiles(self) -> bool:
        """
        Load profiles from JSON file
        
        Returns:
            True if loaded successfully
        """
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as f:
                    self.profiles = json.load(f)
                return True
            else:
                # Create default profiles
                self.profiles = self._create_default_profiles()
                self.save_profiles()
                return True
        except Exception as e:
            print(f"Error loading profiles: {e}")
            self.profiles = self._create_default_profiles()
            return False
    
    def save_profiles(self) -> bool:
        """
        Save profiles to JSON file
        
        Returns:
            True if saved successfully
        """
        try:
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            with open(self.config_path, 'w') as f:
                json.dump(self.profiles, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving profiles: {e}")
            return False
    
    def get_action_for_gesture(self, gesture: str, app_name: Optional[str] = None) -> Optional[Dict]:
        """
        Get action configuration for a gesture
        
        Args:
            gesture: Gesture name (e.g., "index_up")
            app_name: Application name (uses current_profile if None)
            
        Returns:
            Action configuration dictionary or None
        """
        if app_name is None:
            app_name = self.current_profile
        
        # Try to get from specific app profile
        if app_name in self.profiles:
            gestures = self.profiles[app_name].get("gestures", {})
            if gesture in gestures:
                return gestures[gesture]
        
        # Fallback to Global profile
        if "Global" in self.profiles:
            gestures = self.profiles["Global"].get("gestures", {})
            if gesture in gestures:
                return gestures[gesture]
        
        return None
    
    def set_active_profile(self, active_window_title: str):
        """
        Set current profile based on active window title
        
        Args:
            active_window_title: Title of currently active window
        """
        if not active_window_title:
            return
            
        active_title_lower = active_window_title.lower()
        
        # Check each profile's window_titles
        for profile_name, profile_data in self.profiles.items():
            if profile_name == "Global":
                continue
            
            window_titles = profile_data.get("window_titles", [])
            for title_keyword in window_titles:
                if title_keyword.lower() in active_title_lower:
                    if self.current_profile != profile_name:
                        print(f"🔄 Profile switched: {self.current_profile} → {profile_name}")
                        print(f"   Window: {active_window_title}")
                    self.current_profile = profile_name
                    return
        
        # Fallback to Global
        if self.current_profile != "Global":
            print(f"🌍 Profile switched to Global")
        self.current_profile = "Global"
    
    def add_profile(self, app_name: str, window_titles: List[str]) -> bool:
        """
        Add a new application profile
        
        Args:
            app_name: Name of the application
            window_titles: List of window title keywords to match
            
        Returns:
            True if added successfully
        """
        if app_name in self.profiles:
            return False
        
        self.profiles[app_name] = {
            "gestures": {},
            "window_titles": window_titles
        }
        
        return self.save_profiles()
    
    def remove_profile(self, app_name: str) -> bool:
        """Remove an application profile"""
        if app_name in self.profiles and app_name != "Global":
            del self.profiles[app_name]
            return self.save_profiles()
        return False
    
    def add_gesture_mapping(self, app_name: str, gesture: str, action_config: Dict) -> bool:
        """
        Add or update gesture mapping for an application
        
        Args:
            app_name: Application name
            gesture: Gesture name
            action_config: Action configuration dictionary
            
        Returns:
            True if added successfully
        """
        if app_name not in self.profiles:
            return False
        
        if "gestures" not in self.profiles[app_name]:
            self.profiles[app_name]["gestures"] = {}
        
        self.profiles[app_name]["gestures"][gesture] = action_config
        
        return self.save_profiles()
    
    def remove_gesture_mapping(self, app_name: str, gesture: str) -> bool:
        """Remove a gesture mapping"""
        if app_name in self.profiles:
            gestures = self.profiles[app_name].get("gestures", {})
            if gesture in gestures:
                del gestures[gesture]
                return self.save_profiles()
        return False
    
    def get_all_profiles(self) -> Dict:
        """Get all profiles"""
        return self.profiles
    
    def get_profile(self, app_name: str) -> Optional[Dict]:
        """Get specific profile"""
        return self.profiles.get(app_name)
    
    def _create_default_profiles(self) -> Dict:
        """Create default profiles"""
        return {
            "Instagram": {
                "gestures": {
                    "index_up": {
                        "action": "keyboard",
                        "key": "down",
                        "description": "Next reel"
                    },
                    "peace": {
                        "action": "keyboard",
                        "key": "up",
                        "description": "Previous reel"
                    },
                    "thumbs_up": {
                        "action": "click",
                        "button": "left",
                        "clicks": 2,
                        "description": "Like post/reel"
                    },
                    "palm_open": {
                        "action": "keyboard",
                        "key": "volumeup",
                        "description": "Volume Up"
                    },
                    "rock_sign": {
                        "action": "keyboard",
                        "key": "volumedown",
                        "description": "Volume Down"
                    }
                },
                "window_titles": ["Instagram", "instagram.com"]
            },
            "YouTube": {
                "gestures": {
                    "peace": {
                        "action": "keyboard",
                        "key": "space",
                        "description": "Play/Pause"
                    },
                    "thumbs_up": {
                        "action": "keyboard",
                        "key": "f",
                        "description": "Fullscreen"
                    },
                    "palm_open": {
                        "action": "keyboard",
                        "key": "volumeup",
                        "description": "Volume Up"
                    },
                    "rock_sign": {
                        "action": "keyboard",
                        "key": "volumedown",
                        "description": "Volume Down"
                    }
                },
                "window_titles": ["YouTube", "youtube.com"]
            },
            "Global": {
                "gestures": {
                    "index_up": {
                        "action": "none",
                        "description": "Idle"
                    },
                    "palm_open": {
                        "action": "keyboard",
                        "key": "volumeup",
                        "description": "Volume Up"
                    },
                    "rock_sign": {
                        "action": "keyboard",
                        "key": "volumedown",
                        "description": "Volume Down"
                    }
                },
                "window_titles": ["*"]
            }
        }



"""
Main GUI Application
Hand Gesture Control System with real-time camera preview and configuration
"""

import tkinter as tk
from tkinter import ttk, messagebox
import cv2
from PIL import Image, ImageTk
import threading
import time
from typing import Optional
import os

from hand_tracker import HandTracker
from gesture_detector import GestureDetector
from action_executor import ActionExecutor
from app_profile_manager import ProfileManager
from ai_manager import AiManager


class GestureControlApp:
    """Main application window"""
    
    def __init__(self, root: tk.Tk):
        """Initialize the application"""
        self.root = root
        self.root.title("Hand Gesture Control System")
        self.root.geometry("1000x700")
        self.root.configure(bg="#1e1e2e")
        
        # Initialize components
        self.hand_tracker = HandTracker(detection_confidence=0.8, tracking_confidence=0.75)
        self.gesture_detector = GestureDetector(
            cooldown_ms=300,           # Reduced from 500ms for faster repeat
            confirmation_frames=1,      # Reduced from 3 for instant detection
            sensitivity=1.0,
            smoothing_factor=0.7        # Increased from 0.5 for more responsiveness
        )
        self.action_executor = ActionExecutor()
        self.profile_manager = ProfileManager()
        
        # Camera settings
        self.camera_running = False
        self.camera_id = 0
        
        # AI Manager
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            messagebox.showwarning("Warning", "GROQ_API_KEY not found in environment variables.\nAI features will be disabled.")
            api_key = "dummy_key_to_prevent_crash" # Fallback or handle gracefully in AiManager
        
        self.ai_manager = AiManager(api_key=api_key)
        
        # State variables
        self.current_gesture = "None"
        self.current_profile = "Global"
        self.fps = 0
        self.show_skeleton = True
        
        # Control mode: "gesture" or "cursor"
        self.control_mode = "gesture"  # Default to gesture mode
        
        # Get screen dimensions for cursor mode
        import pyautogui
        self.screen_width, self.screen_height = pyautogui.size()
        self.smoothing_x = 0
        self.smoothing_y = 0
        self.prev_cursor_x = self.screen_width // 2
        self.prev_cursor_y = self.screen_height // 2
        
        # Click cooldown management
        self.last_left_click = 0
        self.last_right_click = 0
        self.click_cooldown = 0.5  # 500ms cooldown
        
        # Click state tracking for visual feedback
        self.left_click_feedback = 0
        self.right_click_feedback = 0
        
        # Create UI
        self._create_ui()
        
        # Start camera
        self.start_camera()
        
        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def _create_ui(self):
        """Create the user interface"""
        # Main container
        main_frame = tk.Frame(self.root, bg="#1e1e2e")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Left panel - Camera feed
        left_panel = tk.Frame(main_frame, bg="#2e2e3e", relief=tk.RIDGE, bd=2)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        # Camera label
        camera_title = tk.Label(left_panel, text="📹 Live Camera Feed", 
                               font=("Segoe UI", 14, "bold"), 
                               bg="#2e2e3e", fg="#ffffff")
        camera_title.pack(pady=10)
        
        # Video display
        self.video_label = tk.Label(left_panel, bg="#000000")
        self.video_label.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        
        # Status bar
        status_frame = tk.Frame(left_panel, bg="#2e2e3e")
        status_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.gesture_label = tk.Label(status_frame, 
                                     text="Gesture: None", 
                                     font=("Segoe UI", 11),
                                     bg="#2e2e3e", fg="#00ff88")
        self.gesture_label.pack(side=tk.LEFT, padx=5)
        
        self.fps_label = tk.Label(status_frame, 
                                 text="FPS: 0", 
                                 font=("Segoe UI", 11),
                                 bg="#2e2e3e", fg="#88aaff")
        self.fps_label.pack(side=tk.RIGHT, padx=5)
        
        # Right panel - Controls
        right_panel = tk.Frame(main_frame, bg="#2e2e3e", relief=tk.RIDGE, bd=2, width=300)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, padx=(5, 0))
        right_panel.pack_propagate(False)
        
        # Control title
        control_title = tk.Label(right_panel, text="⚙️ Control Panel", 
                                font=("Segoe UI", 14, "bold"),
                                bg="#2e2e3e", fg="#ffffff")
        control_title.pack(pady=10)
        
        # Notebook for tabs
        self.notebook = ttk.Notebook(right_panel)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Create tabs
        self._create_status_tab()
        self._create_profiles_tab()
        self._create_ai_tab()
        self._create_settings_tab()
    
    def _create_status_tab(self):
        """Create status/info tab"""
        tab = tk.Frame(self.notebook, bg="#2e2e3e")
        self.notebook.add(tab, text="Status")
        
        # Current profile
        profile_frame = tk.LabelFrame(tab, text="Active Profile", 
                                     bg="#2e2e3e", fg="#ffffff",
                                     font=("Segoe UI", 10, "bold"))
        profile_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.profile_label = tk.Label(profile_frame, text="Global", 
                                     font=("Segoe UI", 12),
                                     bg="#2e2e3e", fg="#ffaa00")
        self.profile_label.pack(pady=10)
        
        # Active window
        window_frame = tk.LabelFrame(tab, text="Active Window", 
                                    bg="#2e2e3e", fg="#ffffff",
                                    font=("Segoe UI", 10, "bold"))
        window_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.window_label = tk.Label(window_frame, text="No window detected", 
                                    font=("Segoe UI", 9),
                                    bg="#2e2e3e", fg="#aaaaaa",
                                    wraplength=250)
        self.window_label.pack(pady=10)
        
        # Last action
        action_frame = tk.LabelFrame(tab, text="Last Action", 
                                    bg="#2e2e3e", fg="#ffffff",
                                    font=("Segoe UI", 10, "bold"))
        action_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.action_label = tk.Label(action_frame, text="None", 
                                    font=("Segoe UI", 9),
                                    bg="#2e2e3e", fg="#aaaaaa",
                                    wraplength=250)
        self.action_label.pack(pady=10)
        
        # Control buttons
        button_frame = tk.Frame(tab, bg="#2e2e3e")
        button_frame.pack(fill=tk.X, padx=10, pady=20)
        
        self.toggle_btn = tk.Button(button_frame, text="⏸ Pause Detection",
                                    command=self.toggle_detection,
                                    bg="#ff6666", fg="#ffffff",
                                    font=("Segoe UI", 10, "bold"),
                                    relief=tk.FLAT, cursor="hand2")
        self.toggle_btn.pack(fill=tk.X, pady=5)
        
        refresh_btn = tk.Button(button_frame, text="🔄 Refresh Profiles",
                               command=self.refresh_profiles,
                               bg="#6666ff", fg="#ffffff",
                               font=("Segoe UI", 10, "bold"),
                               relief=tk.FLAT, cursor="hand2")
        refresh_btn.pack(fill=tk.X, pady=5)
    
    def _create_profiles_tab(self):
        """Create profiles management tab"""
        tab = tk.Frame(self.notebook, bg="#2e2e3e")
        self.notebook.add(tab, text="Profiles")
        
        # Profile list
        list_frame = tk.LabelFrame(tab, text="Available Profiles",
                                  bg="#2e2e3e", fg="#ffffff",
                                  font=("Segoe UI", 10, "bold"))
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Scrollable listbox
        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.profile_listbox = tk.Listbox(list_frame, 
                                         yscrollcommand=scrollbar.set,
                                         bg="#1e1e2e", fg="#ffffff",
                                         font=("Segoe UI", 10),
                                         selectmode=tk.SINGLE)
        self.profile_listbox.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        scrollbar.config(command=self.profile_listbox.yview)
        
        # Populate profiles
        self._populate_profiles()
        
        # Buttons
        btn_frame = tk.Frame(tab, bg="#2e2e3e")
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        
        view_btn = tk.Button(btn_frame, text="👁 View Profile",
                            command=self.view_profile,
                            bg="#4444aa", fg="#ffffff",
                            font=("Segoe UI", 9, "bold"),
                            relief=tk.FLAT, cursor="hand2")
        view_btn.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)
        
        edit_btn = tk.Button(btn_frame, text="✏️ Edit",
                            command=self.edit_profile,
                            bg="#44aa44", fg="#ffffff",
                            font=("Segoe UI", 9, "bold"),
                            relief=tk.FLAT, cursor="hand2")
        edit_btn.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)

    def _create_ai_tab(self):
        """Create AI Assistant tab"""
        tab = tk.Frame(self.notebook, bg="#2e2e3e")
        self.notebook.add(tab, text="AI Assistant")
        
        # Chat history area
        chat_frame = tk.Frame(tab, bg="#1e1e2e")
        chat_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(10, 5))
        
        self.chat_history = tk.Text(chat_frame, bg="#1e1e2e", fg="#ffffff",
                                   font=("Segoe UI", 10), state=tk.DISABLED,
                                   wrap=tk.WORD, relief=tk.FLAT)
        self.chat_history.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        scrollbar = tk.Scrollbar(chat_frame, command=self.chat_history.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.chat_history.config(yscrollcommand=scrollbar.set)
        
        # Input area
        input_frame = tk.Frame(tab, bg="#2e2e3e")
        input_frame.pack(fill=tk.X, padx=10, pady=(5, 10))
        
        self.chat_input = tk.Entry(input_frame, bg="#1e1e2e", fg="#ffffff",
                                  font=("Segoe UI", 10), insertbackground="#ffffff",
                                  relief=tk.FLAT)
        self.chat_input.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5), ipady=5)
        self.chat_input.bind("<Return>", lambda e: self._send_ai_message())
        
        send_btn = tk.Button(input_frame, text="Send", command=self._send_ai_message,
                            bg="#44aa44", fg="#ffffff", font=("Segoe UI", 9, "bold"),
                            relief=tk.FLAT, cursor="hand2", padx=10)
        send_btn.pack(side=tk.RIGHT)
        
        # Welcome message
        self._append_chat("AI", "Hello! I'm your Gesture Control Assistant. How can I help you today?")

    def _append_chat(self, sender: str, message: str):
        """Append a message to the chat history"""
        self.chat_history.config(state=tk.NORMAL)
        if sender == "You":
            self.chat_history.insert(tk.END, f"\n{sender}: ", "user_tag")
            self.chat_history.tag_config("user_tag", foreground="#88aaff", font=("Segoe UI", 10, "bold"))
        else:
            self.chat_history.insert(tk.END, f"\n{sender}: ", "ai_tag")
            self.chat_history.tag_config("ai_tag", foreground="#ffaa00", font=("Segoe UI", 10, "bold"))
            
        self.chat_history.insert(tk.END, f"{message}\n")
        self.chat_history.config(state=tk.DISABLED)
        self.chat_history.see(tk.END)

    def _send_ai_message(self):
        """Send message to AI and update UI"""
        message = self.chat_input.get().strip()
        if not message:
            return
            
        self.chat_input.delete(0, tk.END)
        self._append_chat("You", message)
        
        # Disable input while processing
        self.chat_input.config(state=tk.DISABLED)
        
        # Process in thread
        threading.Thread(target=self._get_ai_response, args=(message,), daemon=True).start()

    def _get_ai_response(self, message: str):
        """Get response from AI manager in background"""
        try:
            response = self.ai_manager.get_response(message)
            self.root.after(0, lambda: self._append_chat("AI", response))
        except Exception as e:
            self.root.after(0, lambda: self._append_chat("System", f"Error: {str(e)}"))
        finally:
            self.root.after(0, lambda: self.chat_input.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.chat_input.focus_set())
    
    def _create_settings_tab(self):
        """Create settings tab"""
        tab = tk.Frame(self.notebook, bg="#2e2e3e")
        self.notebook.add(tab, text="Settings")
        
        # Control Mode Selection
        mode_frame = tk.LabelFrame(tab, text="Control Mode",
                                   bg="#2e2e3e", fg="#ffffff",
                                   font=("Segoe UI", 10, "bold"))
        mode_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.mode_var = tk.StringVar(value="gesture")
        
        gesture_radio = tk.Radiobutton(mode_frame, text="🖐️ Gesture Mode",
                                      variable=self.mode_var,
                                      value="gesture",
                                      command=self._switch_mode,
                                      bg="#2e2e3e", fg="#ffffff",
                                      selectcolor="#1e1e2e",
                                      font=("Segoe UI", 10))
        gesture_radio.pack(anchor=tk.W, padx=10, pady=5)
        
        gesture_desc = tk.Label(mode_frame, 
                               text="  Use hand gestures to control apps\n  (Scroll, volume, etc.)",
                               bg="#2e2e3e", fg="#888888",
                               font=("Segoe UI", 7),
                               justify=tk.LEFT)
        gesture_desc.pack(anchor=tk.W, padx=10, pady=(0, 10))
        
        cursor_radio = tk.Radiobutton(mode_frame, text="👆 Cursor Mode",
                                     variable=self.mode_var,
                                     value="cursor",
                                     command=self._switch_mode,
                                     bg="#2e2e3e", fg="#ffffff",
                                     selectcolor="#1e1e2e",
                                     font=("Segoe UI", 10))
        cursor_radio.pack(anchor=tk.W, padx=10, pady=5)
        
        cursor_desc = tk.Label(mode_frame, 
                              text="  Control cursor with index finger\n  Index+Pinky=Right click, Index+Thumb=Left click",
                              bg="#2e2e3e", fg="#888888",
                              font=("Segoe UI", 7),
                              justify=tk.LEFT)
        cursor_desc.pack(anchor=tk.W, padx=10, pady=(0, 10))
        
        # Camera settings
        cam_frame = tk.LabelFrame(tab, text="Camera Settings",
                                 bg="#2e2e3e", fg="#ffffff",
                                 font=("Segoe UI", 10, "bold"))
        cam_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Skeleton toggle
        self.skeleton_var = tk.BooleanVar(value=True)
        skeleton_check = tk.Checkbutton(cam_frame, text="Show Hand Skeleton",
                                       variable=self.skeleton_var,
                                       bg="#2e2e3e", fg="#ffffff",
                                       selectcolor="#1e1e2e",
                                       font=("Segoe UI", 9))
        skeleton_check.pack(anchor=tk.W, padx=10, pady=5)
        
        # FPS toggle
        self.fps_var = tk.BooleanVar(value=True)
        fps_check = tk.Checkbutton(cam_frame, text="Show FPS Counter",
                                  variable=self.fps_var,
                                  bg="#2e2e3e", fg="#ffffff",
                                  selectcolor="#1e1e2e",
                                  font=("Segoe UI", 9))
        fps_check.pack(anchor=tk.W, padx=10, pady=5)
        
        # Detection settings
        detect_frame = tk.LabelFrame(tab, text="Detection Settings",
                                    bg="#2e2e3e", fg="#ffffff",
                                    font=("Segoe UI", 10, "bold"))
        detect_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Sensitivity slider
        sens_label = tk.Label(detect_frame, text="Gesture Sensitivity:",
                            bg="#2e2e3e", fg="#ffffff",
                            font=("Segoe UI", 9))
        sens_label.pack(anchor=tk.W, padx=10, pady=(10, 0))
        
        self.sensitivity_var = tk.DoubleVar(value=1.0)
        sensitivity_slider = tk.Scale(detect_frame, from_=0.5, to=1.5,
                                    resolution=0.1,
                                    orient=tk.HORIZONTAL,
                                    variable=self.sensitivity_var,
                                    command=self._update_sensitivity,
                                    bg="#2e2e3e", fg="#ffffff",
                                    troughcolor="#1e1e2e")
        sensitivity_slider.pack(fill=tk.X, padx=10, pady=5)
        
        sens_help = tk.Label(detect_frame, 
                           text="Lower = more sensitive\nHigher = less sensitive",
                           bg="#2e2e3e", fg="#888888",
                           font=("Segoe UI", 7),
                           justify=tk.LEFT)
        sens_help.pack(anchor=tk.W, padx=10, pady=(0, 5))
        
        # Info
        info_frame = tk.LabelFrame(tab, text="About",
                                  bg="#2e2e3e", fg="#ffffff",
                                  font=("Segoe UI", 10, "bold"))
        info_frame.pack(fill=tk.X, padx=10, pady=10)
        
        info_text = tk.Label(info_frame,
                           text="Hand Gesture Control v1.0\n\n"
                                "Control your computer using\n"
                                "hand gestures detected by\n"
                                "your camera.\n\n"
                                "Powered by MediaPipe",
                           bg="#2e2e3e", fg="#aaaaaa",
                           font=("Segoe UI", 8),
                           justify=tk.LEFT)
        info_text.pack(padx=10, pady=10)
    
    def start_camera(self):
        """Start camera capture"""
        self.camera = cv2.VideoCapture(self.camera_id)
        self.camera_running = True
        
        # Start camera thread
        camera_thread = threading.Thread(target=self._camera_loop, daemon=True)
        camera_thread.start()
    
    def _camera_loop(self):
        """Main camera processing loop"""
        fps_start_time = time.time()
        fps_frame_count = 0
        
        while self.camera_running:
            ret, frame = self.camera.read()
            
            if not ret:
                continue
            
            # Flip frame horizontally for mirror effect
            frame = cv2.flip(frame, 1)
            
            # Check active window only in gesture mode (cursor mode is global)
            active_window = ""
            if self.control_mode == "gesture":
                active_window = self.action_executor.get_active_window_title()
                if active_window:
                    self.profile_manager.set_active_profile(active_window)
                    self.current_profile = self.profile_manager.current_profile
                    # Tell action executor which window to send actions to
                    self.action_executor.set_target_window(active_window)
                    self._update_ui_labels(self.current_gesture, active_window, "")
            else:
                # Cursor mode is global - works everywhere
                active_window = "GLOBAL CURSOR MODE - Works Everywhere"
                self.current_profile = "Cursor Control"
                self._update_ui_labels(self.current_gesture, active_window, "")
            
            # Process hand tracking
            show_skel = self.skeleton_var.get()
            frame = self.hand_tracker.find_hands(frame, draw=show_skel)
            
            # Detect gesture / control cursor based on mode
            landmarks = self.hand_tracker.get_landmarks()
            if landmarks:
                if self.control_mode == "gesture":
                    # GESTURE MODE - Original functionality
                    gesture = self.gesture_detector.detect_gesture(landmarks)
                    
                    if gesture:
                        self.current_gesture = gesture
                        
                        # Get action for gesture based on current profile
                        action_config = self.profile_manager.get_action_for_gesture(gesture)
                        
                        if action_config and action_config.get("action") != "none":
                            # Execute action
                            success = self.action_executor.execute_action(action_config)
                            
                            if success:
                                action_desc = action_config.get("description", str(action_config))
                                self._update_ui_labels(gesture, active_window, action_desc)
                                print(f"✅ Executed: {gesture} → {action_desc} (Profile: {self.current_profile})")
                
                elif self.control_mode == "cursor":
                    # CURSOR MODE - Professional hand tracking cursor control
                    import pyautogui
                    import math
                    from hand_tracker import HandLandmark
                    
                    # Get key landmarks
                    index_tip = landmarks[HandLandmark.INDEX_TIP]
                    index_mcp = landmarks[HandLandmark.INDEX_MCP]
                    index_pip = landmarks[HandLandmark.INDEX_PIP]
                    thumb_tip = landmarks[HandLandmark.THUMB_TIP]
                    thumb_ip = landmarks[HandLandmark.THUMB_IP]
                    thumb_mcp = landmarks[HandLandmark.THUMB_MCP]
                    pinky_tip = landmarks[HandLandmark.PINKY_TIP]
                    pinky_mcp = landmarks[HandLandmark.PINKY_MCP]
                    pinky_pip = landmarks[HandLandmark.PINKY_PIP]
                    middle_tip = landmarks[HandLandmark.MIDDLE_TIP]
                    middle_mcp = landmarks[HandLandmark.MIDDLE_MCP]
                    middle_pip = landmarks[HandLandmark.MIDDLE_PIP]
                    ring_tip = landmarks[HandLandmark.RING_TIP]
                    ring_mcp = landmarks[HandLandmark.RING_MCP]
                    wrist = landmarks[HandLandmark.WRIST]
                    
                    # Helper function to check if finger is REALLY extended
                    def is_finger_extended(tip, pip, mcp):
                        """Check if finger is extended - tip must be above both PIP and MCP"""
                        return tip[1] < pip[1] and tip[1] < mcp[1]
                    
                    # Special thumb check - stricter threshold
                    def is_thumb_extended(thumb_tip, thumb_ip, thumb_mcp, index_tip):
                        """Check if thumb is extended/opened"""
                        # Calculate distance from thumb to index
                        thumb_index_dist = math.sqrt((thumb_tip[0] - index_tip[0])**2 + 
                                                    (thumb_tip[1] - index_tip[1])**2)
                        # Stricter threshold: 130px - only when thumb is REALLY open
                        # Also check horizontal spread to ensure thumb is moving away
                        horizontal_spread = abs(thumb_tip[0] - thumb_mcp[0])
                        
                        is_far = thumb_index_dist > 130  # Stricter threshold
                        is_spreading = horizontal_spread > 50  # Thumb must spread more
                        
                        return is_far and is_spreading
                    
                    def is_pinky_extended(pinky_tip, pinky_pip, pinky_mcp, wrist):
                        """Check if pinky is REALLY extended"""
                        # Pinky tip must be CLEARLY above both joints
                        # AND must be at least 60px away from MCP (to avoid false positives)
                        tip_above_pip = pinky_tip[1] < pinky_pip[1] - 10
                        tip_above_mcp = pinky_tip[1] < pinky_mcp[1] - 20
                        
                        # Calculate actual extension distance
                        extension_dist = math.sqrt((pinky_tip[0] - pinky_mcp[0])**2 + 
                                                  (pinky_tip[1] - pinky_mcp[1])**2)
                        is_extended = extension_dist > 60  # Minimum extension distance
                        
                        return tip_above_pip and tip_above_mcp and is_extended
                    
                    # Detect extended fingers with VERY STRICT checks
                    index_extended = is_finger_extended(index_tip, index_pip, index_mcp)
                    thumb_extended = is_thumb_extended(thumb_tip, thumb_ip, thumb_mcp, index_tip)
                    pinky_extended = is_pinky_extended(pinky_tip, pinky_pip, pinky_mcp, wrist)
                    middle_extended = is_finger_extended(middle_tip, middle_pip, middle_mcp)
                    ring_extended = is_finger_extended(ring_tip, ring_mcp, ring_mcp)
                    
                    # Calculate distances for debugging
                    thumb_index_dist = math.sqrt((thumb_tip[0] - index_tip[0])**2 + 
                                                (thumb_tip[1] - index_tip[1])**2)
                    
                    # FIST DETECTION - Check if all fingers are closed
                    # If no fingers are extended, it's a fist
                    is_fist = not (index_extended or middle_extended or ring_extended or pinky_extended or thumb_extended)
                    
                    current_time = time.time()
                    
                    # Only move cursor if index is extended AND not a fist
                    if index_extended and not is_fist:
                        # === CURSOR MOVEMENT ===
                        cam_x = index_tip[0]
                        cam_y = index_tip[1]
                        
                        # Get frame dimensions
                        frame_h, frame_w = frame.shape[:2]
                        
                        # Map to screen coordinates with boundary padding
                        padding = 0.05
                        normalized_x = (cam_x / frame_w - padding) / (1 - 2 * padding)
                        normalized_y = (cam_y / frame_h - padding) / (1 - 2 * padding)
                        
                        # Clamp to screen bounds
                        normalized_x = max(0, min(1, normalized_x))
                        normalized_y = max(0, min(1, normalized_y))
                        
                        target_x = int(normalized_x * self.screen_width)
                        target_y = int(normalized_y * self.screen_height)
                        
                        # Adaptive smoothing
                        distance_moved = math.sqrt(
                            (target_x - self.prev_cursor_x)**2 + 
                            (target_y - self.prev_cursor_y)**2
                        )
                        
                        if distance_moved > 100:
                            alpha = 0.4
                        elif distance_moved > 50:
                            alpha = 0.3
                        else:
                            alpha = 0.2
                        
                        self.smoothing_x = int(alpha * target_x + (1 - alpha) * self.prev_cursor_x)
                        self.smoothing_y = int(alpha * target_y + (1 - alpha) * self.prev_cursor_y)
                        
                        # Update cursor position
                        pyautogui.moveTo(self.smoothing_x, self.smoothing_y, duration=0)
                        
                        self.prev_cursor_x = self.smoothing_x
                        self.prev_cursor_y = self.smoothing_y
                        
                        # Draw cursor indicator
                        cv2.circle(frame, (int(cam_x), int(cam_y)), 15, (0, 255, 255), 2)
                        cv2.circle(frame, (int(cam_x), int(cam_y)), 5, (0, 255, 255), -1)
                        
                        # === GESTURE DETECTION - PRIORITY ORDER MATTERS! ===
                        
                        # FIRST: Check volume controls (all fingers involved)
                        # This prevents palm gesture from triggering clicks
                        
                        # VOLUME UP: All fingers extended (open palm)
                        if index_extended and middle_extended and ring_extended and pinky_extended and thumb_extended:
                            if hasattr(self, 'last_volume_gesture'):
                                if (current_time - self.last_volume_gesture) > 0.5:
                                    self.action_executor.execute_action({"action": "volume_up"})
                                    self.last_volume_gesture = current_time
                                    self.current_gesture = "Volume Up 🖐"
                                    print("🔊 Volume Up (All Fingers Open)")
                            else:
                                self.last_volume_gesture = current_time
                        
                        # VOLUME DOWN: 🤙 Rock gesture (thumb + pinky extended, others closed)
                        elif thumb_extended and pinky_extended and not index_extended and not middle_extended and not ring_extended:
                            if hasattr(self, 'last_volume_gesture'):
                                if (current_time - self.last_volume_gesture) > 0.5:
                                    self.action_executor.execute_action({"action": "volume_down"})
                                    self.last_volume_gesture = current_time
                                    self.current_gesture = "Volume Down 🤙"
                                    print("🔉 Volume Down (Rock Gesture)")
                            else:
                                self.last_volume_gesture = current_time
                        
                        # SECOND: Individual click gestures (only if NOT all fingers open)
                        
                        # LEFT CLICK: Index + Thumb extended (NOT all fingers)
                        elif index_extended and thumb_extended and not (middle_extended and ring_extended and pinky_extended):
                            if (current_time - self.last_left_click) > self.click_cooldown:
                                pyautogui.click()
                                self.last_left_click = current_time
                                self.left_click_feedback = 10
                                self.current_gesture = "Left Click"
                                print(f"🖱️ LEFT CLICK (Thumb Extended, dist: {thumb_index_dist:.0f}px)")
                        
                        # RIGHT CLICK: Index + Pinky extended (thumb MUST be closed)
                        elif index_extended and pinky_extended and not thumb_extended:
                            if (current_time - self.last_right_click) > self.click_cooldown:
                                pyautogui.rightClick()
                                self.last_right_click = current_time
                                self.right_click_feedback = 10
                                self.current_gesture = "Right Click"
                                print(f"🖱️ RIGHT CLICK (Pinky Extended)")
                        
                        else:
                            self.current_gesture = "Moving Cursor"
                        
                        # === VISUAL FEEDBACK ===
                        # Left click feedback
                        if self.left_click_feedback > 0:
                            cv2.circle(frame, (thumb_tip[0], thumb_tip[1]), 
                                     int(30 * (self.left_click_feedback / 10)), (0, 255, 0), 3)
                            cv2.putText(frame, "LEFT CLICK", (thumb_tip[0] - 50, thumb_tip[1] - 40),
                                      cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                            self.left_click_feedback -= 1
                        
                        # Right click feedback
                        if self.right_click_feedback > 0:
                            cv2.circle(frame, (pinky_tip[0], pinky_tip[1]), 
                                     int(30 * (self.right_click_feedback / 10)), (0, 0, 255), 3)
                            cv2.putText(frame, "RIGHT CLICK", (pinky_tip[0] - 60, pinky_tip[1] - 40),
                                      cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                            self.right_click_feedback -= 1
                        
                        # Draw finger status indicators - stricter thresholds
                        y_pos = 140
                        cv2.putText(frame, f"Thumb: {'OPEN' if thumb_extended else 'closed'} ({thumb_index_dist:.0f}px / need 130px)", 
                                  (10, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.45, 
                                  (0, 255, 0) if thumb_extended else (100, 100, 100), 2)
                        y_pos += 20
                        cv2.putText(frame, f"Pinky: {'OPEN' if pinky_extended else 'closed'}", 
                                  (10, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.45, 
                                  (0, 0, 255) if pinky_extended else (100, 100, 100), 2)
                        
                    elif is_fist:
                        self.current_gesture = "FIST - Cursor Paused"
                        # Draw "FIST" indicator
                        cv2.putText(frame, "FIST DETECTED - Cursor Paused", (50, 250),
                                  cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 255), 2)
                    else:
                        self.current_gesture = "Hand Idle - Extend Index to Move"
            else:
                self.current_gesture = "No hand detected"
            
            # Calculate FPS
            fps_frame_count += 1
            if fps_frame_count >= 10:
                fps_end_time = time.time()
                self.fps = fps_frame_count / (fps_end_time - fps_start_time)
                fps_start_time = time.time()
                fps_frame_count = 0
            
            # Display FPS on frame
            if self.fps_var.get():
                cv2.putText(frame, f"FPS: {int(self.fps)}", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # Display mode-specific info on frame
            if self.control_mode == "cursor":
                # Show cursor mode instructions prominently
                cv2.putText(frame, "CURSOR MODE - Works Everywhere", (10, 60),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                cv2.putText(frame, "Left Click: Open THUMB (with Index)", (10, 190),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                cv2.putText(frame, "Right Click: Open PINKY (with Index)", (10, 210),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
                cv2.putText(frame, "Volume Up: Open Hand (all fingers)", (10, 230),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 165, 0), 1)
                cv2.putText(frame, "Volume Down: Rock Gesture (Thumb+Pinky)", (10, 245),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 165, 0), 1)
            else:
                # Show active window in gesture mode
                window_display = active_window[:60] + "..." if len(active_window) > 60 else active_window
                cv2.putText(frame, f"Window: {window_display}", (10, 60),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 150, 255), 2)
            
            # Display active profile on frame
            cv2.putText(frame, f"Profile: {self.current_profile}", (10, 85),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 200, 0), 2)
            
            # Display gesture on frame
            cv2.putText(frame, f"Gesture: {self.current_gesture}", (10, 110),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            
            # Display gesture confirmation progress
            progress = self.gesture_detector.get_confirmation_progress()
            if progress > 0 and progress < 1.0:
                bar_width = int(200 * progress)
                cv2.rectangle(frame, (10, 125), (10 + bar_width, 135), (0, 255, 0), -1)
                cv2.rectangle(frame, (10, 125), (210, 135), (255, 255, 255), 1)
            
            # Convert to ImageTk
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(frame_rgb)
            img_tk = ImageTk.PhotoImage(image=img)
            
            # Update video label
            self.video_label.configure(image=img_tk)
            self.video_label.image = img_tk
            
            # Small delay
            time.sleep(0.01)
    
    def _update_ui_labels(self, gesture: str, window: str, action: str):
        """Update UI labels (thread-safe)"""
        self.root.after(0, lambda: self.gesture_label.config(text=f"Gesture: {gesture}"))
        self.root.after(0, lambda: self.fps_label.config(text=f"FPS: {int(self.fps)}"))
        self.root.after(0, lambda: self.profile_label.config(text=self.current_profile))
        self.root.after(0, lambda: self.window_label.config(text=window if window else "No window"))
        self.root.after(0, lambda: self.action_label.config(text=action))
    
    def toggle_detection(self):
        """Toggle gesture detection on/off"""
        # Placeholder for toggle functionality
        messagebox.showinfo("Info", "Detection toggle - coming soon!")
    
    def refresh_profiles(self):
        """Refresh profile list"""
        self.profile_manager.load_profiles()
        self._populate_profiles()
        messagebox.showinfo("Success", "Profiles refreshed!")
    
    def _populate_profiles(self):
        """Populate profile listbox"""
        self.profile_listbox.delete(0, tk.END)
        
        profiles = self.profile_manager.get_all_profiles()
        for profile_name in profiles.keys():
            self.profile_listbox.insert(tk.END, profile_name)
    
    def view_profile(self):
        """View selected profile details"""
        selection = self.profile_listbox.curselection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a profile")
            return
        
        profile_name = self.profile_listbox.get(selection[0])
        profile_data = self.profile_manager.get_profile(profile_name)
        
        # Create popup window
        popup = tk.Toplevel(self.root)
        popup.title(f"Profile: {profile_name}")
        popup.geometry("400x400")
        popup.configure(bg="#2e2e3e")
        
        # Title
        title = tk.Label(popup, text=f"📋 {profile_name}", 
                        font=("Segoe UI", 14, "bold"),
                        bg="#2e2e3e", fg="#ffffff")
        title.pack(pady=10)
        
        # Gestures
        gestures_frame = tk.Frame(popup, bg="#2e2e3e")
        gestures_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        gestures = profile_data.get("gestures", {})
        
        for gesture_name, action_config in gestures.items():
            gesture_label = tk.Label(gestures_frame,
                                    text=f"🖐 {gesture_name}",
                                    font=("Segoe UI", 10, "bold"),
                                    bg="#2e2e3e", fg="#00ff88",
                                    anchor=tk.W)
            gesture_label.pack(fill=tk.X, pady=2)
            
            action_text = action_config.get("description", str(action_config))
            action_label = tk.Label(gestures_frame,
                                   text=f"   → {action_text}",
                                   font=("Segoe UI", 9),
                                   bg="#2e2e3e", fg="#aaaaaa",
                                   anchor=tk.W)
            action_label.pack(fill=tk.X, pady=2)
    
    def edit_profile(self):
        """Edit selected profile"""
        messagebox.showinfo("Info", "Profile editing - coming soon!\n\n"
                                   "You can manually edit config/profiles.json")
    
    def _update_sensitivity(self, value):
        """Update gesture detector sensitivity"""
        self.gesture_detector.sensitivity = float(value)
    
    def _switch_mode(self):
        """Switch between gesture mode and cursor mode"""
        self.control_mode = self.mode_var.get()
        print(f"🔄 Switched to {self.control_mode.upper()} mode")
    
    def on_closing(self):
        """Handle window close"""
        self.camera_running = False
        
        if self.camera:
            self.camera.release()
        
        self.hand_tracker.release()
        self.root.destroy()


def main():
    """Main entry point"""
    root = tk.Tk()
    app = GestureControlApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

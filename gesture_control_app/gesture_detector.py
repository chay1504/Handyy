"""
Gesture Detector Module - Simplified for Reliability
Analyzes hand landmarks to recognize specific gestures
"""

import math
import numpy as np
from collections import deque
from typing import List, Tuple, Optional, Dict
from hand_tracker import HandLandmark


class GestureDetector:
    """Detects gestures from hand landmarks - optimized for speed and accuracy"""
    
    def __init__(self, 
                 cooldown_ms: int = 300,
                 confirmation_frames: int = 1,
                 sensitivity: float = 1.0,
                 smoothing_factor: float = 0.7):
        """
        Initialize gesture detector
        
        Args:
            cooldown_ms: Minimum time between gesture detections (milliseconds)
            confirmation_frames: Number of consecutive frames required to confirm gesture
            sensitivity: Detection sensitivity (0.5-1.5, default 1.0)
            smoothing_factor: Temporal smoothing (0.0-1.0, higher=more responsive)
        """
        self.cooldown_ms = cooldown_ms
        self.confirmation_frames = confirmation_frames
        self.sensitivity = sensitivity
        self.smoothing_factor = smoothing_factor
        
        self.last_gesture_time = 0
        self.previous_landmarks = None
        self.smoothed_landmarks = None
        self.gesture_buffer = deque(maxlen=5)
        self.confirmed_gesture = None
        self.confirmation_count = 0
        
    def detect_gesture(self, landmarks: List[Tuple[int, int, int]]) -> Optional[str]:
        """
        Detect gesture from hand landmarks
        
        Args:
            landmarks: List of 21 hand landmarks (x, y, z)
            
        Returns:
            Gesture name as string, or None
        """
        if not landmarks or len(landmarks) != 21:
            self._reset_confirmation()
            return None
        
        # Apply light smoothing
        landmarks = self._smooth_landmarks(landmarks)
        
        # Get finger states using simplified detection
        fingers_up = self._get_fingers_up(landmarks)
        
        # Detect gestures
        gesture = self._classify_gesture(fingers_up, landmarks)
        
        # Confirm gesture
        confirmed = self._confirm_gesture(gesture)
        
        # Store landmarks
        self.previous_landmarks = landmarks.copy()
        
        return confirmed
    
    def _smooth_landmarks(self, landmarks: List[Tuple[int, int, int]]) -> List[Tuple[int, int, int]]:
        """Apply light smoothing to reduce jitter"""
        if self.smoothed_landmarks is None:
            self.smoothed_landmarks = landmarks.copy()
            return landmarks
        
        smoothed = []
        alpha = self.smoothing_factor
        
        for i, (curr_x, curr_y, curr_z) in enumerate(landmarks):
            prev_x, prev_y, prev_z = self.smoothed_landmarks[i]
            
            smooth_x = int(alpha * curr_x + (1 - alpha) * prev_x)
            smooth_y = int(alpha * curr_y + (1 - alpha) * prev_y)
            smooth_z = alpha * curr_z + (1 - alpha) * prev_z
            
            smoothed.append((smooth_x, smooth_y, smooth_z))
        
        self.smoothed_landmarks = smoothed
        return smoothed
    
    def _confirm_gesture(self, gesture: str) -> Optional[str]:
        """Confirm gesture over multiple frames"""
        self.gesture_buffer.append(gesture)
        
        if gesture == self.confirmed_gesture:
            self.confirmation_count += 1
        else:
            self.confirmed_gesture = gesture
            self.confirmation_count = 1
        
        if self.confirmation_count >= self.confirmation_frames:
            return gesture
        
        return None
    
    def _reset_confirmation(self):
        """Reset gesture confirmation state"""
        self.confirmed_gesture = None
        self.confirmation_count = 0
    
    def _get_fingers_up(self, landmarks: List[Tuple[int, int, int]]) -> List[bool]:
        """
        Determine which fingers are extended - SIMPLIFIED
        Returns: List of 5 booleans [thumb, index, middle, ring, pinky]
        """
        fingers = []
        
        # Thumb - check horizontal distance from palm
        thumb_tip = landmarks[HandLandmark.THUMB_TIP]
        thumb_ip = landmarks[HandLandmark.THUMB_IP]
        index_mcp = landmarks[HandLandmark.INDEX_MCP]
        
        # Thumb is up if tip is far from index base
        thumb_dist = abs(thumb_tip[0] - index_mcp[0])
        thumb_up = thumb_dist > 50 and thumb_tip[1] < thumb_ip[1]
        fingers.append(thumb_up)
        
        # Other fingers - simple y-coordinate check with MCP reference
        finger_tips = [
            HandLandmark.INDEX_TIP,
            HandLandmark.MIDDLE_TIP,
            HandLandmark.RING_TIP,
            HandLandmark.PINKY_TIP
        ]
        finger_mcps = [
            HandLandmark.INDEX_MCP,
            HandLandmark.MIDDLE_MCP,
            HandLandmark.RING_MCP,
            HandLandmark.PINKY_MCP
        ]
        
        for tip_id, mcp_id in zip(finger_tips, finger_mcps):
            tip = landmarks[tip_id]
            mcp = landmarks[mcp_id]
            
            # Finger is up if tip is above MCP
            # Higher sensitivity threshold for better minute change detection
            is_up = tip[1] < (mcp[1] - 10)  # Reduced to 10 for better sensitivity and differentiation
            fingers.append(is_up)
        
        return fingers
    
    def _classify_gesture(self, fingers_up: List[bool], landmarks: List[Tuple[int, int, int]]) -> str:
        """
        Classify gesture based on finger states - STRICT differentiation
        fingers_up order: [thumb, index, middle, ring, pinky]
        """
        extended_count = sum(fingers_up)
        
        # Open palm - ALL 5 fingers up (check first to avoid conflicts)
        if extended_count == 5 and all(fingers_up):
            return "palm_open"
        
        # Fist - no fingers up
        if extended_count == 0:
            return "fist"
        
        # Peace sign - ONLY index AND middle up, others must be down
        # This is critical: peace must NOT have ring or pinky up
        if (fingers_up[1] and fingers_up[2] and 
            not fingers_up[3] and not fingers_up[4]):
            return "peace"
        
        # Index finger only up
        if fingers_up[1] and not any([fingers_up[0], fingers_up[2], fingers_up[3], fingers_up[4]]):
            return "index_up"
        
        # Thumbs up - only thumb extended
        if fingers_up[0] and not any(fingers_up[1:]):
            return "thumbs_up"
        
        # Rock sign - thumb and pinky up, middle fingers down (Volume Down)
        if fingers_up[0] and fingers_up[4] and not any(fingers_up[1:4]):
            return "rock_sign"
        
        # Three fingers up (index, middle, ring only)
        if (fingers_up[1] and fingers_up[2] and fingers_up[3] and 
            not fingers_up[4] and not fingers_up[0]):
            return "three"
        
        # Four fingers up (no thumb)
        if extended_count == 4 and not fingers_up[0]:
            return "four"
        
        return "unknown"
    
    def get_confirmation_progress(self) -> float:
        """Get gesture confirmation progress (0.0-1.0)"""
        return min(1.0, self.confirmation_count / max(1, self.confirmation_frames))
    
    def reset(self):
        """Reset gesture history and state"""
        self.previous_landmarks = None
        self.smoothed_landmarks = None
        self.gesture_buffer.clear()
        self._reset_confirmation()

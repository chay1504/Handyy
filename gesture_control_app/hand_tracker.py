"""
Hand Tracker Module
Uses MediaPipe to detect and track hand landmarks in real-time
"""

import cv2
import mediapipe as mp
import numpy as np
from typing import Optional, Tuple, List


class HandTracker:
    """Manages hand detection and tracking using MediaPipe"""
    
    def __init__(self, 
                 detection_confidence: float = 0.8,
                 tracking_confidence: float = 0.75,
                 max_hands: int = 1):
        """
        Initialize the hand tracker
        
        Args:
            detection_confidence: Minimum confidence for hand detection (0.0-1.0)
            tracking_confidence: Minimum confidence for hand tracking (0.0-1.0)
            max_hands: Maximum number of hands to detect
        """
        self.mp_hands = mp.solutions.hands
        self.mp_draw = mp.solutions.drawing_utils
        self.mp_draw_styles = mp.solutions.drawing_styles
        
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=max_hands,
            model_complexity=1,  # High accuracy mode (0=lite, 1=full)
            min_detection_confidence=detection_confidence,
            min_tracking_confidence=tracking_confidence
        )
        
        self.results = None
        self.frame_width = 0
        self.frame_height = 0
        
    def find_hands(self, frame: np.ndarray, draw: bool = True) -> np.ndarray:
        """
        Process frame and detect hands
        
        Args:
            frame: Input image frame (BGR format)
            draw: Whether to draw skeleton on the frame
            
        Returns:
            Processed frame with skeleton drawn (if draw=True)
        """
        # Store frame dimensions
        self.frame_height, self.frame_width, _ = frame.shape
        
        # Convert BGR to RGB (MediaPipe uses RGB)
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Process the frame
        self.results = self.hands.process(frame_rgb)
        
        # Draw hand landmarks if hands detected
        if draw and self.results.multi_hand_landmarks:
            for hand_landmarks in self.results.multi_hand_landmarks:
                # Draw landmarks and connections
                self.mp_draw.draw_landmarks(
                    frame,
                    hand_landmarks,
                    self.mp_hands.HAND_CONNECTIONS,
                    self.mp_draw_styles.get_default_hand_landmarks_style(),
                    self.mp_draw_styles.get_default_hand_connections_style()
                )
        
        return frame
    
    def get_landmarks(self, hand_index: int = 0) -> Optional[List[Tuple[int, int, int]]]:
        """
        Get hand landmark positions in pixel coordinates
        
        Args:
            hand_index: Index of the hand (0 for first detected hand)
            
        Returns:
            List of (x, y, z) tuples for 21 landmarks, or None if no hand detected
            Landmarks are in pixel coordinates
        """
        if not self.results or not self.results.multi_hand_landmarks:
            return None
            
        if hand_index >= len(self.results.multi_hand_landmarks):
            return None
        
        hand_landmarks = self.results.multi_hand_landmarks[hand_index]
        landmarks = []
        
        for landmark in hand_landmarks.landmark:
            x = int(landmark.x * self.frame_width)
            y = int(landmark.y * self.frame_height)
            z = landmark.z  # Relative depth
            landmarks.append((x, y, z))
        
        return landmarks
    
    def get_normalized_landmarks(self, hand_index: int = 0) -> Optional[List[Tuple[float, float, float]]]:
        """
        Get hand landmark positions in normalized coordinates (0.0-1.0)
        
        Args:
            hand_index: Index of the hand
            
        Returns:
            List of (x, y, z) tuples for 21 landmarks in normalized coordinates
        """
        if not self.results or not self.results.multi_hand_landmarks:
            return None
            
        if hand_index >= len(self.results.multi_hand_landmarks):
            return None
        
        hand_landmarks = self.results.multi_hand_landmarks[hand_index]
        landmarks = [(lm.x, lm.y, lm.z) for lm in hand_landmarks.landmark]
        
        return landmarks
    
    def get_hand_label(self, hand_index: int = 0) -> Optional[str]:
        """
        Get hand label (Left or Right)
        
        Args:
            hand_index: Index of the hand
            
        Returns:
            'Left' or 'Right', or None if no hand detected
        """
        if not self.results or not self.results.multi_handedness:
            return None
            
        if hand_index >= len(self.results.multi_handedness):
            return None
        
        return self.results.multi_handedness[hand_index].classification[0].label
    
    def is_hand_detected(self) -> bool:
        """Check if any hand is currently detected"""
        return self.results is not None and self.results.multi_hand_landmarks is not None
    
    def get_hand_center(self, hand_index: int = 0) -> Optional[Tuple[int, int]]:
        """
        Calculate the center point of the hand (palm)
        
        Args:
            hand_index: Index of the hand
            
        Returns:
            (x, y) coordinates of hand center, or None
        """
        landmarks = self.get_landmarks(hand_index)
        if not landmarks:
            return None
        
        # Use wrist (0), middle finger MCP (9), and pinky MCP (17) to find palm center
        wrist = landmarks[0]
        middle_mcp = landmarks[9]
        pinky_mcp = landmarks[17]
        
        center_x = (wrist[0] + middle_mcp[0] + pinky_mcp[0]) // 3
        center_y = (wrist[1] + middle_mcp[1] + pinky_mcp[1]) // 3
        
        return (center_x, center_y)
    
    def release(self):
        """Release resources"""
        self.hands.close()


# MediaPipe Hand Landmark Indices (for reference)
class HandLandmark:
    """Hand landmark indices for MediaPipe (21 points)"""
    WRIST = 0
    THUMB_CMC = 1
    THUMB_MCP = 2
    THUMB_IP = 3
    THUMB_TIP = 4
    INDEX_MCP = 5
    INDEX_PIP = 6
    INDEX_DIP = 7
    INDEX_TIP = 8
    MIDDLE_MCP = 9
    MIDDLE_PIP = 10
    MIDDLE_DIP = 11
    MIDDLE_TIP = 12
    RING_MCP = 13
    RING_PIP = 14
    RING_DIP = 15
    RING_TIP = 16
    PINKY_MCP = 17
    PINKY_PIP = 18
    PINKY_DIP = 19
    PINKY_TIP = 20

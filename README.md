# Handy: AI-Powered Gesture Control System

Control your computer with simple hand gestures! 🖐️✨

Handy is a Python-based application that uses computer vision (MediaPipe) to track your hand and translate gestures into system actions. It's perfect for controlling media playback, volume, and scrolling without touching your mouse or keyboard.

## 🚀 Key Features

- **Gesture Control**: Scroll webpages, control volume, and media playback with hand signs.
- **AI Assistant**: Built-in AI chat to help you with the app or general queries.
- **Customizable Profiles**: Set different gestures for different applications (Instagram, YouTube, etc.).
- **Visual Feedback**: See your hand skeleton and recognized gestures in real-time.
- **Cursor Mode**: Control your mouse cursor with your finger!

## 📦 Installation

1. **Check Prerequisites**: 
   Ensure you have Python 3.12 and Visual C++ Redistributables installed. See [PREREQUISITES.md](PREREQUISITES.md) for details.

2. **Clone the Repository**:
   ```bash
   git clone https://github.com/chay1504/Handyy.git
   cd Handyy
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## 🎮 Usage

1. **Run the Application**:
   ```bash
   python gesture_control_app/main.py
   ```

2. **Grant Camera Access**: The app needs your webcam to see your gestures.

3. **Start Gesturing**: Position your hand 1-2 feet from the camera in a well-lit area.

## 🖐️ Gesture Guide

### Global Gestures (Work Everywhere)
- **Volume Up**: 🖐️ **Palm Open** (All 5 fingers extended)
- **Volume Down**: 🫰 **Finger Snap** (Thumb touching middle finger) - *Like you're about to snap*

### Instagram Mode
- **Next Reel / Scroll Down**: ☝️ **Index Up**
- **Previous Reel / Scroll Up**: ✌️ **Peace Sign** (Index + Middle ONLY)
- **Like Post**: 👍 **Thumbs Up** (Uses 'L' key shortcut)

### YouTube Mode
- **Play/Pause**: ✌️ **Peace Sign**
- **Fullscreen**: 👍 **Thumbs Up**

### Cursor Mode
- Switch to "Cursor Mode" in the **Settings** tab.
- **Move Cursor**: Point with your Index finger.
- **Left Click**: Pinch Index + Thumb.
- **Right Click**: Extend Index + Pinky.

## ⚙️ Configuration

You can customize gestures and add new app profiles in `gesture_control_app/config/profiles.json`.

## 🐛 Troubleshooting

- **"DLL load failed" error**: Install Visual C++ Redistributables (see [PREREQUISITES.md](PREREQUISITES.md)).
- **Gestures not working**: Ensure good lighting and that your hand is clearly visible.
- **Laggy video**: Close other resource-heavy applications.

## 📝 License

This project is open source. Feel free to contribute!

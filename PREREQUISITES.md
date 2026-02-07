# System Prerequisites

Before running the Handy Gesture Control Project, please ensure you have the following installed:

## 1. Python 3.12 (Exact Version Recommended)

MediaPipe, the core library used for hand tracking, has specific compatibility requirements.

- **Recommended Version**: Python 3.12
- **Download**: [Python 3.12.0 Downloads](https://www.python.org/downloads/release/python-3120/)
- **Installation Note**: Ensure you check **"Add Python to PATH"** during installation.

## 2. Microsoft Visual C++ Redistributables

The MediaPipe library relies on C++ binaries. If you encounter `ImportError: DLL load failed`, you are missing these.

- **Download**: [vc_redist.x64.exe](https://aka.ms/vs/17/release/vc_redist.x64.exe)
- **Installation**:
  1. Download the file.
  2. Run the installer.
  3. **Restart your computer** (Crucial step!).

## 3. Webcam

A functional webcam is required for gesture detection.

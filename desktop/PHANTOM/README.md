# PHANTOM — Build 004

PHANTOM is a local-first desktop visual-effects application. Build 004 focuses on **X-Ray Vision** and **Invisibility**. The separate Skeleton Vision mode has been removed from the interface and source tree.

## What is included

- Monochrome editorial desktop interface.
- Original camera preview.
- X-Ray Vision: person segmentation plus an artistic, landmark-driven skull, rib cage, spine, pelvis and limb-bone overlay.
- Invisibility: sample a cloth colour, capture the empty background, and replace matching pixels.
- Built-in and USB webcam selection through automatic camera-backend selection.
- Save processed still frames and record processed video.
- Local processing; no account, API key, or cloud upload.

**X-Ray is a visual effect, not a medical image or a real view of bones.** The anatomy is estimated from camera landmarks. Tracking quality depends on lighting, pose, clothing, camera angle and how much of the body is visible.

## Platform support

The source is designed for:

- macOS 11 or later, Intel x86_64 and Apple Silicon arm64.
- Windows 10/11, 64-bit x86_64.
- Python 3.10, 3.11 or 3.12 (Python 3.12 recommended).
- A built-in camera or USB webcam supported by the operating system.

The pinned MediaPipe 0.10.14 release provides CPython 3.12 wheels for macOS universal2 and Windows x86-64. Windows ARM64 and very old/unsupported operating systems are not guaranteed by this build.

A single native executable is not shared between macOS and Windows. Build/package each platform on its own operating system.

## Quick setup — macOS

1. Install Python 3.12 from [python.org](https://www.python.org/downloads/).
2. Extract this folder.
3. In Finder, right-click `setup_mac.command` and choose Open (or run it from Terminal).
4. After setup completes, run `run_mac.command`.

Terminal alternative:

```bash
cd /path/to/PHANTOM
chmod +x setup_mac.command run_mac.command
./setup_mac.command
./run_mac.command
```

On first use, allow camera access for Terminal (or the app launching PHANTOM) in **System Settings → Privacy & Security → Camera**.

## Quick setup — Windows

1. Install 64-bit Python 3.12 from [python.org](https://www.python.org/downloads/windows/). During setup, enable the Python Launcher option.
2. Extract this folder.
3. Double-click `setup_windows.bat` and wait for installation to finish.
4. Double-click `run_windows.bat`.

If PowerShell is preferred:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

If script activation is blocked, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that PowerShell window, then activate again. Allow desktop apps to access the camera in **Settings → Privacy & security → Camera**.

## Camera selection

- Connect external USB webcams before launching PHANTOM.
- Use **Scan Cameras** to find available devices.
- Select a camera index from **Input Source**. The operating system assigns camera numbers; Camera 0 is not guaranteed to be the built-in camera.
- Close apps that may be using the camera (FaceTime, Photo Booth, Zoom, Teams, browser tabs), then scan again.

## X-Ray Vision

Select **X-Ray Vision** from Effect Mode. Keep the subject well lit and visible. For best results, position the camera so the upper body and arms are inside the frame. The app uses MediaPipe's person segmentation and pose landmarks to draw an artistic skeleton-like anatomy overlay. It does not detect actual bones.

## Invisibility

This is a colour-key illusion, not true optical invisibility or general AI cloth segmentation.

1. Select **Invisibility**.
2. Hold a distinct, solid-colour cloth in view.
3. Click **I. Sample Cloth**, then click a well-lit patch of cloth in the preview.
4. Move fully out of frame without moving the camera.
5. Click **II. Capture Empty Background**.
6. Return with the cloth in view and adjust colour tolerance.

It works best with a saturated colour that does not appear elsewhere in the scene. Keep camera position, exposure and lighting steady.

## Save and record

- **Save Frame** exports the processed frame as JPEG or PNG.
- **Start Video Recording** records processed output to AVI. Press the same button to stop and finalize.

## Troubleshooting

### Dependency installation fails

- Use 64-bit Python 3.10–3.12; Python 3.12 is recommended.
- Confirm that the correct Python is used inside `.venv`: `python --version`.
- Upgrade pip: `python -m pip install --upgrade pip`.
- The requirements pin MediaPipe 0.10.14 and SentencePiece 0.2.2 to use compatible prebuilt packages on supported targets.
- On macOS, run the `Install Certificates.command` supplied with the python.org installer if Python reports an SSL certificate verification error.

### No camera found

Check OS camera permissions, connect the USB webcam, close other camera applications and press **Scan Cameras**.

### Black preview

Try another camera index and restart PHANTOM after changing camera permissions.

### Slow processing

Close other camera/video applications. X-Ray Vision is more computationally expensive than Original Camera mode. Older laptops may need reduced camera resolution.

## Project structure

```text
PHANTOM/
├── main.py
├── requirements.txt
├── README.md
├── setup_mac.command
├── run_mac.command
├── setup_windows.bat
├── run_windows.bat
├── app/
│   ├── application.py
│   └── camera.py
├── effects/
│   ├── invisibility.py
│   └── xray.py
├── ui/
│   └── preview.py
├── presets/
└── tests/
```

## Privacy

Camera processing runs locally. PHANTOM does not upload camera frames. Obtain consent before recording other people.

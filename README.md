# PHANTOM — Build 004

PHANTOM is a local-first visual-effects project with a native desktop application and a browser companion website.

## Repository layout

- `desktop/PHANTOM/` — Python / PySide6 desktop application (Build 004, multi-colour invisibility update).
- `docs/` — GitHub Pages website and browser-based companion demo.

## Desktop application

The desktop app uses Python, OpenCV, PySide6 and MediaPipe. It includes camera selection, Original Camera mode, X-Ray Vision, multi-colour cloth sampling for Invisibility, empty-background capture, photo saving and processed video recording.

### macOS

1. Install Python 3.12.
2. Open Terminal in `desktop/PHANTOM`.
3. Run:

```bash
chmod +x setup_mac.command run_mac.command
./setup_mac.command
./run_mac.command
```

Allow camera access for Terminal in System Settings → Privacy & Security → Camera.

### Windows

Install 64-bit Python 3.12, then run `setup_windows.bat` followed by `run_windows.bat` in `desktop/PHANTOM`.

## Website / GitHub Pages

The `docs/` folder contains the PHANTOM web companion. It includes camera selection, live colour preview, Original mode, an artistic browser X-Ray treatment, multi-colour HSV sampling, empty-background capture, tolerance control, snapshots and WebM recording.

To publish it:

1. Push this repository to GitHub.
2. Open repository **Settings → Pages**.
3. Choose **Deploy from a branch**.
4. Select branch `main` and folder `/docs`.
5. Save and wait for GitHub Pages to publish.

For local testing, serve `docs/` over localhost:

```bash
cd docs
python3 -m http.server 8000
```

Then open `http://localhost:8000`. Camera access requires localhost or HTTPS and browser permission.

## Important differences and limitations

- The desktop X-Ray effect uses MediaPipe person segmentation and pose landmarks to create an artistic anatomical overlay. It is not actual bone detection or medical imaging.
- The browser companion's X-Ray is a simpler artistic pixel treatment; it does not bundle the desktop MediaPipe pipeline.
- Invisibility is a colour-key illusion. The desktop version and browser companion support sampling multiple cloth colours and replacing them with a captured static background. Similar colours in the scene, lighting changes, camera movement and shadows can cause artifacts. It is not general AI cloth segmentation.
- The website is not a system-wide virtual camera and does not appear as a camera device in Zoom or Meet.
- Processing is local. The website does not upload camera footage to a PHANTOM server.

## Privacy

Camera access is requested by the browser or operating system. PHANTOM does not require an account, paid API, or cloud processing.

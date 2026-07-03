# Virtual Mouse

Control your computer's cursor using only your webcam and hand gestures — no physical mouse, no extra hardware, no paid APIs.

<!-- Drag your demo.gif here after opening this file in GitHub's editor -->
![Demo](<img width="800" height="449" alt="virtualmouse-ezgif com-video-to-gif-converter" src="https://github.com/user-attachments/assets/4adbeb80-4295-4b22-bab4-251dab4ac909" />
demo.gif)

**Move the cursor** by moving your index finger in the air. **Left-click** by pinching your index finger and thumb together.

<!-- Drag your demo.mp4 here for the full video -->

## How It Works

The system is a real-time pipeline of three free, local tools:

1. **OpenCV** captures webcam frames (640×480)
2. **Google MediaPipe** detects the hand and returns 21 tracked landmarks per frame — no custom model training needed
3. **PyAutoGUI** translates finger positions into actual OS-level cursor movement and clicks

The script tracks two specific landmarks: the index fingertip (landmark #8) drives cursor position, and its distance to the thumb tip (landmark #4) triggers clicks.

## The Four Core Components

**1. Mirror fix.** Webcams behave like a mirror-image camera — moving your hand right would move the cursor left. A single horizontal flip (`cv2.flip(frame, 1)`) makes movement feel natural.

**2. Hand landmark tracking.** MediaPipe's pre-trained Hands model does the heavy lifting, returning normalized (x, y) coordinates for every joint of the hand at ~30 fps on CPU alone.

**3. Coordinate mapping.** The camera frame (640×480) and the screen (e.g., 1920×1080) are different coordinate spaces. `np.interp` scales finger position from an inner "control zone" of the camera frame onto the full screen. The control zone uses a 100px margin — without it, you could never reach the screen corners, because your finger would have to leave the camera's field of view.

**4. Smoothing.** Hands shake naturally, and raw mapping produces an unusable, jittery cursor. Each frame, the cursor moves only a fraction of the way toward the target position:

```
current = previous + (target − previous) / SMOOTHING
```

This is a simple exponential smoothing filter — the cursor glides instead of teleporting.

## Design Decisions & Trade-offs

| Decision | Trade-off | Choice made |
|---|---|---|
| Smoothing factor | Responsiveness vs. stability — low values are twitchy, high values feel laggy | `SMOOTHING = 5`, tuned by hand testing |
| Click cooldown | Without it, one pinch fires 10+ clicks across consecutive frames | 0.4s debounce — the same pattern used in UI event handling and API rate limiting |
| Frame margin | Full-frame mapping vs. reachable corners | 100px inner control zone mapped to full screen |
| Pinch threshold | Missed clicks vs. accidental clicks | 35px distance between fingertips |

All four values are constants at the top of the script — tune them for your camera and hand size.

## Debugging Journey: Dependency Version Pinning

The project initially crashed with `AttributeError: module 'mediapipe' has no attribute 'solutions'`. Root cause: newer MediaPipe releases removed the classic `solutions` API in favor of a new Tasks API, and MediaPipe doesn't support Python 3.13+ at all.

Resolution: pin the environment to **Python 3.12** and **mediapipe 0.10.14**, and capture exact versions in `requirements.txt` so the build is reproducible. A one-line version pin turned an unpredictable install into a deterministic one — which is why this repo pins its dependencies.

## Setup

Requires **Python 3.12** (MediaPipe does not support 3.13+).

```powershell
git clone https://github.com/deepthimoulya/gesture-virtual-mouse.git
cd gesture-virtual-mouse
py -3.12 -m venv venv
.\venv\Scripts\Activate
pip install -r requirements.txt
python virtualmouse.py
```

A camera window opens showing a pink rectangle — that's the active control zone. Move your index finger inside it to move the cursor, pinch to click (a green flash confirms it), and press `q` to quit.

## Why This Isn't Deployed to the Cloud

Deliberately. The app requires direct access to a local webcam and OS-level control of the mouse cursor — both are impossible from a cloud server or browser sandbox. A hosted version would require a full architectural redesign (browser-based tracking via MediaPipe JS, no OS cursor control). Recognizing that local-only is the correct architecture for this problem was part of the design.

## Possible Extensions

- Right-click via middle-finger + thumb pinch
- Scroll mode using two raised fingers
- Drag-and-drop by holding a pinch
- Kalman filter for smarter smoothing

## Tech Stack

Python 3.12 · OpenCV · MediaPipe 0.10.14 · PyAutoGUI · NumPy

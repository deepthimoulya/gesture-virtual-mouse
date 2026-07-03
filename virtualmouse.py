"""
Virtual Mouse — control your cursor with hand gestures via webcam.

Move cursor : move your index finger
Left click  : pinch index finger + thumb together
Quit        : press 'q' in the camera window

Stack: OpenCV (camera) + MediaPipe (hand tracking) + PyAutoGUI (cursor control)
Requires Python 3.11 or 3.12 (MediaPipe does not support 3.13+)
"""

import cv2
import mediapipe as mp
import pyautogui
import numpy as np
import time

# ---------------- CONFIG ----------------
CAM_WIDTH, CAM_HEIGHT = 640, 480   # webcam resolution
FRAME_MARGIN = 100                  # dead zone at edges so you can reach screen corners
SMOOTHING = 5                       # higher = smoother but slower cursor (try 4-8)
PINCH_THRESHOLD = 35                # pixel distance between finger tips to count as a click
CLICK_COOLDOWN = 0.4                # seconds between clicks (prevents machine-gun clicking)

pyautogui.FAILSAFE = False          # set True if you want "slam mouse to corner" emergency stop

# ---------------- SETUP ----------------
screen_w, screen_h = pyautogui.size()

cap = cv2.VideoCapture(0)
cap.set(3, CAM_WIDTH)
cap.set(4, CAM_HEIGHT)

mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7,
)
mp_draw = mp.solutions.drawing_utils

# smoothing state
prev_x, prev_y = 0, 0
last_click_time = 0

# ---------------- MAIN LOOP ----------------
while True:
    success, frame = cap.read()
    if not success:
        print("Camera not found. Check webcam permissions.")
        break

    # COMPONENT 1: Mirror fix — flip horizontally so right = right
    frame = cv2.flip(frame, 1)

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(rgb)

    if results.multi_hand_landmarks:
        hand = results.multi_hand_landmarks[0]
        mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)

        # COMPONENT 2: Landmark tracking — index tip (#8) and thumb tip (#4)
        lm = hand.landmark
        index_x = int(lm[8].x * CAM_WIDTH)
        index_y = int(lm[8].y * CAM_HEIGHT)
        thumb_x = int(lm[4].x * CAM_WIDTH)
        thumb_y = int(lm[4].y * CAM_HEIGHT)

        # visual feedback: circle on the index finger
        cv2.circle(frame, (index_x, index_y), 10, (255, 0, 255), cv2.FILLED)

        # COMPONENT 3: Coordinate mapping — camera space -> screen space
        # np.interp maps [margin, cam_width - margin] onto [0, screen_width]
        target_x = np.interp(index_x, (FRAME_MARGIN, CAM_WIDTH - FRAME_MARGIN), (0, screen_w))
        target_y = np.interp(index_y, (FRAME_MARGIN, CAM_HEIGHT - FRAME_MARGIN), (0, screen_h))

        # COMPONENT 4: Smoothing — glide toward target instead of jumping
        curr_x = prev_x + (target_x - prev_x) / SMOOTHING
        curr_y = prev_y + (target_y - prev_y) / SMOOTHING
        pyautogui.moveTo(curr_x, curr_y)
        prev_x, prev_y = curr_x, curr_y

        # CLICK DETECTION: pinch = distance between index tip and thumb tip
        pinch_dist = np.hypot(index_x - thumb_x, index_y - thumb_y)

        if pinch_dist < PINCH_THRESHOLD:
            now = time.time()
            if now - last_click_time > CLICK_COOLDOWN:
                pyautogui.click()
                last_click_time = now
                # flash green circle to confirm the click registered
                cv2.circle(frame, (index_x, index_y), 15, (0, 255, 0), cv2.FILLED)

    # draw the active control zone rectangle
    cv2.rectangle(
        frame,
        (FRAME_MARGIN, FRAME_MARGIN),
        (CAM_WIDTH - FRAME_MARGIN, CAM_HEIGHT - FRAME_MARGIN),
        (255, 0, 255),
        2,
    )

    cv2.imshow("Virtual Mouse  |  press q to quit", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
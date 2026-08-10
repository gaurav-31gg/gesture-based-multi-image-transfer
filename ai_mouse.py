import cv2
import mediapipe as mp
import pyautogui
import numpy as np

# Initialize
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(min_detection_confidence=0.7, min_tracking_confidence=0.7)
mp_drawing = mp.solutions.drawing_utils
cap = cv2.VideoCapture(0)

# Get Screen Size
screen_w, screen_h = pyautogui.size()

while True:
    _, frame = cap.read()
    frame = cv2.flip(frame, 1)
    h, w, _ = frame.shape
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(rgb_frame)

    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            
            # Get Finger Coordinates (Index Tip = 8, Thumb Tip = 4)
            landmarks = hand_landmarks.landmark
            index_x = int(landmarks[8].x * w)
            index_y = int(landmarks[8].y * h)
            
            thumb_x = int(landmarks[4].x * w)
            thumb_y = int(landmarks[4].y * h)

            # 1. MOVE MOUSE (Map Camera coordinates to Screen coordinates)
            # We use a slight margin so you can reach the edges easily
            screen_index_x = np.interp(index_x, (50, w-50), (0, screen_w))
            screen_index_y = np.interp(index_y, (50, h-50), (0, screen_h))
            
            # Smooth movement logic could be added here, but raw is faster
            pyautogui.moveTo(screen_index_x, screen_index_y)

            # 2. CLICK (Calculate distance between Thumb and Index)
            distance = ((index_x - thumb_x)**2 + (index_y - thumb_y)**2)**0.5
            
            # If fingers are close (Pinch), Click!
            if distance < 30: 
                cv2.circle(frame, (index_x, index_y), 15, (0, 255, 0), cv2.FILLED)
                pyautogui.click()
                pyautogui.sleep(0.2) # Prevent double clicking too fast

    cv2.imshow("AI Mouse - Pinch to Click", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
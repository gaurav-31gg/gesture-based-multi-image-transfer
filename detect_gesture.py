import cv2
import mediapipe as mp

# Initialize MediaPipe Hands
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
hands = mp_hands.Hands(min_detection_confidence=0.7, min_tracking_confidence=0.7)

def is_fist(hand_landmarks):
    # We check if fingers are folded.
    # If the tip of the finger is lower (higher y value) than the knuckle, it's folded.

    # Landmark indices: 8=Index Tip, 6=Index PIP (Knuckle)
    # We check Index, Middle, Ring, Pinky
    fingers_folded = 0

    # Check Index Finger
    if hand_landmarks.landmark[8].y > hand_landmarks.landmark[6].y:
        fingers_folded += 1
    # Check Middle Finger
    if hand_landmarks.landmark[12].y > hand_landmarks.landmark[10].y:
        fingers_folded += 1
    # Check Ring Finger
    if hand_landmarks.landmark[16].y > hand_landmarks.landmark[14].y:
        fingers_folded += 1
    # Check Pinky
    if hand_landmarks.landmark[20].y > hand_landmarks.landmark[18].y:
        fingers_folded += 1

    # If 3 or more fingers are folded, we call it a FIST (Squeeze)
    return fingers_folded >= 3

# Open Webcam
cap = cv2.VideoCapture(0)

print("Camera opening... Press 'q' to quit.")

while cap.isOpened():
    success, image = cap.read()
    if not success:
        print("Ignoring empty camera frame.")
        continue

    # Convert the BGR image to RGB
    image = cv2.flip(image, 1) # Mirror effect
    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    # Process the image to find hands
    results = hands.process(image_rgb)

    status_text = "OPEN HAND"
    color = (0, 255, 0) # Green

    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            # Draw the skeleton on the hand
            mp_drawing.draw_landmarks(image, hand_landmarks, mp_hands.HAND_CONNECTIONS)

            # Check for Squeeze
            if is_fist(hand_landmarks):
                status_text = "SQUEEZE DETECTED!"
                color = (0, 0, 255) # Red

    # Draw the status text on the screen
    cv2.putText(image, status_text, (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2, cv2.LINE_AA)

    # Show the window
    cv2.imshow('Gesture Test', image)

    # Press 'q' to exit
    if cv2.waitKey(5) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
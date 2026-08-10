from flask import Flask, render_template, request
from flask_socketio import SocketIO
import cv2
import mediapipe as mp
import base64
import eventlet
import os
import socket
import qrcode
import random
import string
import zipfile
import io
import threading
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes

# --- GUI IMPORTS ---
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk 

# --- CONFIGURATION ---
app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

# --- GLOBALS ---
camera_active = True
selected_files = []
AES_KEY = get_random_bytes(32)
AES_KEY_STR = base64.urlsafe_b64encode(AES_KEY).decode('utf-8')
SECRET_TOKEN = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
system_status = "Status: ACTIVE" # Global text for camera window

# Ensure Download Directory Exists
DOWNLOAD_FOLDER = "Mobile_Downloads"
if not os.path.exists(DOWNLOAD_FOLDER):
    os.makedirs(DOWNLOAD_FOLDER)

# --- ENCRYPTION LOGIC ---
def compress_and_encrypt(file_paths):
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        for file in file_paths:
            if os.path.exists(file):
                zip_file.write(file, os.path.basename(file))
    zip_data = zip_buffer.getvalue()
    cipher = AES.new(AES_KEY, AES.MODE_GCM)
    ciphertext, tag = cipher.encrypt_and_digest(zip_data)
    encrypted_blob = cipher.nonce + tag + ciphertext
    return base64.b64encode(encrypted_blob).decode('utf-8')

# --- SOCKET LISTENERS ---
@socketio.on('mobile_upload')
def handle_mobile_upload(data):
    global system_status
    try:
        filename = data['name']
        file_data = data['data'] # Base64 string
        
        # Remove header if present (e.g., "data:image/jpeg;base64,")
        if "," in file_data:
            file_data = file_data.split(",")[1]
            
        # Decode and Save
        binary_data = base64.b64decode(file_data)
        file_path = os.path.join(DOWNLOAD_FOLDER, filename)
        
        with open(file_path, "wb") as f:
            f.write(binary_data)
            
        print(f">>> RECEIVED FILE: {filename}")
        system_status = f"RECEIVED: {filename}"
        
        # Reset status after 3 seconds
        def reset_status():
            global system_status
            socketio.sleep(3)
            system_status = "Status: ACTIVE"
        socketio.start_background_task(reset_status)
        
        socketio.emit('upload_status', {'msg': 'Success!'})
        
    except Exception as e:
        print(f"Upload Error: {e}")
        socketio.emit('upload_status', {'msg': 'Failed'})

# --- GESTURE LOGIC ---
def detect_gesture_loop():
    global selected_files, system_status
    print("Camera Thread Started...")
    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils
    hands = mp_hands.Hands(min_detection_confidence=0.7, min_tracking_confidence=0.7)
    cap = cv2.VideoCapture(0)

    def is_fist(landmarks):
        fingers_folded = 0
        if landmarks.landmark[8].y > landmarks.landmark[6].y: fingers_folded += 1
        if landmarks.landmark[12].y > landmarks.landmark[10].y: fingers_folded += 1
        if landmarks.landmark[16].y > landmarks.landmark[14].y: fingers_folded += 1
        if landmarks.landmark[20].y > landmarks.landmark[18].y: fingers_folded += 1
        return fingers_folded >= 3

    squeeze_cooldown = 0 

    while camera_active:
        success, image = cap.read()
        if not success:
            socketio.sleep(0.1)
            continue
        image = cv2.flip(image, 1)
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        results = hands.process(image_rgb)
        
        # Use the global status unless we detect a squeeze
        current_text = system_status
        color = (0, 255, 0) # Green
        
        if "RECEIVED" in current_text:
            color = (255, 0, 0) # Blue for receive

        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                mp_drawing.draw_landmarks(image, hand_landmarks, mp_hands.HAND_CONNECTIONS)
                if is_fist(hand_landmarks):
                    current_text = "SQUEEZE! Sending..."
                    color = (0, 0, 255) # Red
                    if squeeze_cooldown == 0:
                        if selected_files:
                            print(">>> Encrypting & Sending...")
                            encrypted_data = compress_and_encrypt(selected_files)
                            socketio.emit('encrypted_transfer', {'data': encrypted_data})
                            squeeze_cooldown = 50 
                else:
                    if squeeze_cooldown > 0: squeeze_cooldown -= 1

        cv2.putText(image, current_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        cv2.imshow("Gesture Cam", image)
        if cv2.waitKey(1) & 0xFF == ord('q'): cv2.destroyAllWindows()
        socketio.sleep(0.01) 
    cap.release()
    cv2.destroyAllWindows()

@app.route('/')
def index():
    if request.args.get('token') != SECRET_TOKEN: return "ACCESS DENIED"
    return render_template('index.html')

# --- GUI LAUNCHER ---
class LauncherGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("GestureLink Pro")
        self.root.geometry("600x700")
        
        self.bg_color = "#1e1e2e"
        self.card_color = "#2b2b40"
        self.accent_color = "#00b4d8"
        self.text_color = "#ffffff"
        self.sub_text = "#a0a0a0"
        
        self.root.configure(bg=self.bg_color)

        tk.Label(root, text="GESTURE LINK", font=("Segoe UI", 24, "bold"), bg=self.bg_color, fg=self.accent_color).pack(pady=(30, 5))
        tk.Label(root, text="Secure 2-Way Transfer System", font=("Segoe UI", 10), bg=self.bg_color, fg=self.sub_text).pack(pady=(0, 20))

        main_frame = tk.Frame(root, bg=self.bg_color)
        main_frame.pack(fill="both", expand=True, padx=40)

        # CARD 1: SELECT FILES
        self.create_card(main_frame, "1. SEND TO MOBILE", self.select_files_ui)

        # QR AREA
        self.qr_frame = tk.Frame(main_frame, bg=self.card_color, relief="flat", padx=20, pady=20)
        self.qr_frame.pack(fill="x", pady=15)
        self.qr_label = tk.Label(self.qr_frame, bg=self.card_color)
        self.qr_label.pack(anchor="center")
        tk.Label(self.qr_frame, text="Scan to Connect", font=("Segoe UI", 9), bg=self.card_color, fg=self.sub_text).pack(pady=5)
        self.generate_qr()

        # LAUNCH BUTTON
        self.btn_start = tk.Button(root, text="ACTIVATE SYSTEM", command=self.start_server, 
                                   bg="#00d26a", fg="white", font=("Segoe UI", 14, "bold"), 
                                   relief="flat", cursor="hand2", pady=10)
        self.btn_start.pack(fill="x", padx=40, pady=30, side="bottom")

    def create_card(self, parent, title, cmd):
        frame = tk.Frame(parent, bg=self.card_color, padx=20, pady=15)
        frame.pack(fill="x", pady=5)
        header = tk.Frame(frame, bg=self.card_color)
        header.pack(fill="x", pady=10)
        tk.Label(header, text=title, font=("Segoe UI", 11, "bold"), bg=self.card_color, fg="white").pack(side="left")
        
        # Center Button
        btn_container = tk.Frame(frame, bg=self.card_color)
        btn_container.pack(fill="x", pady=5)
        self.btn_files = tk.Button(btn_container, text="Select Images", command=cmd, 
                                   bg=self.accent_color, fg="white", font=("Segoe UI", 10, "bold"), 
                                   relief="flat", padx=30, pady=5, cursor="hand2")
        self.btn_files.pack(anchor="center")
        
        self.lbl_files = tk.Label(frame, text="No files selected", font=("Segoe UI", 9), bg=self.card_color, fg=self.sub_text)
        self.lbl_files.pack(anchor="center", pady=(5,0))

    def select_files_ui(self):
        global selected_files
        paths = filedialog.askopenfilenames(title="Select Images", filetypes=[("Image Files", "*.jpg;*.jpeg;*.png")])
        if paths:
            selected_files = list(paths)
            self.lbl_files.config(text=f"✅ Ready: {len(paths)} Images loaded", fg="#00d26a")
            self.btn_files.config(bg="#2b2b40", fg=self.accent_color, text="Change Selection") 
        else:
            self.lbl_files.config(text="No files selected", fg=self.sub_text)

    def generate_qr(self):
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)
        # local_ip = "192.168.1.5" # Uncomment and set if needed
        url = f"http://{local_ip}:5000/?token={SECRET_TOKEN}&key={AES_KEY_STR}"
        print("URL:", url)
        qr = qrcode.make(url)
        qr_img = qr.resize((180, 180)) 
        self.tk_qr = ImageTk.PhotoImage(qr_img)
        self.qr_label.config(image=self.tk_qr)

    def start_server(self):
        # Allow starting even without files if user only wants to UPLOAD from mobile
        self.root.destroy() 
        socketio.start_background_task(detect_gesture_loop)
        socketio.run(app, host='0.0.0.0', port=5000, debug=False)

if __name__ == '__main__':
    root = tk.Tk()
    gui = LauncherGUI(root)
    root.mainloop()
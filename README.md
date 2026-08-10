# Gesture-Based Multi-Image Transfer System

A secure, gesture-controlled multi-image transfer system that enables users to transfer images between a laptop and mobile device using real-time communication, hand gestures, and AES-GCM encryption.

## 🚀 Features

- 📷 Real-time hand gesture detection using MediaPipe and OpenCV
- 🖐️ Gesture-based control for accepting and navigating received images
- 🔐 AES-256-GCM encryption for image data
- 📦 Multiple image compression using ZIP
- ⚡ Real-time communication using Flask-SocketIO
- 📱 Mobile-friendly web interface
- 🔗 QR-code based connection between laptop and mobile device
- 🖱️ AI mouse control using hand gestures
- 💾 Save received images to the mobile device

## 🧠 How It Works

### 1. Connect

The desktop application generates a QR code containing the local connection URL and encryption key.

The user scans the QR code using a mobile device connected to the same network.

### 2. Select Images

The user selects multiple images from the desktop application.

### 3. Compress and Encrypt

The selected images are compressed into a ZIP archive and encrypted using AES-GCM encryption.

### 4. Transfer

The encrypted data is transferred in real time using Flask-SocketIO.

### 5. Gesture-Based Acceptance

The mobile device detects an `Open Palm` gesture using MediaPipe.

The user can use the gesture to accept the incoming transfer and navigate between received images.

## 🛠️ Technologies Used

### Backend

- Python
- Flask
- Flask-SocketIO
- Eventlet

### Computer Vision

- OpenCV
- MediaPipe

### Security

- PyCryptodome
- AES-GCM Encryption

### Frontend

- HTML
- CSS
- JavaScript
- Socket.IO
- MediaPipe Tasks Vision
- JSZip

### Additional Tools

- Tkinter
- QRCode
- PyAutoGUI
- NumPy
- Pillow

## 📂 Project Structure

```text
gesture-based-multi-image-transfer/
│
├── templates/
│   └── index.html
│
├── Mobile_Downloads/
│
├── app.py
├── ai_mouse.py
├── detect_gesture.py
├── connect_me.png
├── img1.jpg
├── img2.jpg
├── img3.jpg
├── test.jpg
├── requirements.txt
├── .gitignore
└── README.md
```

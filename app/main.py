import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

import asyncio
import json
import time
from datetime import datetime
from collections import deque
import numpy as np
import tensorflow as tf
import cv2
import requests
from ultralytics import YOLO
import mediapipe as mp

from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPBearer

from app.database import Base, engine
from app.routes.auth import router as auth_router
from app.routes.camera import router as camera_router
from app.routes.event import router as event_router
from app.routes.setting import router as setting_router
from app.routes.snapshot import router as snapshot_router
from app.routes.user import router as user_router
from app.websocket.socket_manager import manager
from app.database import SessionLocal
from app.models import Event


app = FastAPI()
security = HTTPBearer()

from fastapi import WebSocket, WebSocketDisconnect, Query, status
from jose import jwt
import os


# Pastikan mengambil SECRET_KEY yang SAMA dengan yang dipakai saat login
SECRET_KEY = os.getenv("SECRET_KEY", "safewatch-secret-key") # Ganti default-nya kalau perlu
ALGORITHM = "HS256"

@app.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket, 
    token: str = Query(None)
):
    if not token:
        print("[WS ERROR] Koneksi ditolak: Token tidak ada.")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    try:
        # Bongkar token
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("user_id")
        
        if not user_id:
            print("[WS ERROR] Koneksi ditolak: user_id tidak ditemukan di token.")
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
            
    except Exception as e:
        # JIKA TERJADI ERROR DI SINI, ARTINYA SECRET_KEY BEDA ATAU TOKEN EXPIRED
        print(f"[WS ERROR] Validasi Token Gagal: {e}")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    # Jika lolos, hubungkan client
    await manager.connect(websocket)
    print(f"[WS SUKSES] User {user_id} terhubung ke WebSocket!")
    
    try:
        while True:
            # Tetap mendengarkan agar koneksi tidak putus
            await websocket.receive_text()
            
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print(f"[WS INFO] User {user_id} terputus dari WebSocket.")

# ====================================
# CONFIGURATION & MEMORY BUFFER
# ====================================
FRAME_WIDTH = 640
FRAME_HEIGHT = 480
FALL_THRESHOLD = 0.65      
WARNING_THRESHOLD = 0.45   
ALERT_COOLDOWN = 10  

# Optimasi agar posisi telentang/tiarap di lantai sensitif terdeteksi
HUMAN_CONFIDENCE = 0.40  
FIRE_CONFIDENCE = 0.60   

LANDMARK_PILIHAN = list(range(33))
pred_buffer = deque(maxlen=3)   
fire_buffer = deque(maxlen=8)   

FOOTAGE_DIR = "real_footage"
os.makedirs(FOOTAGE_DIR, exist_ok=True)

# ====================================
# TELEGRAM CONFIG
# ====================================
TELEGRAM_TOKEN = "8812178340:AAGKTk4FdTb9yt1o7rz_DMu_ahoFWAEQQes"
TELEGRAM_CHAT_ID = "6669470894"

# ====================================
# LOAD MODELS
# ====================================
print("[SYSTEM] Memuat arsitektur High-Density Spatial AI ke dalam memori...")
human_model = YOLO("models/yolov8n.pt")
fire_model = YOLO("models/fire_smoke.pt") 
fall_model = tf.keras.models.load_model("models/safewatch_fall_model.keras")

if tf.config.list_physical_devices('GPU'):
    print("[SYSTEM] GPU terdeteksi, mengaktifkan akselerasi CUDA!")
    human_model.to("cuda")
    fire_model.to("cuda")

mp_pose = mp.solutions.pose
pose = mp_pose.Pose(
    static_image_mode=False,
    model_complexity=1,
    smooth_landmarks=True,
    min_detection_confidence=0.6, 
    min_tracking_confidence=0.6  
)
print("[SUKSES] Seluruh otak AI siap beroperasi!")

# ====================================
# CORS MIDDLEWARE
# ====================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(user_router)
app.include_router(camera_router)
app.include_router(event_router)
app.include_router(snapshot_router)
app.include_router(setting_router)
app.include_router(auth_router)

# ====================================
# HELPER FUNCTIONS
# ====================================
def save_snapshot(frame, label):
    filename = os.path.join(FOOTAGE_DIR, f"{label}_{int(time.time())}.jpg")
    cv2.imwrite(filename, frame)
    return filename

def send_telegram_with_photo(photo_path, message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendPhoto"
    try:
        if photo_path and os.path.exists(photo_path):
            with open(photo_path, 'rb') as photo:
                requests.post(url, data={"chat_id": TELEGRAM_CHAT_ID, "caption": message}, files={"photo": photo}, timeout=8)
    except Exception as e:
        print(f"[TELEGRAM ERROR] Gagal kirim: {e}")

def send_event_to_api(payload):
    """Mengirim event ke API backend tanpa mengganggu loop deteksi"""
    try:
        # Ganti port sesuai dengan port FastAPI Anda (misal: 8000)
        requests.post("http://127.0.0.1:8000/events", json=payload, timeout=2)
    except Exception as e:
        print(f"[API ERROR] Gagal mengirim event: {e}")
# ====================================
# CORE AI LIVE STREAM PIPELINE
# ====================================
async def gen_frames(camera_id: int):
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)  
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    
    last_fall_alert = 0
    last_fire_alert = 0
    
    current_fall_state = "NORMAL"  
    current_fire_state = "SAFE"    
    
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
            
        frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))
        current_time = time.time()
        
        # Mencegah tumpang tindih visual antar modul event
        fall_display_frame = frame.copy()
        fire_display_frame = frame.copy()
        
        face_pts = []
        
        # --------------------------------------------------------------------
        # TAHAP 1: YOLO HUMAN DETECTION & SKELETON (ANTI FALSE-POSITIVE DUDUK)
        # --------------------------------------------------------------------
        human_results = human_model.predict(frame, imgsz=416, verbose=False, conf=HUMAN_CONFIDENCE, iou=0.45)
        manusia_boxes = [box for box in human_results[0].boxes if int(box.cls[0]) == 0] if human_results[0].boxes is not None else []
        
        smooth_score = 0.0
        
        if manusia_boxes:
            main_box = max(manusia_boxes, key=lambda b: (b.xyxy[0][2] - b.xyxy[0][0]) * (b.xyxy[0][3] - b.xyxy[0][1]))
            x1, y1, x2, y2 = map(int, main_box.xyxy[0])
            
            box_w = x2 - x1
            box_h = y2 - y1
            rasio_box = box_w / (box_h + 1e-6)
            center_y = (y1 + y2) / 2
            
            if box_w < (0.15 * FRAME_WIDTH) and box_h < (0.15 * FRAME_HEIGHT):
                if len(pred_buffer) > 0: pred_buffer.append(pred_buffer[-1] * 0.5) 
            else:
                pad_x = int(box_w * 0.15)
                pad_y = int(box_h * 0.15)
                
                x_min_crop = max(0, x1 - pad_x)
                y_min_crop = max(0, y1 - pad_y)
                x_max_crop = min(FRAME_WIDTH, x2 + pad_x)
                y_max_crop = min(FRAME_HEIGHT, y2 + pad_y)
                
                crop_img = frame[y_min_crop:y_max_crop, x_min_crop:x_max_crop]
                
                if crop_img.size > 0:
                    rgb_crop = cv2.cvtColor(crop_img, cv2.COLOR_BGR2RGB)
                    pose_result = pose.process(rgb_crop)
                    
                    nn_prediction = 0.0
                    skeleton_success = False
                    angle = 0
                    
                    if pose_result.pose_landmarks:
                        for idx in range(11):
                            lm = pose_result.pose_landmarks.landmark[idx]
                            px = int(lm.x * (x_max_crop - x_min_crop)) + x_min_crop
                            py = int(lm.y * (y_max_crop - y_min_crop)) + y_min_crop
                            face_pts.append((px, py))

                        for lm_connection in mp_pose.POSE_CONNECTIONS:
                            p1 = pose_result.pose_landmarks.landmark[lm_connection[0]]
                            p2 = pose_result.pose_landmarks.landmark[lm_connection[1]]
                            
                            px1 = int(p1.x * (x_max_crop - x_min_crop)) + x_min_crop
                            py1 = int(p1.y * (y_max_crop - y_min_crop)) + y_min_crop
                            px2 = int(p2.x * (x_max_crop - x_min_crop)) + x_min_crop
                            py2 = int(p2.y * (y_max_crop - y_min_crop)) + y_min_crop
                            
                            cv2.line(fall_display_frame, (px1, py1), (px2, py2), (0, 255, 0), 2)
                            cv2.circle(fall_display_frame, (px1, py1), 3, (255, 0, 0), -1)
                        
                        left_shoulder = pose_result.pose_landmarks.landmark[11]
                        right_shoulder = pose_result.pose_landmarks.landmark[12]
                        angle = np.degrees(np.arctan2(right_shoulder.y - left_shoulder.y, right_shoulder.x - left_shoulder.x))
                        
                        keypoints = []
                        for idx in LANDMARK_PILIHAN:
                            lm = pose_result.pose_landmarks.landmark[idx]
                            keypoints.extend([lm.x, lm.y])
                        
                        if len(keypoints) == 66:
                            input_data = np.array(keypoints, dtype=np.float32).reshape(1, -1)
                            nn_prediction = fall_model.predict(input_data, verbose=0)[0][0]
                            skeleton_success = True
                    
                    is_close_up = (y1 < FRAME_HEIGHT * 0.30) and (y2 > FRAME_HEIGHT * 0.75)
                    
                    pinggul_kiri_vis = pose_result.pose_landmarks.landmark[23].visibility if skeleton_success else 0
                    pinggul_kanan_vis = pose_result.pose_landmarks.landmark[24].visibility if skeleton_success else 0
                    is_half_body = (pinggul_kiri_vis < 0.5 and pinggul_kanan_vis < 0.5)

                    is_on_the_real_floor = (center_y > FRAME_HEIGHT * 0.65)
                    is_compressed = (box_h < FRAME_HEIGHT * 0.55)
                    
                    base_score = float(nn_prediction) if skeleton_success else 0.0
                    
                    if is_close_up or is_half_body:
                        final_score = min(base_score, 0.30) 
                    else:
                        final_score = base_score
                        if rasio_box >= 1.25 and is_on_the_real_floor: 
                            final_score = max(final_score, 0.88) 
                        elif is_on_the_real_floor and is_compressed:
                            final_score = max(final_score, 0.82) 
                        elif skeleton_success and abs(angle) > 40 and is_on_the_real_floor:
                            final_score = min(final_score + 0.25, 0.95)
                            
                    pred_buffer.append(final_score)
        else:
            if len(pred_buffer) > 0: pred_buffer.append(pred_buffer[-1] * 0.5)
            
        smooth_score = sum(pred_buffer) / len(pred_buffer) if pred_buffer else 0.0
        
        if smooth_score >= FALL_THRESHOLD:
            detected_fall_status = "FALL"
            label, color = "FALL DETECTED!", (0, 0, 255) 
        elif WARNING_THRESHOLD <= smooth_score < FALL_THRESHOLD:
            detected_fall_status = "WARNING"
            label, color = "WARNING: LOSING BALANCE", (0, 165, 255) 
        else:
            detected_fall_status = "NORMAL"
            label, color = "NORMAL", (0, 255, 0)
            
        if manusia_boxes:
            cv2.rectangle(fall_display_frame, (x1, y1), (x2, y2), color, 2)
            cv2.putText(fall_display_frame, f"{label} ({smooth_score:.2f})", (x1, max(20, y1 - 10)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

       # ALERT MACHINE JATUH
        if detected_fall_status != current_fall_state:
            if detected_fall_status == "FALL":
                img_path = save_snapshot(fall_display_frame, "FALL")
                pesan_tele = f"🚨 DARURAT: Terdeteksi Orang Jatuh! (Confidence: {smooth_score*100:.1f}%)"
                send_telegram_with_photo(img_path, pesan_tele)
                   
                # # --- 1. SIMPAN KE DATABASE SUPABASE DULU ---
                # db = SessionLocal()
                # new_event_id = int(time.time()) # Fallback ID jika tidak auto-increment
                # # GANTI BAGIAN TRY-EXCEPT DB ANDA
                # try:
                #     db = SessionLocal()
                #     new_event = Event(
                #         jenis_event="Jatuh",
                #         deskripsi="Terdeteksi insiden jatuh otomatis",
                #         confidence=float(smooth_score),
                #         id_camera=camera_id,
                #         waktu_event=datetime.now().isoformat(),
                #         status="baru"
                #     )
                #     db.add(new_event)
                #     db.commit()
                #     print(f"[DB SUKSES] Event ID {new_event.id_event} tersimpan!")
                # except Exception as e:
                #     print(f"[DB KRITIS] Error detail: {str(e)}") # INI AKAN MENUNJUKKAN KENAPA GAGAL
                #     db.rollback()
                # finally:
                #     db.close()
                # --- Di dalam bagian DETEKSI JATUH ---
                # --- Di dalam bagian DETEKSI JATUH ---
                # Pastikan kunci objek sesuai dengan yang diolah React
                alert_data_fall = {
                    "id_camera": camera_id,
                    "jenis_event": "Jatuh",
                    "deskripsi": "Terdeteksi insiden jatuh otomatis",
                    "confidence": float(smooth_score)
                }

                # 1. SIMPAN KE SUPABASE (FASTAPI)
                send_event_to_api(alert_data_fall)

                # 2. AMBIL RESPONSE FORMAT UNTUK FRONTEND
                ws_payload = {
                    "id_event": int(time.time()),
                    "id_camera": camera_id,
                    "jenis_event": "Jatuh",
                    "type": "Jatuh",
                    "deskripsi": alert_data_fall["deskripsi"],
                    "confidence": alert_data_fall["confidence"],
                    "waktu_event": datetime.now().isoformat(),
                    "status": "baru"
                }

                # 3. BROADCAST
                await manager.broadcast(ws_payload)

                # --- 2. LALU BROADCAST VIA WEBSOCKET ---
                # Format disamakan persis dengan yang diharapkan formatAlertData() di frontend
                alert_data_fire = {
                    "id_event": int(time.time() + 9), # Gunakan key id_event
                    "jenis_event": "Asap / Api",
                    "deskripsi": "Terdeteksi bahaya kebakaran oleh AI",
                    "confidence": float(avg_fire_conf),
                    "id_camera": camera_id,
                    "waktu_event": datetime.now().isoformat(),
                    "status": "baru"
                }
                await manager.broadcast(alert_data_fire)
                last_fall_alert = current_time
            
            current_fall_state = detected_fall_status

        elif detected_fall_status == "FALL" and (current_time - last_fall_alert > ALERT_COOLDOWN):
            img_path = save_snapshot(fall_display_frame, "FALL_RENEW")
            send_telegram_with_photo(img_path, "🚨 PENGINGAT DARURAT: Korban jatuh belum mendapatkan penanganan!")
            last_fall_alert = current_time

        # --------------------------------------------------------------------
        # TAHAP 2: YOLO FIRE DETECTION (MENGUNCI FALSE ALARM TEMBOK SEBAGAI ASAP)
        # --------------------------------------------------------------------
        valid_fire_this_frame = False
        max_fire_conf_this_frame = 0.0  
        
        fire_results = fire_model.predict(frame, imgsz=416, verbose=False, conf=0.23, iou=0.45)
        
        for result in fire_results:
            if result.boxes is not None:
                for box in result.boxes:
                    cls_id = int(box.cls[0])
                    fconf = float(box.conf[0])
                    fire_label = fire_model.names[cls_id].lower()
                    
                    if fire_label in ['fire', 'smoke']: 
                        fx1, fy1, fx2, fy2 = map(int, box.xyxy[0])
                        area = (fx2 - fx1) * (fy2 - fy1)
                        
                        crop_hazard = frame[fy1:fy2, fx1:fx2]
                        contrast_deviation = 0.0
                        avg_saturation = 0.0
                        max_brightness = 0.0
                        
                        if crop_hazard.size > 0:
                            hsv_crop = cv2.cvtColor(crop_hazard, cv2.COLOR_BGR2HSV)
                            h, s, v = cv2.split(hsv_crop)
                            contrast_deviation = float(np.std(v))
                            avg_saturation = float(np.mean(s))
                            max_brightness = float(np.max(v)) 

                        # PROTEKSI WAJAH DARI FALSE POSITIVE
                        is_on_face = False
                        for (fx, fy) in face_pts:
                            if fx1 <= fx <= fx2 and fy1 <= fy <= fy2:
                                is_on_face = True
                                break
                        
                        if is_on_face and max_brightness < 220:
                            continue

                        # LOGIKA FILTER SELEKTIF
                        if fire_label == 'fire':
                            is_glowing_lighter = (max_brightness > 220 and area > 20)
                            if is_glowing_lighter:
                                if fconf < 0.30: continue 
                            else:
                                if area < 80: continue
                                if avg_saturation < 40.0: continue
                                if fconf < 0.45: continue
                                
                        elif fire_label == 'smoke':
                            screen_ratio = area / (FRAME_WIDTH * FRAME_HEIGHT)
                            if area < 500: continue 
                            if contrast_deviation < 10.0: continue
                            
                            # Filter Tembok: Tembok abu-abu pudar saturasinya sangat rendah (< 12.0)
                            if avg_saturation < 12.0 or avg_saturation > 48.0: 
                                continue 
                            
                            # Jika objek kotak abu-abu luas mendominasi layar (> 40%)
                            if screen_ratio > 0.40:
                                if fconf < 0.65: continue  
                            else:
                                if fconf < 0.55: continue

                        # Konfirmasi objek valid lolos sensor
                        valid_fire_this_frame = True
                        current_conf = fconf if not (fire_label == 'fire' and max_brightness > 220) else max(fconf, 0.65)
                        
                        if current_conf > max_fire_conf_this_frame:
                            max_fire_conf_this_frame = current_conf  
                            
                        cv2.rectangle(fire_display_frame, (fx1, fy1), (fx2, fy2), (0, 69, 255), 2)
                        cv2.putText(fire_display_frame, f"HAZARD: {fire_label.upper()} ({current_conf:.2f})", (fx1, max(20, fy1 - 10)),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 69, 255), 2)
                                    
        if valid_fire_this_frame:
            fire_buffer.append(max_fire_conf_this_frame)
        else:
            fire_buffer.append(0.0)
            
        fire_detections = [conf for conf in fire_buffer if conf > 0]
        fire_confirmed = len(fire_buffer) >= 8 and len(fire_detections) >= 2 
        
        detected_fire_status = "HAZARD" if fire_confirmed else "SAFE"

        # STATE MACHINE ALERTS (KEBAKARAN)
        if detected_fire_status != current_fire_state:
            if detected_fire_status == "HAZARD":
                avg_fire_conf = sum(fire_detections) / len(fire_detections) if fire_detections else FIRE_CONFIDENCE
                img_path = save_snapshot(fire_display_frame, "FIRE")
                
                pesan_tele_fire = f"🔥 KRITIS: Terdeteksi Kebakaran/Asap! (Confidence: {avg_fire_conf*100:.1f}%)"
                send_telegram_with_photo(img_path, pesan_tele_fire)
                
                alert_data_fire = {
                    "id_camera": camera_id,
                    "jenis_event": "Asap / Api",
                    "deskripsi": "Terdeteksi kebakaran atau asap",
                    "confidence": float(avg_fire_conf)
                }

                # SIMPAN KE DATABASE
                send_event_to_api(alert_data_fire)

                # FORMAT FRONTEND
                ws_payload = {
                    "id_event": int(time.time()) + 1,
                    "id_camera": camera_id,
                    "jenis_event": "Asap / Api",
                    "type": "Asap / Api",
                    "deskripsi": alert_data_fire["deskripsi"],
                    "confidence": alert_data_fire["confidence"],
                    "waktu_event": datetime.now().isoformat(),
                    "status": "baru"
                }

                await manager.broadcast(ws_payload)
                last_fire_alert = current_time
                
            current_fire_state = detected_fire_status
            
        elif detected_fire_status == "HAZARD" and (current_time - last_fire_alert > ALERT_COOLDOWN):
            img_path = save_snapshot(fire_display_frame, "FIRE_RENEW")
            send_telegram_with_photo(img_path, "🔥 KRITIS PENGINGAT: Kebakaran/Asap masih berlangsung di lokasi!")
            last_fire_alert = current_time
            
        # Satukan hasil bounding box ke layar utama streaming
        final_stream_frame = frame.copy()
        if manusia_boxes:
            cv2.rectangle(final_stream_frame, (x1, y1), (x2, y2), color, 2)
            cv2.putText(final_stream_frame, f"{label} ({smooth_score:.2f})", (x1, max(20, y1 - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        if valid_fire_this_frame:
            cv2.rectangle(final_stream_frame, (fx1, fy1), (fx2, fy2), (0, 69, 255), 2)
            cv2.putText(final_stream_frame, f"HAZARD: {fire_label.upper()}", (fx1, max(20, fy1 - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 69, 255), 2)

        cv2.putText(final_stream_frame, f"SAFEWATCH LIVE - {datetime.now().strftime('%H:%M:%S')}", (10, FRAME_HEIGHT - 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                    
        ret, buffer = cv2.imencode('.jpg', final_stream_frame)
        if not ret:
            continue
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
               
        await asyncio.sleep(0.03)
        
    cap.release()

# ====================================
# ENDPOINT STREAMING VIDEO & ROOT
# ====================================
@app.get("/api/video_feed")
async def video_feed(camera_id: int):
    return StreamingResponse(gen_frames(camera_id), media_type="multipart/x-mixed-replace; boundary=frame")

Base.metadata.create_all(bind=engine)

@app.get("/")
def root():
    return {"message": "SafeWatch API Running"}


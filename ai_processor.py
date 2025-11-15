# ai_processor.py

import cv2
import requests
import time
import pickle
import numpy as np
from deepface import DeepFace
from scipy.spatial.distance import cosine

# --- CẤU HÌNH ---
BACKEND_API_URL = "http://127.0.0.1:5000/api/recognize" # URL của web server Flask
FACE_DB_PATH = "face_db.pkl" # Đường dẫn tới file database khuôn mặt
# THÀNH DÒNG NÀY:
MODEL_NAME = "Facenet" # ✅ Đảm bảo là dòng này
DETECTOR_BACKEND = "retinaface"
LOG_DEBOUNCE_SECONDS = 5 # Thời gian chờ giữa 2 lần gửi thông tin của cùng 1 người
DETECTION_CONFIDENCE_THRESHOLD = 0.95 # Ngưỡng tin cậy khi phát hiện khuôn mặt
RECOGNITION_THRESHOLD = 0.50 # Ngưỡng để xác định là cùng một người (giá trị cosine distance)

# --- BIẾN TOÀN CỤC ---
# Dùng để lưu thời điểm cuối cùng gửi thông tin của mỗi sinh viên
last_logged_time = {}

# --- NẠP DATABASE KHUÔN MẶT TỪ FILE .PKL ---
try:
    with open(FACE_DB_PATH, "rb") as f:
        face_db = pickle.load(f)
    print(f"[INFO] Đã nạp thành công database khuôn mặt với {len(face_db)} học sinh từ '{FACE_DB_PATH}'.")
except FileNotFoundError:
    print(f"[LỖI] Không tìm thấy file `{FACE_DB_PATH}`. Vui lòng chạy file `build_face_db.py` trước.")
    exit()
except Exception as e:
    print(f"[LỖI] Không thể đọc file database: {e}")
    exit()

# --- KHỞI ĐỘNG CAMERA ---
cap = cv2.VideoCapture(0) # 0 là camera mặc định, có thể thay bằng 1, 2...
if not cap.isOpened():
    print("[LỖI] Không thể mở camera.")
    exit()

# Thiết lập kích thước khung hình (tùy chọn)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

print(f"[INFO] AI Processor đã khởi động. Đang gửi dữ liệu tới: {BACKEND_API_URL}")
print("[INFO] Nhấn 'q' trong cửa sổ camera để thoát.")

# --- HÀM HỖ TRỢ NHẬN DIỆN ---
def recognize_from_db(face_embedding):
    """
    So sánh embedding của khuôn mặt vừa nhận diện với toàn bộ database.
    Sử dụng khoảng cách Cosine để tìm người khớp nhất.
    """
    best_match_student = "Unknown"
    min_distance = float('inf')

    # Lặp qua từng người trong database
    for student_code, embeddings_list in face_db.items():
        # Lặp qua các ảnh tham chiếu của người đó
        for ref_embedding in embeddings_list:
            distance = cosine(face_embedding, ref_embedding)
            if distance < min_distance:
                min_distance = distance
                best_match_student = student_code

    # Nếu khoảng cách nhỏ hơn ngưỡng, chấp nhận kết quả
    if min_distance <= RECOGNITION_THRESHOLD:
        # Độ tin cậy có thể được tính ngược lại từ khoảng cách
        confidence = 1 - (min_distance / RECOGNITION_THRESHOLD)
        return best_match_student, confidence
    else:
        # Nếu không có ai đủ gần, trả về "Unknown"
        return "Unknown", 0.0

# --- VÒNG LẶP XỬ LÝ CHÍNH (PHIÊN BẢN DEBUG) ---
# --- VÒNG LẶP XỬ LÝ CHÍNH (PHIÊN BẢN DEBUG NÂNG CAO) ---
while True:
    ret, frame = cap.read()
    if not ret:
        print("[LỖI] Không đọc được frame từ camera. Kết thúc.")
        break

    try:
        embedding_objs = DeepFace.represent(
            img_path=frame,
            model_name=MODEL_NAME,
            detector_backend=DETECTOR_BACKEND,
            enforce_detection=False,
            align=True
        )

        if not embedding_objs:
            # Dòng này giúp bạn biết khi nào không có khuôn mặt nào được phát hiện
            # print("-> Không tìm thấy khuôn mặt.") # Có thể bỏ comment nếu muốn xem
            pass
        else:
            # Lặp qua từng khuôn mặt phát hiện được
            for i, emb_obj in enumerate(embedding_objs):
                confidence = emb_obj['face_confidence']
                
                # Bỏ qua nếu độ tin cậy phát hiện thấp
                if confidence < DETECTION_CONFIDENCE_THRESHOLD:
                    continue

                facial_area = emb_obj['facial_area']
                x, y, w, h = facial_area['x'], facial_area['y'], facial_area['w'], facial_area['h']
                face_embedding = emb_obj["embedding"]
                
                # ===== DÒNG DEBUG QUAN TRỌNG NHẤT =====
                student_code, recognition_confidence = recognize_from_db(face_embedding)
                print(f"--> Khuôn mặt #{i+1}: Kết quả nhận diện = '{student_code}' (Confidence: {recognition_confidence:.2f})")
                
                # 3. Vẽ lên màn hình và gửi dữ liệu nếu nhận diện thành công
                if student_code != "Unknown":
                    print(f"    ✅ NHẬN DIỆN THÀNH CÔNG! Chuẩn bị gửi dữ liệu cho '{student_code}'...")
                    label = f"{student_code} ({recognition_confidence:.2f})"
                    cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                    cv2.putText(frame, label, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

                    # 4. Logic gửi dữ liệu lên server (với debounce)
                    current_time = time.time()
                    if (student_code not in last_logged_time or \
                        current_time - last_logged_time.get(student_code, 0) > LOG_DEBOUNCE_SECONDS):
                        
                        print(f"    [LOG] Ghi nhận {student_code} với confidence {recognition_confidence:.2f}...")
                        try:
                            response = requests.post(BACKEND_API_URL, json={
                                "student_code": student_code,
                                "confidence": recognition_confidence
                            }, timeout=3)

                            if response.status_code == 200:
                                print(f"    [SUCCESS] Đã gửi thông tin của {student_code} thành công.")
                                last_logged_time[student_code] = current_time
                            else:
                                print(f"    [BACKEND ERROR] Server phản hồi lỗi: {response.status_code} - {response.text}")

                        except requests.exceptions.RequestException as e:
                            print(f"    [CONNECTION ERROR] Không thể kết nối tới backend: {e}")
                else:
                    # Vẽ hộp màu đỏ cho người lạ
                    cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 0, 255), 2)
                    cv2.putText(frame, "Unknown", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

    except Exception as e:
        print(f"[RUNTIME ERROR] Đã xảy ra lỗi trong vòng lặp xử lý: {e}")
        pass

    cv2.imshow("AI Processor - Nhan q de thoat", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# --- DỌN DẸP KHI THOÁT ---
print("[INFO] Đóng camera và thoát chương trình.")
cap.release()
cv2.destroyAllWindows()
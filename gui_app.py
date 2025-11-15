import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import cv2
import time
import os
from deepface import DeepFace
from utils.data_logger import DataLogger

# --- PHẦN KHỞI TẠO (Lấy từ code cũ) ---
log_dir = "logs"
if not os.path.exists(log_dir):
    os.makedirs(log_dir)
app_logger = DataLogger(os.path.join(log_dir, "speaking_log.json"))

student_names_map = {
    "001_NhuQuynh": "Nguyễn Thị Như Quỳnh",
    "002_ThaoNguyen": "Trần Thị Thảo Nguyên",
    "003_KimOanh": "Phạm Thị Kim Oanh",
    "004_ChauAnh": "Nguyễn Thị Châu Anh"
}

last_logged_time = {}
LOG_DEBOUNCE_SECONDS = 5

cap = cv2.VideoCapture(0)

# --- CẤU TRÚC GUI ---
root = tk.Tk()
root.title("Dashboard Theo Dõi Phát Biểu - PBL4")
root.geometry("1280x800")

# Tạo một Frame chính
main_frame = ttk.Frame(root, padding="10")
main_frame.pack(fill=tk.BOTH, expand=True)

# Tạo một nhãn (Label) để hiển thị video
video_label = ttk.Label(main_frame)
video_label.pack(side=tk.LEFT, padx=10, pady=10) # Đặt video bên trái

# --- HÀM CẬP NHẬT FRAME ---
def update_frame():
    # Đọc một frame từ camera
    ok, frame = cap.read()
    if not ok:
        root.after(10, update_frame) # Thử lại sau 10ms nếu không đọc được
        return

    # --- LOGIC NHẬN DIỆN KHUÔN MẶT (Lấy từ code cũ) ---
    # Bạn có thể tạm thời comment phần này để test giao diện cho nhanh
    try:
        dfs = DeepFace.find(
            img_path=frame,
            db_path="data/faces",
            model_name='Facenet512',
            detector_backend='opencv',
            enforce_detection=False,
            silent=True
        )
        if dfs and not dfs[0].empty:
            for index, row in dfs[0].iterrows():
                identity_path = row['identity']
                student_id = os.path.basename(os.path.dirname(identity_path))
                student_name = student_names_map.get(student_id, student_id)
                x, y, w, h = row['source_x'], row['source_y'], row['source_w'], row['source_h']
                
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.putText(frame, student_name, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

                # Logic ghi log... (giữ nguyên)
                current_time = time.time()
                if (student_id not in last_logged_time or
                        current_time - last_logged_time[student_id] > LOG_DEBOUNCE_SECONDS):
                    app_logger.log_event(student_id, student_name, "speak")
                    last_logged_time[student_id] = current_time
                    print(f"LOGGED: {student_name}")
    except Exception as e:
        pass
    
    # --- CHUYỂN ĐỔI HÌNH ẢNH ĐỂ HIỂN THỊ TRÊN TKINTER ---
    # OpenCV dùng BGR, Pillow/Tkinter dùng RGB
    cv2image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    img = Image.fromarray(cv2image)
    imgtk = ImageTk.PhotoImage(image=img)
    
    # Cập nhật hình ảnh trên Label
    video_label.imgtk = imgtk
    video_label.configure(image=imgtk)
    
    # Lên lịch để hàm này được gọi lại sau 15ms
    video_label.after(15, update_frame)

# --- BẮT ĐẦU ỨNG DỤNG ---
update_frame() # Gọi hàm update lần đầu tiên
root.mainloop()

# Giải phóng camera khi đóng cửa sổ
print("Releasing camera...")
cap.release()
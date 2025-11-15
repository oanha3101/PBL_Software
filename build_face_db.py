import os
import pickle
from deepface import DeepFace

# --- CẤU HÌNH ---
DATASET_PATH = "datasets/faces"
OUTPUT_FILE = "face_db.pkl"
# ✅ HÃY CHẮC CHẮN DÒNG NÀY GIỐNG HỆT TRONG ai_processor.py
# THÀNH DÒNG NÀY:
MODEL_NAME = "Facenet" # ✅ Đảm bảo là dòng này
# --- BẮT ĐẦU XỬ LÝ ---
face_db = {}

print("[INFO] Bắt đầu trích xuất đặc trưng khuôn mặt từ dataset...")

# Lặp qua từng thư mục con (mỗi thư mục là một học sinh)
for student_dir in os.listdir(DATASET_PATH):
    student_path = os.path.join(DATASET_PATH, student_dir)
    
    if not os.path.isdir(student_path):
        continue
    
    print(f"--> Đang xử lý học sinh: {student_dir}")
    
    embeddings = []
    # Lặp qua từng ảnh trong thư mục của học sinh
    for img_name in os.listdir(student_path):
        img_path = os.path.join(student_path, img_name)
        try:
            # Dùng DeepFace.represent để lấy vector đặc trưng (embedding)
            embedding_objs = DeepFace.represent(
                img_path=img_path, 
                model_name=MODEL_NAME, 
                enforce_detection=True # Bắt buộc phải tìm thấy mặt trong ảnh
            )
            # Lấy embedding từ kết quả trả về
            embeddings.append(embedding_objs[0]["embedding"])
        except Exception as e:
            print(f"    [LỖI] Không thể xử lý ảnh {img_name}: {e}")
            continue
    
    if embeddings:
        face_db[student_dir] = embeddings
        print(f"    [OK] Đã trích xuất {len(embeddings)} ảnh cho {student_dir}.")

# Lưu dictionary chứa tất cả embedding vào file .pkl
with open(OUTPUT_FILE, "wb") as f:
    pickle.dump(face_db, f)

print(f"\n[DONE] Đã tạo thành công file `{OUTPUT_FILE}` với {len(face_db)} học sinh.")
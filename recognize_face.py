# recognize_face.py
import pickle
import numpy as np
from deepface import DeepFace
from scipy.spatial.distance import cosine

# --- Load database đã train từ dự án cũ ---
with open("face_db.pkl", "rb") as f:
    face_db = pickle.load(f)

MODEL_NAME = "Facenet512"
THRESHOLD = 0.50   # ngưỡng nhận diện

def recognize_face(face_crop):
    """
    Nhận diện khuôn mặt từ face_db.pkl bằng cosine similarity.
    """
    try:
        rep = DeepFace.represent(
            img_path=face_crop,
            model_name=MODEL_NAME,
            enforce_detection=False
        )

        embedding = rep[0]["embedding"]
        best_student = "Unknown"
        min_dist = 999

        for student_code, embeddings_list in face_db.items():
            for saved_emb in embeddings_list:
                dist = cosine(embedding, saved_emb)
                if dist < min_dist:
                    min_dist = dist
                    best_student = student_code

        if min_dist <= THRESHOLD:
            confidence = 1 - (min_dist / THRESHOLD)
            return best_student, confidence

        return "Unknown", 0.0

    except:
        return "Unknown", 0.0

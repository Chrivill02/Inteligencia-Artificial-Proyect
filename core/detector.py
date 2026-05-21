import cv2
import numpy as np
import os
import urllib.request
import mediapipe as mp
# Usamos el API moderno de Tareas de MediaPipe
from mediapipe.tasks.python import vision
from mediapipe.tasks.python import BaseOptions

from utils.geometry import calculate_ear, calculate_mar, get_head_tilt

class FatigueDetector:
    # URL del modelo oficial de Face Landmarker
    MODEL_URL = "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"
    MODEL_PATH = os.path.join("assets", "models", "face_landmarker.task")

    # Índices consistentes con la malla de 468 puntos
    LEFT_EYE_IDX = [33, 160, 158, 133, 153, 144]
    RIGHT_EYE_IDX = [362, 385, 387, 263, 373, 380]
    MOUTH_IDX = [78, 81, 13, 311, 308, 402, 14, 178]

    def __init__(self):
        self._ensure_model_exists()
        
        # Configuración del Face Landmarker API con las rutas de importación verificadas
        base_options = BaseOptions(model_asset_path=self.MODEL_PATH)
        options = vision.FaceLandmarkerOptions(
            base_options=base_options,
            output_face_blendshapes=True,
            output_facial_transformation_matrixes=True,
            running_mode=vision.RunningMode.VIDEO, 
            num_faces=1,
            min_face_detection_confidence=0.5,
            min_face_presence_confidence=0.5,
            min_tracking_confidence=0.5
        )
        self.landmarker = vision.FaceLandmarker.create_from_options(options)
        self.timestamp = 0

    def _ensure_model_exists(self):
        """Descarga el modelo si no existe localmente."""
        os.makedirs(os.path.dirname(self.MODEL_PATH), exist_ok=True)
        if not os.path.exists(self.MODEL_PATH):
            print(f"Descargando modelo de MediaPipe en {self.MODEL_PATH}...")
            urllib.request.urlretrieve(self.MODEL_URL, self.MODEL_PATH)
            print("Descarga finalizada.")

    def process_frame(self, frame):
        h, w, _ = frame.shape
        # Convertir frame de OpenCV (BGR) a imagen de MediaPipe (RGB)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        # mp.Image es el acceso directo verificado en MediaPipe 0.10.35+
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        
        # Incrementar timestamp para el modo VIDEO (en milisegundos)
        self.timestamp += 33 
        
        results = self.landmarker.detect_for_video(mp_image, self.timestamp)
        
        metrics = {
            "face_detected": False,
            "ear": 0.0,
            "mar": 0.0,
            "roll": 0.0,
            "pitch": 0.0,
            "landmarks": None,
            "blink_score": 0.0,
            "squint_score": 0.0
        }

        if results.face_landmarks:
            metrics["face_detected"] = True
            face_lms = results.face_landmarks[0]
            metrics["landmarks"] = face_lms
            
            # Extraer coordenadas normalizadas a píxeles
            coords = np.array([(lm.x * w, lm.y * h) for lm in face_lms])
            
            # Calcular métricas faciales
            ear_left = calculate_ear(coords[self.LEFT_EYE_IDX])
            ear_right = calculate_ear(coords[self.RIGHT_EYE_IDX])
            metrics["ear"] = (ear_left + ear_right) / 2.0
            metrics["mar"] = calculate_mar(coords[self.MOUTH_IDX])
            
            roll, pitch = get_head_tilt(coords)
            metrics["roll"] = roll
            metrics["pitch"] = pitch

            # Extraer blendshapes si están disponibles
            if results.face_blendshapes:
                blendshapes = results.face_blendshapes[0]
                scores = {bs.category_name: bs.score for bs in blendshapes}
                
                metrics["blink_score"] = (scores.get("eyeBlinkLeft", 0) + scores.get("eyeBlinkRight", 0)) / 2.0
                metrics["squint_score"] = (scores.get("eyeSquintLeft", 0) + scores.get("eyeSquintRight", 0)) / 2.0
                
                # Nuevas métricas de tensión facial
                brow_down = (scores.get("browDownLeft", 0) + scores.get("browDownRight", 0)) / 2.0
                cheek_raiser = (scores.get("cheekRaiserLeft", 0) + scores.get("cheekRaiserRight", 0)) / 2.0
                metrics["tension_score"] = (brow_down + cheek_raiser) / 2.0
            
        return metrics

    def draw_annotations(self, frame, metrics):
        """Dibuja los puntos clave de interés (ojos y boca)."""
        if not metrics["face_detected"]:
            return frame

        h, w, _ = frame.shape
        # Dibujar puntos de los ojos
        for idx in self.LEFT_EYE_IDX + self.RIGHT_EYE_IDX:
            lm = metrics["landmarks"][idx]
            cv2.circle(frame, (int(lm.x * w), int(lm.y * h)), 1, (0, 255, 0), -1)
            
        # Dibujar puntos de la boca
        for idx in self.MOUTH_IDX:
            lm = metrics["landmarks"][idx]
            cv2.circle(frame, (int(lm.x * w), int(lm.y * h)), 1, (255, 255, 0), -1)
            
        return frame

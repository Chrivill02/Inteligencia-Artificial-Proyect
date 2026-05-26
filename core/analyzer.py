import time
import joblib
import os
import numpy as np
from utils.alerts import AlertManager

class FatigueAnalyzer:
    # --- CONFIGURACIÓN DE SENSIBILIDAD ---
    # Cuántos frames SEGUIDOS de fatiga necesita la IA para empezar a sumar puntos
    # Esto evita que un parpadeo o un gesto rápido dispare la alerta.
    CONFIDENCE_THRESHOLD_FRAMES = 5 
    
    # Cuánto sube el nivel (ahora mucho más lento)
    FATIGUE_INCREMENT = 0.25   
    
    # Cuánto baja el nivel (más rápido para recuperarse pronto)
    FATIGUE_DECAY_RATE = 0.35  
    
    def __init__(self):
        self.alert_manager = AlertManager()
        self.status = "NORMAL"
        self.fatigue_score = 0.0
        self.yawn_count = 0 
        self.microsleep_count = 0
        self.blink_count = 0
        self.attention_level = 100
        
        # Contador para el suavizado temporal
        self.fatigue_consecutive_frames = 0
        
        # Cargar modelo de IA
        self.model_path = os.path.join("assets", "models", "fatigue_model.pkl")
        if os.path.exists(self.model_path):
            self.model = joblib.load(self.model_path)
        else:
            self.model = None
            print("CRITICAL WARNING: No se encontró el modelo fatigue_model.pkl.")

    def update(self, metrics):
        if not metrics["face_detected"]:
            self.status = "AUSENCIA DE ROSTRO"
            self.fatigue_score = min(100.0, self.fatigue_score + 0.05)
            return

        is_tired_by_ai = False

        if self.model:
            # 1. PREDICCIÓN
            features = np.array([[
                metrics["ear"], 
                metrics["mar"], 
                metrics["roll"], 
                metrics["pitch"]
            ]])
            
            prediction = self.model.predict(features)[0]
            
            # 2. FILTRO TEMPORAL (Suavizado)
            if prediction == 1:
                self.fatigue_consecutive_frames += 1
            else:
                self.fatigue_consecutive_frames = 0

            # Solo sumamos fatiga si la IA detecta fatiga por varios frames seguidos
            if self.fatigue_consecutive_frames >= self.CONFIDENCE_THRESHOLD_FRAMES:
                is_tired_by_ai = True
                self.fatigue_score = min(100.0, self.fatigue_score + self.FATIGUE_INCREMENT)
        
        # 3. LÓGICA DE RECUPERACIÓN
        if not is_tired_by_ai:
            self.fatigue_score = max(0.0, self.fatigue_score - self.FATIGUE_DECAY_RATE)

        # 4. DETERMINAR ESTADO Y ALARMA
        if self.fatigue_score >= 100:
            self.status = "!!! PELIGRO: DETENGA EL VEHÍCULO !!!"
            self.alert_manager.play_alarm()
        elif self.fatigue_score > 75:
            self.status = "SOMNOLIENTO"
            if self.fatigue_score < 95: self.alert_manager.stop_alarm()
        elif self.fatigue_score > 35:
            self.status = "CANSADO"
            self.alert_manager.stop_alarm()
        else:
            self.status = "NORMAL"
            self.alert_manager.stop_alarm()

        self.attention_level = max(0, 100 - int(self.fatigue_score))

    def get_stats(self):
        return {
            "status": self.status,
            "fatigue_score": int(self.fatigue_score),
            "yawn_count": self.yawn_count,
            "microsleep_count": self.microsleep_count,
            "blink_count": self.blink_count,
            "attention_level": int(self.attention_level)
        }

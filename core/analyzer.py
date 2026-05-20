import time
from utils.alerts import AlertManager

class FatigueAnalyzer:
    # Umbrales configurables
    EAR_THRESHOLD = 0.21    
    MAR_THRESHOLD = 0.50    
    PITCH_THRESHOLD = 1.35  
    ROLL_THRESHOLD = 20     
    
    # Tiempos y Tasas
    CLOSE_EYES_TIME = 1.2   
    FATIGUE_DECAY_RATE = 0.05  # Cuánto baja el nivel por cada frame "normal"
    
    # Incrementos por evento (ajustados para ser más lentos)
    YAWN_PENALTY = 5.0         # Un bostezo sube un 5%
    MICROSLEEP_PENALTY = 0.5   # Por cada frame de ojo cerrado
    TILT_PENALTY = 0.2         # Por cada frame de inclinación
    
    def __init__(self):
        self.alert_manager = AlertManager()
        self.status = "NORMAL"
        self.fatigue_score = 0.0
        self.yawn_count = 0
        self.microsleep_count = 0
        self.attention_level = 100
        
        self.eye_closed_start_time = None
        self.is_yawning = False
        self.last_update_time = time.time()

    def update(self, metrics):
        current_time = time.time()
        # No detectamos nada si no hay rostro
        if not metrics["face_detected"]:
            self.status = "AUSENCIA DE ROSTRO"
            self.fatigue_score = min(100.0, self.fatigue_score + 0.1)
            return

        is_tired_now = False

        # 1. Analizar Ojos (Microsueños)
        if metrics["ear"] < self.EAR_THRESHOLD:
            if self.eye_closed_start_time is None:
                self.eye_closed_start_time = current_time
            else:
                elapsed = current_time - self.eye_closed_start_time
                if elapsed > self.CLOSE_EYES_TIME:
                    is_tired_now = True
                    self.fatigue_score = min(100.0, self.fatigue_score + self.MICROSLEEP_PENALTY)
                    if elapsed > self.CLOSE_EYES_TIME + 0.1 and elapsed < self.CLOSE_EYES_TIME + 0.2:
                        self.microsleep_count += 1
        else:
            self.eye_closed_start_time = None

        # 2. Analizar Boca (Bostezos)
        if metrics["mar"] > self.MAR_THRESHOLD:
            if not self.is_yawning:
                self.yawn_count += 1
                self.is_yawning = True
                self.fatigue_score = min(100.0, self.fatigue_score + self.YAWN_PENALTY)
                is_tired_now = True
        else:
            self.is_yawning = False

        # 3. Analizar Inclinación de Cabeza
        if abs(metrics["roll"]) > self.ROLL_THRESHOLD or metrics["pitch"] > self.PITCH_THRESHOLD:
            self.fatigue_score = min(100.0, self.fatigue_score + self.TILT_PENALTY)
            is_tired_now = True

        # 4. Lógica de RECUPERACIÓN (Si todo está normal, el nivel baja)
        if not is_tired_now:
            self.fatigue_score = max(0.0, self.fatigue_score - self.FATIGUE_DECAY_RATE)

        # 5. DETERMINAR ESTADO Y ALARMA
        if self.fatigue_score >= 100:
            self.status = "!!! PELIGRO: DETENGA EL VEHÍCULO !!!"
            self.alert_manager.play_alarm()
        elif self.fatigue_score > 70:
            self.status = "SOMNOLIENTO"
            # Detener alarma si baja de 100 pero sigue alto (opcional, podrías dejarla hasta que sea < 70)
            if self.fatigue_score < 95: self.alert_manager.stop_alarm()
        elif self.fatigue_score > 40:
            self.status = "CANSADO"
            self.alert_manager.stop_alarm()
        else:
            self.status = "NORMAL"
            self.alert_manager.stop_alarm()

        # Actualizar nivel de atención
        self.attention_level = max(0, 100 - int(self.fatigue_score))

    def get_stats(self):
        return {
            "status": self.status,
            "fatigue_score": int(self.fatigue_score),
            "yawn_count": self.yawn_count,
            "microsleep_count": self.microsleep_count,
            "attention_level": int(self.attention_level)
        }

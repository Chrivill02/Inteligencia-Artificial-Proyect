import time
from utils.alerts import AlertManager

class FatigueAnalyzer:
    # Umbrales configurables
    EAR_THRESHOLD = 0.21    
    MAR_THRESHOLD = 0.50    
    PITCH_THRESHOLD = 1.35  
    ROLL_THRESHOLD = 20     

    # Umbrales para blendshapes (MediaPipe)
    SQUINT_SCORE_THRESHOLD = 0.40
    BLINK_SCORE_THRESHOLD = 0.55
    
    # Tiempos y Tasas
    CLOSE_EYES_TIME = 1.2   
    FATIGUE_DECAY_RATE = 0.05  # Cuánto baja el nivel por cada frame "normal"
    
    # Incrementos por evento
    YAWN_PENALTY = 15.0        
    MICROSLEEP_PENALTY = 3.0   
    TILT_PENALTY = 1.0         
    SQUINT_PENALTY = 0.5       # Penalización leve por entrecerrar (por frame)
    
    def __init__(self):
        self.alert_manager = AlertManager()
        self.status = "NORMAL"
        self.fatigue_score = 0.0
        self.yawn_count = 0
        self.microsleep_count = 0
        self.blink_count = 0
        self.attention_level = 100
        
        self.eye_closed_start_time = None
        self.is_yawning = False
        self.is_blink_active = False
        self.last_blink_time = 0
        self.is_currently_squinting = False
        self.last_update_time = time.time()

    def update(self, metrics):
        current_time = time.time()
        # No detectamos nada si no hay rostro
        if not metrics["face_detected"]:
            self.status = "AUSENCIA DE ROSTRO"
            self.fatigue_score = min(100.0, self.fatigue_score + 0.1)
            return

        is_tired_now = False

        # 1. Analizar Ojos (Pestañeo y Cierre)
        # Usamos blink_score para detectar parpadeos momentáneos
        is_blinking_now = metrics["blink_score"] > self.BLINK_SCORE_THRESHOLD
        
        if is_blinking_now:
            if self.eye_closed_start_time is None:
                self.eye_closed_start_time = current_time
            
            elapsed = current_time - self.eye_closed_start_time
            
            # Si el ojo está cerrado por más de lo normal para un parpadeo, es un microsueño
            if elapsed > self.CLOSE_EYES_TIME:
                is_tired_now = True
                self.fatigue_score = min(100.0, self.fatigue_score + self.MICROSLEEP_PENALTY)
                if elapsed > self.CLOSE_EYES_TIME + 0.1 and elapsed < self.CLOSE_EYES_TIME + 0.2:
                    self.microsleep_count += 1
            
            # Marcar que el parpadeo está en curso para detectar el "final" del parpadeo
            self.is_blink_active = True
        else:
            # Si antes estaba parpadeando y ahora no, contamos un parpadeo exitoso
            if self.is_blink_active:
                # Si duró menos que un microsueño, es un parpadeo normal
                if self.eye_closed_start_time and (current_time - self.eye_closed_start_time < 0.5):
                    self.blink_count += 1
                    self.last_blink_time = current_time
                self.is_blink_active = False
            
            self.eye_closed_start_time = None

        # 2. Analizar Entrecerrado (Squinting)
        # Lógica del usuario: si entrecerrando -> hay parpadeos. Si cerrados -> no los hay.
        self.is_currently_squinting = metrics["squint_score"] > self.SQUINT_SCORE_THRESHOLD
        
        if self.is_currently_squinting and not is_blinking_now:
            # Si está entrecerrando pero ha parpadeado recientemente, es señal de cansancio pero activo
            # Si NO ha parpadeado nada recientemente (ej. 5s), tal vez está cerrando los ojos lentamente
            if current_time - self.last_blink_time < 5.0:
                self.fatigue_score = min(100.0, self.fatigue_score + self.SQUINT_PENALTY)
                is_tired_now = True

        # 3. Analizar Boca (Bostezos)
        if metrics["mar"] > self.MAR_THRESHOLD:
            if not self.is_yawning:
                self.yawn_count += 1
                self.is_yawning = True
                self.fatigue_score = min(100.0, self.fatigue_score + self.YAWN_PENALTY)
                is_tired_now = True
        else:
            self.is_yawning = False

        # 4. Analizar Inclinación de Cabeza
        if abs(metrics["roll"]) > self.ROLL_THRESHOLD or metrics["pitch"] > self.PITCH_THRESHOLD:
            self.fatigue_score = min(100.0, self.fatigue_score + self.TILT_PENALTY)
            is_tired_now = True

        # 5. Lógica de RECUPERACIÓN
        if not is_tired_now:
            self.fatigue_score = max(0.0, self.fatigue_score - self.FATIGUE_DECAY_RATE)

        # 6. DETERMINAR ESTADO Y ALARMA
        if self.fatigue_score >= 100:
            self.status = "!!! PELIGRO: DETENGA EL VEHÍCULO !!!"
            self.alert_manager.play_alarm()
        elif self.fatigue_score > 70:
            self.status = "SOMNOLIENTO"
            if self.fatigue_score < 95: self.alert_manager.stop_alarm()
        elif self.is_currently_squinting:
            self.status = "ENTRECERRANDO OJOS"
            self.alert_manager.stop_alarm()
        elif self.fatigue_score > 40:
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
            "is_squinting": self.is_currently_squinting,
            "attention_level": int(self.attention_level)
        }

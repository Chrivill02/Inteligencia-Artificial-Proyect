import time
from utils.alerts import AlertManager

class FatigueAnalyzer:
    # Umbrales configurables
    EAR_THRESHOLD_CLOSED = 0.15  # Solo por debajo de esto se considera "cerrado"
    EAR_THRESHOLD_SQUINT = 0.22  # Entre 0.15 y 0.22 es entrecerrado
    MAR_THRESHOLD = 0.50    
    PITCH_THRESHOLD = 1.35  
    ROLL_THRESHOLD = 20     

    # Umbrales para blendshapes
    SQUINT_SCORE_THRESHOLD = 0.35
    BLINK_SCORE_THRESHOLD = 0.65 # Más alto para evitar que squints cuenten como blinks
    TENSION_THRESHOLD = 0.30     # Cejas fruncidas/pómulos levantados
    
    # Tiempos y Tasas
    CLOSE_EYES_TIME = 1.2   
    YAWN_MIN_TIME = 1.5        # Tiempo mínimo con la boca abierta para ser bostezo
    FATIGUE_DECAY_RATE = 0.05
    
    # Incrementos por evento
    YAWN_PENALTY_FIXED = 10.0  # Penalización única por bostezo confirmado
    MICROSLEEP_PENALTY = 3.0   
    TILT_PENALTY = 1.0         
    SQUINT_PENALTY = 0.3       
    
    def __init__(self):
        self.alert_manager = AlertManager()
        self.status = "NORMAL"
        self.fatigue_score = 0.0
        self.yawn_count = 0
        self.microsleep_count = 0
        self.blink_count = 0
        self.attention_level = 100
        
        self.eye_closed_start_time = None
        self.yawn_start_time = None
        self.is_yawning_confirmed = False
        self.is_blink_active = False
        self.last_blink_time = time.time()
        self.is_currently_squinting = False

    def update(self, metrics):
        current_time = time.time()
        if not metrics["face_detected"]:
            self.status = "AUSENCIA DE ROSTRO"
            self.fatigue_score = min(100.0, self.fatigue_score + 0.1)
            return

        is_tired_now = False
        ear = metrics["ear"]
        mar = metrics["mar"]
        blink_score = metrics["blink_score"]
        squint_score = metrics["squint_score"]
        tension_score = metrics.get("tension_score", 0.0)

        # 1. Clasificación Multicriterio de Ojos
        is_really_closed = (ear < self.EAR_THRESHOLD_CLOSED) and (blink_score > self.BLINK_SCORE_THRESHOLD)
        is_squinting = (self.EAR_THRESHOLD_CLOSED <= ear < self.EAR_THRESHOLD_SQUINT) or \
                        (squint_score > self.SQUINT_SCORE_THRESHOLD) or \
                        (tension_score > self.TENSION_THRESHOLD)
        
        if is_really_closed: is_squinting = False

        # 2. Procesar Cierre de Ojos (Microsueño)
        if is_really_closed:
            if self.eye_closed_start_time is None:
                self.eye_closed_start_time = current_time
            
            elapsed = current_time - self.eye_closed_start_time
            if elapsed > self.CLOSE_EYES_TIME:
                is_tired_now = True
                self.fatigue_score = min(100.0, self.fatigue_score + self.MICROSLEEP_PENALTY)
                if self.CLOSE_EYES_TIME < elapsed < self.CLOSE_EYES_TIME + 0.1:
                    self.microsleep_count += 1
            self.is_blink_active = True
        else:
            if self.is_blink_active:
                if self.eye_closed_start_time and (current_time - self.eye_closed_start_time < 0.4):
                    self.blink_count += 1
                    self.last_blink_time = current_time
                self.is_blink_active = False
            self.eye_closed_start_time = None

        # 3. Procesar Entrecerrado
        self.is_currently_squinting = is_squinting
        is_active_tension = tension_score > self.TENSION_THRESHOLD
        
        if is_squinting and not is_really_closed:
            if not is_active_tension:
                if current_time - self.last_blink_time < 8.0:
                    self.fatigue_score = min(100.0, self.fatigue_score + self.SQUINT_PENALTY)
                    is_tired_now = True

        # 4. Análisis de Boca (Bostezo como EVENTO ÚNICO)
        if mar > self.MAR_THRESHOLD:
            if self.yawn_start_time is None:
                self.yawn_start_time = current_time
            else:
                elapsed_yawn = current_time - self.yawn_start_time
                if elapsed_yawn > self.YAWN_MIN_TIME:
                    if not self.is_yawning_confirmed:
                        self.yawn_count += 1
                        self.is_yawning_confirmed = True
                        # Aplicamos una penalización única y fija por el bostezo
                        self.fatigue_score = min(100.0, self.fatigue_score + self.YAWN_PENALTY_FIXED)
                    
                    # Marcamos como cansado para que el score no baje mientras bosteza, 
                    # pero ya NO sumamos más puntos por frame.
                    is_tired_now = True
        else:
            self.yawn_start_time = None
            self.is_yawning_confirmed = False

        # 5. Analizar Inclinación de Cabeza
        if abs(metrics["roll"]) > self.ROLL_THRESHOLD or metrics["pitch"] > self.PITCH_THRESHOLD:
            self.fatigue_score = min(100.0, self.fatigue_score + self.TILT_PENALTY)
            is_tired_now = True

        # 6. Recuperación
        if not is_tired_now:
            self.fatigue_score = max(0.0, self.fatigue_score - self.FATIGUE_DECAY_RATE)

        # 7. Estados Finales
        if self.fatigue_score >= 100:
            self.status = "!!! PELIGRO: DETENGA EL VEHÍCULO !!!"
            self.alert_manager.play_alarm()
        elif self.fatigue_score > 75:
            self.status = "SOMNOLIENTO"
            if self.fatigue_score < 95: self.alert_manager.stop_alarm()
        elif self.is_currently_squinting:
            self.status = "ENTRECERRANDO OJOS"
        elif self.fatigue_score > 40:
            self.status = "CANSADO"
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

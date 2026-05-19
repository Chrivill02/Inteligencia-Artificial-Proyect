import pygame
import os

class AlertManager:
    def __init__(self):
        pygame.mixer.init()
        self.alarm_path = "assets/sounds/alarm.wav"
        self.is_playing = False
        
        # Intentar cargar un sonido por defecto si no existe el archivo
        if not os.path.exists(self.alarm_path):
            print(f"Advertencia: No se encontró {self.alarm_path}. Las alertas visuales funcionarán, pero no habrá sonido.")
            self.sound = None
        else:
            self.sound = pygame.mixer.Sound(self.alarm_path)

    def play_alarm(self):
        if self.sound and not self.is_playing:
            self.sound.play(loops=-1) # Reproducir en bucle
            self.is_playing = True

    def stop_alarm(self):
        if self.sound and self.is_playing:
            self.sound.stop()
            self.is_playing = False

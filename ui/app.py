import customtkinter as ctk
import cv2
from PIL import Image, ImageTk
import threading
import time
from core.detector import FatigueDetector
from core.analyzer import FatigueAnalyzer
from utils.camera import get_available_cameras

class DriverGuardApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("AI Driver Guard - Sistema de Detección de Fatiga")
        self.geometry("1100x700")
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")

        # Inicializar Core
        self.detector = FatigueDetector()
        self.analyzer = FatigueAnalyzer()
        
        # Variables de control
        self.cap = None
        self.running = False
        self.last_time = time.time()
        self.fps = 0
        
        # Detección rápida de cámaras
        self.available_cameras = get_available_cameras()

        self._setup_ui()

    def _setup_ui(self):
        # Layout Principal
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Barra Lateral (Sidebar)
        self.sidebar = ctk.CTkFrame(self, width=280, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        
        self.logo_label = ctk.CTkLabel(self.sidebar, text="DRIVER GUARD AI", font=ctk.CTkFont(size=22, weight="bold"))
        self.logo_label.pack(pady=30, padx=20)

        # Selector de Cámara
        ctk.CTkLabel(self.sidebar, text="Seleccionar Cámara:", font=("Roboto", 12)).pack(pady=(10, 0), padx=20, anchor="w")
        camera_options = [f"Cámara {i}" for i in self.available_cameras] if self.available_cameras else ["No detectadas"]
        self.camera_selector = ctk.CTkComboBox(self.sidebar, values=camera_options)
        self.camera_selector.pack(pady=(5, 20), padx=20, fill="x")
        if self.available_cameras:
            self.camera_selector.set(camera_options[0])

        self.btn_start = ctk.CTkButton(self.sidebar, text="INICIAR MONITOREO", command=self.start_camera, fg_color="#27ae60", hover_color="#2ecc71")
        self.btn_start.pack(pady=10, padx=20)

        self.btn_stop = ctk.CTkButton(self.sidebar, text="DETENER", command=self.stop_camera, fg_color="#c0392b", hover_color="#e74c3c")
        self.btn_stop.pack(pady=10, padx=20)

        # Estadísticas en Sidebar
        self.stats_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.stats_frame.pack(pady=40, fill="x", padx=20)

        self.lbl_blinks = self._create_stat_label(self.stats_frame, "Parpadeos", "0")
        self.lbl_yawns = self._create_stat_label(self.stats_frame, "Bostezos", "0")
        self.lbl_microsleeps = self._create_stat_label(self.stats_frame, "Microsueños", "0")
        self.lbl_fps = self._create_stat_label(self.stats_frame, "FPS", "0")

        # Área de Video
        self.video_container = ctk.CTkFrame(self, corner_radius=15)
        self.video_container.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")
        
        self.video_label = ctk.CTkLabel(self.video_container, text="Cámara no iniciada", font=("Roboto", 16))
        self.video_label.pack(expand=True, fill="both", padx=10, pady=10)

        # Panel Inferior de Alertas
        self.alert_panel = ctk.CTkFrame(self, height=120)
        self.alert_panel.grid(row=1, column=0, columnspan=2, sticky="ew", padx=20, pady=(0, 20))
        
        self.lbl_status_main = ctk.CTkLabel(self.alert_panel, text="ESTADO: DESCONECTADO", font=ctk.CTkFont(size=24, weight="bold"))
        self.lbl_status_main.pack(side="left", padx=30, pady=20)

        self.progress_frame = ctk.CTkFrame(self.alert_panel, fg_color="transparent")
        self.progress_frame.pack(side="right", fill="both", expand=True, padx=30)
        
        self.lbl_fatigue_pct = ctk.CTkLabel(self.progress_frame, text="Nivel de Fatiga: 0%", font=("Roboto", 14))
        self.lbl_fatigue_pct.pack(pady=(10, 5))
        
        self.fatigue_bar = ctk.CTkProgressBar(self.progress_frame, height=15)
        self.fatigue_bar.set(0)
        self.fatigue_bar.pack(fill="x", padx=10)

    def _create_stat_label(self, parent, title, value):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="x", pady=5)
        ctk.CTkLabel(frame, text=f"{title}:", font=("Roboto", 13)).pack(side="left")
        lbl_val = ctk.CTkLabel(frame, text=value, font=("Roboto", 14, "bold"), text_color="#3498db")
        lbl_val.pack(side="right")
        return lbl_val

    def start_camera(self):
        if not self.running:
            # Obtener índice seleccionado
            try:
                cam_text = self.camera_selector.get()
                cam_index = int(cam_text.split(" ")[1])
            except:
                cam_index = 0

            # Intentar abrir con DSHOW para mejor compatibilidad en Windows
            self.cap = cv2.VideoCapture(cam_index, cv2.CAP_DSHOW)
            
            # Si no abre, intentar con el backend por defecto (MSMF)
            if not self.cap.isOpened():
                self.cap = cv2.VideoCapture(cam_index)

            if not self.cap.isOpened():
                self.lbl_status_main.configure(text="ERROR: NO SE PUDO ABRIR CÁMARA", text_color="#e74c3c")
                return

            self.running = True
            self.lbl_status_main.configure(text="ESTADO: NORMAL", text_color="#2ecc71")
            threading.Thread(target=self.video_loop, daemon=True).start()

    def stop_camera(self):
        self.running = False
        if self.cap:
            self.cap.release()
        self.video_label.configure(image=None, text="Cámara no iniciada")
        self.lbl_status_main.configure(text="ESTADO: DESCONECTADO", text_color="white")
        self.analyzer.alert_manager.stop_alarm()

    def video_loop(self):
        while self.running:
            ret, frame = self.cap.read()
            if not ret:
                break
            
            # Procesar IA
            metrics = self.detector.process_frame(frame)
            self.analyzer.update(metrics)
            stats = self.analyzer.get_stats()
            
            # Calcular FPS
            current_time = time.time()
            self.fps = 1 / (current_time - self.last_time)
            self.last_time = current_time

            # Dibujar en Frame
            frame = self.detector.draw_annotations(frame, metrics)
            frame = self._draw_ui_overlays(frame, stats)

            # Actualizar Interfaz
            self._update_ui_elements(stats)

            # Convertir para Tkinter
            img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            img_tk = ImageTk.PhotoImage(image=img)
            
            self.video_label.configure(image=img_tk)
            self.video_label.image = img_tk # Mantener referencia

    def _draw_ui_overlays(self, frame, stats):
        # Alerta visual roja en pantalla si hay somnolencia extrema
        if "ALERTA" in stats["status"]:
            h, w, _ = frame.shape
            cv2.rectangle(frame, (0, 0), (w, h), (0, 0, 200), 10)
            cv2.putText(frame, "!!! PELIGRO !!!", (w//2 - 150, h//2), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 255), 4)
        return frame

    def _update_ui_elements(self, stats):
        self.lbl_status_main.configure(text=f"ESTADO: {stats['status']}")
        
        # Colores dinámicos de estado
        if "PELIGRO" in stats["status"]:
            self.lbl_status_main.configure(text_color="#e74c3c")
            self.alert_panel.configure(fg_color="#4b1d1d")
        elif stats["status"] == "SOMNOLIENTO":
            self.lbl_status_main.configure(text_color="#e67e22")
            self.alert_panel.configure(fg_color="#2c2c2e")
        elif stats["status"] == "ENTRECERRANDO OJOS":
            self.lbl_status_main.configure(text_color="#f1c40f")
            self.alert_panel.configure(fg_color="#2c2c2e")
        elif stats["status"] == "CANSADO":
            self.lbl_status_main.configure(text_color="#3498db")
            self.alert_panel.configure(fg_color="#2c2c2e")
        else:
            self.lbl_status_main.configure(text_color="#2ecc71")
            self.alert_panel.configure(fg_color="#2c2c2e")

        self.fatigue_bar.set(stats["fatigue_score"] / 100)
        self.lbl_fatigue_pct.configure(text=f"Nivel de Fatiga: {stats['fatigue_score']}%")
        self.lbl_blinks.configure(text=str(stats["blink_count"]))
        self.lbl_yawns.configure(text=str(stats["yawn_count"]))
        self.lbl_microsleeps.configure(text=str(stats["microsleep_count"]))
        self.lbl_fps.configure(text=f"{int(self.fps)}")

if __name__ == "__main__":
    app = DriverGuardApp()
    app.mainloop()

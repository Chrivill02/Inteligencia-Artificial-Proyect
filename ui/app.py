import customtkinter as ctk
import cv2
from PIL import Image, ImageTk
import threading
import time
from core.detector import FatigueDetector
from core.analyzer import FatigueAnalyzer

class DriverGuardApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("AI Driver Guard - Debug & Dev Mode")
        self.geometry("1100x700")
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("dark-blue")

        # Inicializar Core
        self.detector = FatigueDetector()
        self.analyzer = FatigueAnalyzer()
        
        # Variables de control
        self.cap = None
        self.running = False
        self.last_time = time.time()
        self.fps = 0

        self._setup_ui()

    def _setup_ui(self):
        # Layout Principal
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Barra Lateral (Sidebar) con estilo industrial
        self.sidebar = ctk.CTkFrame(self, width=280, corner_radius=0, fg_color="#1e1e1e")
        self.sidebar.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        
        self.logo_label = ctk.CTkLabel(self.sidebar, text="SYSTEM_DEBUG_MODE v1.0", font=ctk.CTkFont(family="Consolas", size=18, weight="bold"), text_color="#888888")
        self.logo_label.pack(pady=30, padx=20)

        self.btn_start = ctk.CTkButton(self.sidebar, text="RUN ANALYSIS", command=self.start_camera, font=("Consolas", 13), fg_color="#333333", hover_color="#444444", border_width=1, border_color="#555555")
        self.btn_start.pack(pady=10, padx=20)

        self.btn_stop = ctk.CTkButton(self.sidebar, text="STOP", command=self.stop_camera, font=("Consolas", 13), fg_color="#333333", hover_color="#444444", border_width=1, border_color="#555555")
        self.btn_stop.pack(pady=10, padx=20)

        # Estadísticas en Sidebar
        self.stats_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.stats_frame.pack(pady=40, fill="x", padx=20)

        self.lbl_yawns = self._create_stat_label(self.stats_frame, "Bostezos", "0")
        self.lbl_microsleeps = self._create_stat_label(self.stats_frame, "Microsueños", "0")
        self.lbl_fps = self._create_stat_label(self.stats_frame, "FPS", "0")

        # Área de Video con borde industrial
        self.video_container = ctk.CTkFrame(self, corner_radius=5, border_width=2, border_color="#333333", fg_color="#000000")
        self.video_container.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")
        
        self.video_label = ctk.CTkLabel(self.video_container, text="[SYSTEM_IDLE: CAMERA_READY]", font=("Consolas", 16), text_color="#555555")
        self.video_label.pack(expand=True, fill="both", padx=10, pady=10)

        # Panel Inferior de Alertas
        self.alert_panel = ctk.CTkFrame(self, height=120, fg_color="#1e1e1e", corner_radius=0)
        self.alert_panel.grid(row=1, column=0, columnspan=2, sticky="ew", padx=0, pady=0)
        
        self.lbl_status_main = ctk.CTkLabel(self.alert_panel, text="STATUS: STANDBY", font=ctk.CTkFont(family="Consolas", size=20, weight="bold"), text_color="#888888")
        self.lbl_status_main.pack(side="left", padx=30, pady=20)

        self.progress_frame = ctk.CTkFrame(self.alert_panel, fg_color="transparent")
        self.progress_frame.pack(side="right", fill="both", expand=True, padx=30)
        
        self.lbl_fatigue_pct = ctk.CTkLabel(self.progress_frame, text="FATIGUE_VAL: 0%", font=("Consolas", 13), text_color="#888888")
        self.lbl_fatigue_pct.pack(pady=(10, 5))
        
        self.fatigue_bar = ctk.CTkProgressBar(self.progress_frame, height=10, progress_color="#555555", fg_color="#333333")
        self.fatigue_bar.set(0)
        self.fatigue_bar.pack(fill="x", padx=10)

    def _create_stat_label(self, parent, title, value):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="x", pady=5)
        ctk.CTkLabel(frame, text=f"{title}:", font=("Consolas", 12), text_color="#777777").pack(side="left")
        lbl_val = ctk.CTkLabel(frame, text=value, font=("Consolas", 13, "bold"), text_color="#aaaaaa")
        lbl_val.pack(side="right")
        return lbl_val

    def start_camera(self):
        if not self.running:
            self.cap = cv2.VideoCapture(0)
            self.running = True
            self.lbl_status_main.configure(text="STATUS: MONITORING", text_color="#aaaaaa")
            threading.Thread(target=self.video_loop, daemon=True).start()

    def stop_camera(self):
        self.running = False
        if self.cap:
            self.cap.release()
        self.video_label.configure(image=None, text="[SYSTEM_IDLE: CAMERA_READY]")
        self.lbl_status_main.configure(text="STATUS: STANDBY", text_color="#888888")
        self.alert_panel.configure(fg_color="#1e1e1e")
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
        # Alerta visual gris oscuro/blanco para simular debug en pantalla
        if "PELIGRO" in stats["status"]:
            h, w, _ = frame.shape
            cv2.rectangle(frame, (0, 0), (w, h), (100, 100, 100), 5)
            cv2.putText(frame, ">> CRITICAL_FATIGUE_DETECTED <<", (w//2 - 250, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        return frame

    def _update_ui_elements(self, stats):
        status_text = f"STATUS: {stats['status']}"
        self.lbl_status_main.configure(text=status_text)
        
        # Estética de desarrollo: tonos de gris y cambios de brillo en lugar de colores vivos
        if "PELIGRO" in stats["status"]:
            self.lbl_status_main.configure(text_color="#ffffff")
            self.alert_panel.configure(fg_color="#333333")
            self.fatigue_bar.configure(progress_color="#ffffff")
        elif stats["status"] == "SOMNOLIENTO" or stats["status"] == "CANSADO":
            self.lbl_status_main.configure(text_color="#cccccc")
            self.alert_panel.configure(fg_color="#252525")
            self.fatigue_bar.configure(progress_color="#888888")
        else:
            self.lbl_status_main.configure(text_color="#888888")
            self.alert_panel.configure(fg_color="#1e1e1e")
            self.fatigue_bar.configure(progress_color="#555555")

        self.fatigue_bar.set(stats["fatigue_score"] / 100)
        self.lbl_fatigue_pct.configure(text=f"FATIGUE_VAL: {stats['fatigue_score']}%")
        self.lbl_yawns.configure(text=str(stats["yawn_count"]))
        self.lbl_microsleeps.configure(text=str(stats["microsleep_count"]))
        self.lbl_fps.configure(text=f"{int(self.fps)}")

if __name__ == "__main__":
    app = DriverGuardApp()
    app.mainloop()

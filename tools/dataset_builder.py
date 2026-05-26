import cv2
import pandas as pd
import os
import sys

# Añadir el directorio raíz al path para poder importar core
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from core.detector import FatigueDetector

def main():
    detector = FatigueDetector()
    cap = cv2.VideoCapture(0)
    
    data = []
    print("\n--- RECOLECTOR DE DATOS PARA IA ---")
    print("Instrucciones:")
    print("1. Mantén presionada 'd' para capturar estado DESPIERTO (Label 0)")
    print("2. Mantén presionada 'f' para capturar estado FATIGA (Label 1)")
    print("3. Presiona 's' para GUARDAR y salir")
    print("4. Presiona 'q' para SALIR SIN GUARDAR\n")

    count_d = 0
    count_f = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        metrics = detector.process_frame(frame)
        frame = detector.draw_annotations(frame, metrics)

        # Mostrar estado en pantalla
        cv2.putText(frame, f"Despierto (d): {count_d}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(frame, f"Fatiga (f): {count_f}", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        cv2.putText(frame, "Presiona 's' para guardar", (10, h-20 if 'h' in locals() else 460), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

        h, w, _ = frame.shape
        cv2.imshow("Generando Dataset - AI Driver Guard", frame)

        key = cv2.waitKey(1) & 0xFF
        
        if metrics["face_detected"]:
            # Solo guardamos si se detecta el rostro
            row = {
                "ear": metrics["ear"],
                "mar": metrics["mar"],
                "roll": metrics["roll"],
                "pitch": metrics["pitch"],
                "label": None
            }

            if key == ord('d'):
                row["label"] = 0
                data.append(row)
                count_d += 1
            elif key == ord('f'):
                row["label"] = 1
                data.append(row)
                count_f += 1

        if key == ord('s'):
            if len(data) > 0:
                df = pd.DataFrame(data)
                output_path = os.path.join("data", "dataset.csv")
                df.to_csv(output_path, index=False)
                print(f"\n¡Éxito! Dataset guardado en {output_path}")
                print(f"Total filas: {len(data)} (Despierto: {count_d}, Fatiga: {count_f})")
            else:
                print("\nNo hay datos para guardar.")
            break
        
        elif key == ord('q'):
            print("\nSalida sin guardar.")
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()

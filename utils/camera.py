import cv2
import concurrent.futures

def check_camera_index(index):
    """
    Verifica si un índice de cámara es válido probando diferentes backends.
    """
    # Intentar primero con DSHOW (rápido en Windows para cámaras USB)
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    if cap.isOpened():
        ret, _ = cap.read()
        if ret:
            cap.release()
            return index
    
    # Intentar con MSMF (Media Foundation, estándar moderno de Windows)
    cap = cv2.VideoCapture(index, cv2.CAP_MSMF)
    if cap.isOpened():
        ret, _ = cap.read()
        if ret:
            cap.release()
            return index
            
    return None

def get_available_cameras(limit=10):
    """
    Detecta cámaras disponibles en paralelo aumentando el rango de búsqueda.
    """
    available_indices = []
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=limit) as executor:
        futures = [executor.submit(check_camera_index, i) for i in range(limit)]
        for future in concurrent.futures.as_completed(futures):
            result = future.result()
            if result is not None and result not in available_indices:
                available_indices.append(result)
    
    return sorted(available_indices)

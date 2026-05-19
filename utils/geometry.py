import numpy as np

def calculate_ear(eye_points):
    """
    Calcula el Eye Aspect Ratio (EAR)
    EAR = (|p2-p6| + |p3-p5|) / (2 * |p1-p4|)
    """
    # Distancias verticales
    v1 = np.linalg.norm(eye_points[1] - eye_points[5])
    v2 = np.linalg.norm(eye_points[2] - eye_points[4])
    # Distancia horizontal
    h = np.linalg.norm(eye_points[0] - eye_points[3])
    
    ear = (v1 + v2) / (2.0 * h)
    return ear

def calculate_mar(mouth_points):
    """
    Calcula el Mouth Aspect Ratio (MAR)
    Específicamente para la apertura interna de la boca.
    """
    # Distancias verticales (puntos internos)
    v1 = np.linalg.norm(mouth_points[1] - mouth_points[7])
    v2 = np.linalg.norm(mouth_points[2] - mouth_points[6])
    v3 = np.linalg.norm(mouth_points[3] - mouth_points[5])
    # Distancia horizontal
    h = np.linalg.norm(mouth_points[0] - mouth_points[4])
    
    mar = (v1 + v2 + v3) / (2.0 * h)
    return mar

def get_head_tilt(landmarks_array):
    """
    Calcula la inclinación de la cabeza (Pitch y Roll simplificado)
    basado en puntos clave como la nariz, mentón y ojos.
    """
    # Puntos de referencia:
    # 1: Punta de la nariz
    # 152: Mentón
    # 33: Ojo Izquierdo (esquina externa)
    # 263: Ojo Derecho (esquina externa)
    
    nose = landmarks_array[1]
    chin = landmarks_array[152]
    left_eye = landmarks_array[33]
    right_eye = landmarks_array[263]
    
    # Pitch (Inclinación hacia adelante/atrás)
    # Relación entre la distancia nariz-mentón y la distancia entre ojos
    eye_dist = np.linalg.norm(left_eye - right_eye)
    nose_chin_dist = np.linalg.norm(nose - chin)
    
    pitch = nose_chin_dist / eye_dist
    
    # Roll (Inclinación lateral)
    dY = right_eye[1] - left_eye[1]
    dX = right_eye[0] - left_eye[0]
    angle = np.degrees(np.arctan2(dY, dX))
    
    return angle, pitch

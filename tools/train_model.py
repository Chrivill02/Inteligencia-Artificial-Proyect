import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
import joblib
import os

def train():
    dataset_path = os.path.join("data", "dataset.csv")
    model_dir = os.path.join("assets", "models")
    model_path = os.path.join(model_dir, "fatigue_model.pkl")

    if not os.path.exists(dataset_path):
        print(f"Error: No se encontró el archivo {dataset_path}. Ejecuta primero tools/dataset_builder.py")
        return

    # 1. Cargar datos
    print("Cargando dataset...")
    df = pd.read_csv(dataset_path)
    
    # 2. Preparar features (X) y etiquetas (y)
    X = df[['ear', 'mar', 'roll', 'pitch']]
    y = df['label']

    # 3. Dividir en entrenamiento y prueba (80% / 20%)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # 4. Crear y entrenar el modelo (Random Forest)
    print("Entrenando modelo Random Forest...")
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)

    # 5. Evaluar
    y_pred = model.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    
    print("\n--- RESULTADOS DEL ENTRENAMIENTO ---")
    print(f"Precisión (Accuracy): {acc * 100:.2f}%")
    print("\nMatriz de Confusión:")
    print(confusion_matrix(y_test, y_pred))
    print("\nReporte de Clasificación:")
    print(classification_report(y_test, y_pred))

    # 6. Guardar el modelo
    os.makedirs(model_dir, exist_ok=True)
    joblib.dump(model, model_path)
    print(f"\n¡Modelo guardado exitosamente en: {model_path}")

if __name__ == "__main__":
    train()

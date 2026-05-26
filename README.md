# Proyecto Inteligencia Artificial - Driver Guard

Este proyecto utiliza visión artificial para detectar signos de fatiga en conductores y emitir alertas preventivas.

## Requisitos

- Python 3.10+
- Entorno virtual (recomendado)

## Instalación

1. Clona el repositorio:
   ```bash
   git clone <url-del-repositorio>
   cd Inteligencia-Artificial-Proyect
   ```

2. Crea y activa un entorno virtual:
   ```bash
   # Windows
   python -m venv venv
   .\venv\Scripts\activate

   # Linux/macOS
   python3 -m venv venv
   source venv/bin/activate
   ```

3. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```

## Ejecución

Para iniciar la aplicación principal:
```bash
python main.py
```

## Herramientas adicionales

- `tools/dataset_builder.py`: Para capturar datos y construir el dataset.
- `tools/train_model.py`: Para entrenar el modelo de detección de fatiga.

## Estructura del Proyecto

- `assets/`: Modelos de IA y sonidos de alerta.
- `core/`: Lógica de detección y análisis de fatiga.
- `ui/`: Interfaz gráfica (CustomTkinter).
- `utils/`: Utilidades para cámara, alertas y cálculos geométricos.
- `data/`: Dataset utilizado para el entrenamiento.

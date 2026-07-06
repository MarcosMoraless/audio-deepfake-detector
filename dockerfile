# Imagen base con PyTorch y soporte CUDA
FROM pytorch/pytorch:2.1.0-cuda11.8-cudnn8-runtime

# Dependencias del sistema
RUN apt-get update && apt-get install -y \
    ffmpeg \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Directorio de trabajo
WORKDIR /app

# Dependencias de Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar el proyecto
COPY . .

# Puerto web
EXPOSE 7860

# Launch
CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:7860", "app:app"]
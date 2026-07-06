import os, torch, uuid, json, redis, librosa, subprocess, yt_dlp, numpy as np
from pydub import AudioSegment
from models.SpoofSSL.system import System

# Directorio raíz del proyecto
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CARPETA_ENTRADA = os.path.join(BASE_DIR, "received_files")
CARPETA_SALIDA = os.path.join(BASE_DIR, "output_files")

os.makedirs(CARPETA_ENTRADA, exist_ok=True)
os.makedirs(CARPETA_SALIDA, exist_ok=True)

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
REDIS_COLA = 'cola_trabajos'

# Función para leer y convertir el archivo de audio a mono y 16 kHz
def leer_y_convertir_a_mono_16k(audio_path):
    audio = AudioSegment.from_file(audio_path)
    audio = audio.set_channels(1)
    audio = audio.set_sample_width(2)
    audio = audio.set_frame_rate(16000)
    audio_data = np.array(audio.get_array_of_samples(), dtype=np.int16)
    return audio_data

def leer_waveform(audio_path):
    waveform, sr = librosa.load(audio_path, sr=16000, mono=True)
    return waveform

def procesar_archivos_en_cola(estimator):
    r = redis.StrictRedis(host=REDIS_HOST, port=REDIS_PORT, db=0)

    while True:
        _, valor = r.blpop(REDIS_COLA)
        identificador_trabajo = valor.decode('utf-8')
        print(f"Procesando: {identificador_trabajo}")

        sent_audio_path = os.path.join(CARPETA_ENTRADA, identificador_trabajo)
        identificador_resultado = 'RESULTADO_' + identificador_trabajo

        try:
            size = os.path.getsize(sent_audio_path)
            print(f"Tamaño del archivo: {size} bytes")

            # Cargar audio con pydub para obtener duración
            audio = AudioSegment.from_file(sent_audio_path)
            duration = len(audio) / 1000.0
            nombre_archivo, extension = os.path.splitext(identificador_trabajo)
            formato = extension.lstrip('.')

            # Leer como waveform
            waveform = leer_y_convertir_a_mono_16k(sent_audio_path)/32768.0
            # waveform = librosa.load(sent_audio_path, sr=16000)[0]
            input_data = {'audio': waveform}

            print("Ejecutando modelo...")
            output_data = estimator.predict(input_data)
            prob = float(output_data['calib_proba'])  # entre 0-1
            print(output_data)
            resultado = {
                "nombre": identificador_trabajo,
                "duracion": round(duration, 2),
                "tamano": size,
                "formato": formato,
                "metodo_eval": [
                    {"nombre_metodo": "SpoofSSL", "falsificacion": round(prob, 5)},
                    {"nombre_metodo": "Prueba1", "falsificacion": 0}, # Añadir más según número de diferentes métodos de evaluación
                    {"nombre_metodo": "Prueba2", "falsificacion": 0},
                    {"nombre_metodo": "Prueba3", "falsificacion": 0},
                    {"nombre_metodo": "Prueba4", "falsificacion": 0},
                    {"nombre_metodo": "Prueba5", "falsificacion": 0},
                ]
            }

            # Guardar resultado en Redis
            r.set(name=identificador_resultado, value=json.dumps(resultado))
            print(f"Resultado guardado en Redis: {identificador_resultado}")

        except Exception as e:
            print(f"Error al procesar archivo {identificador_trabajo}: {e}")
            r.set(name=identificador_resultado, value='Error')

def load_model(dir_model, device):
    print("Cargando modelo...")
    estimator = System(dir_model, device)
    print("Modelo cargado.")
    return estimator

def hook_descarga(d):
    if d['status'] == 'downloading':
        porcentaje = d.get('_percent_str', '').strip()
        velocidad = d.get('_speed_str', '').strip()
        eta = d.get('eta', '')
        print(f"Descargando: {porcentaje} a {velocidad} - ETA: {eta} s")
    elif d['status'] == 'finished':
        print("Descarga completada. Procesando archivo...")

def get_video_duration(path):
    try:
        result = subprocess.run(
            ['ffprobe', '-v', 'error',
             '-select_streams', 'a:0',
             '-show_entries', 'format=duration',
             '-of', 'default=noprint_wrappers=1:nokey=1', path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        dur = result.stdout.strip()

        if dur and dur.replace('.', '', 1).isdigit():
            return float(dur)

        # Fallback con pydub
        audio = AudioSegment.from_file(path)
        return len(audio) / 1000.0

    except Exception as e:
        print(f"[Error duración archivo]: {e}")
        return None


def descargar_audio_youtube(url):
    try:
        output_basename = str(uuid.uuid4())
        output_path = os.path.join(CARPETA_ENTRADA, output_basename)

        ydl_opts_info = {
            'quiet': True,
            'no_warnings': True,
            'skip_download': True,
            'extractor_args': {
                'youtube': {
                    'player_client': ['android']
                }
            }
        }

        with yt_dlp.YoutubeDL(ydl_opts_info) as ydl:
            info = ydl.extract_info(url, download=False)
            duration = info.get('duration', 0)

            if duration > 15:
                return 'DURACION_EXCEDIDA', duration, None

        # Descargar archivo original sin conversiones
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': output_path + '.%(ext)s',
            'progress_hooks': [hook_descarga],
            'noplaylist': True,
            'extractor_args': {
                'youtube': {
                    'player_client': ['android']
                }
            }
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)

        extension = info["ext"]
        final_path = output_path + f".{extension}"

        if contiene_video(final_path):
            nuevo_path = output_path + ".wav"

            subprocess.run([
                "ffmpeg",
                "-y",
                "-i", final_path,
                "-vn",
                "-acodec", "pcm_s16le",
                "-ar", "16000",
                "-ac", "1",
                nuevo_path
            ], check=True)

            os.remove(final_path)
            final_path = nuevo_path

        if not os.path.exists(final_path):
            raise FileNotFoundError("El archivo de audio no se generó correctamente")
        size = os.path.getsize(final_path)
        filename = os.path.basename(final_path)
        return filename, size, duration

    except Exception as e:
        print(f"Error al descargar o procesar audio: {e}")
        return None, None, None

def contiene_video(path):
    try:
        result = subprocess.run(
            [
                "ffprobe",
                "-v", "error",
                "-select_streams", "v:0",
                "-show_entries", "stream=codec_type",
                "-of", "csv=p=0",
                path
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        return result.returncode == 0 and result.stdout.strip() == "video"

    except Exception:
        return False

if __name__ == '__main__':

    print("Iniciando procesamiento...", flush=True)

    print("=" * 50)
    print("CUDA disponible:", torch.cuda.is_available())
    print("Número de GPUs:", torch.cuda.device_count())

    if torch.cuda.is_available():
        print("GPU:", torch.cuda.get_device_name(0))

    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    print("Usando dispositivo:", device)
    print("=" * 50)

    # Ruta relativa al modelo entrenado
    MODEL_DIR = os.path.join(BASE_DIR, "models", "spoof_api")

    estimator = load_model(MODEL_DIR, device)

    procesar_archivos_en_cola(estimator)
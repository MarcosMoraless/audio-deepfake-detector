import yt_dlp
from flask import Flask, render_template, request, jsonify
import redis, uuid, os, json, tempfile

from procesar_archivos import (
    descargar_audio_youtube,
    get_video_duration
)

app = Flask(__name__)

# Configuración de Redis
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))

r = redis.StrictRedis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    db=0
)

# Directorio raíz del proyecto
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "received_files")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@app.route('/')
def index():
    return render_template('index.html')

# Verificar duración desde URL
@app.route('/check_video_duration', methods=['POST'])
def check_video_duration():
    data = request.get_json()
    url = data.get("url")

    if not url:
        return jsonify({"ok": False, "error": "No se proporcionó una URL."})

    try:
        ydl_opts = {
            'quiet': True,
            'skip_download': True,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            duracion = info.get("duration")  # en segundos

            if duracion is None:
                return jsonify({"ok": False, "error": "No se pudo obtener la duración del video."})

            return jsonify({"ok": True, "duracion": duracion})

    except Exception as e:
        return jsonify({"ok": False, "error": str(e)})

# Verificar duración desde archivo local
@app.route('/check_local_duration', methods=['POST'])
def check_local_duration():
    file = request.files.get('file')
    if not file:
        return jsonify({'ok': False, 'error': 'No se recibió archivo.'})

    with tempfile.NamedTemporaryFile(delete=False, suffix=".webm") as temp:
        file.save(temp.name)
        temp_path = temp.name

    try:
        duration = get_video_duration(temp_path)
        os.remove(temp_path)

        if duration is None:
            return jsonify({'ok': False, 'error': 'No se pudo obtener la duración del archivo.'})

        return jsonify({'ok': True, 'duracion': duration})
    except Exception as e:
        os.remove(temp_path)
        return jsonify({'ok': False, 'error': str(e)})


@app.route("/upload", methods=["POST"])
def upload():
    if 'file' not in request.files and 'url' not in request.form:
        return jsonify({"error": "No se encontró el archivo ni la URL"}), 400

    file = request.files.get('file')
    if file and file.filename != '':
        filename = f"{uuid.uuid4()}.{file.filename.rsplit('.', 1)[-1].lower()}"
        file.save(os.path.join(UPLOAD_FOLDER, filename))

        r.rpush('cola_trabajos', filename)

        return render_template("resultados.html", archivo=filename)

    url = request.form.get('url', '').strip()
    if url:
        filename, size, duration = descargar_audio_youtube(url)

        if filename == 'DURACION_EXCEDIDA':
            if duration is None:
                duration = 0.0

            return render_template(
                "index.html",
                mostrar_advanced_options=True,
                duracion=round(duration, 2),
                url_original=url,
                advertencia="La duración del vídeo excede el límite permitido (15s)."
            )

        if filename:
            r.rpush('cola_trabajos', filename)

            return render_template("resultados.html", archivo=filename, advertencia="La duración del archivo excede el límite permitido (15s).")
        else:
            return jsonify({"error": "Error al descargar el audio desde la URL."}), 400

    return jsonify({"error": "No se ha proporcionado archivo ni URL."}), 400



@app.route("/resultado", methods=["GET"])
def resultado():
    archivo = request.args.get("archivo")
    clave = f"RESULTADO_{archivo}"

    if not r.exists(clave):
        return jsonify({"estado": "pendiente"}), 202

    valor = r.get(clave).decode("utf-8")

    if valor == "Error":
        return jsonify({"estado": "error"}), 500

    # Cargar JSON y devolverlo
    resultado = json.loads(valor)

    # Carpeta donde se almacenan los resultados en formato JSON
    output_dir = os.path.join(BASE_DIR, "output_files")
    os.makedirs(output_dir, exist_ok=True)

    nombre_base, _ = os.path.splitext(archivo)
    output_path = os.path.join(output_dir, f"{nombre_base}.json")

    with open(output_path, 'w') as f:
        json.dump(resultado, f, indent=4)

    return jsonify(resultado)


if __name__ == "__main__":

    # Desarrollo local. (en Docker se utiliza Gunicorn.)
    app.run(host="0.0.0.0", port=7860, debug=False)
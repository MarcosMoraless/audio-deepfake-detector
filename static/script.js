//   ---------- SELECCIONA ARCHIVO LOCAL O URL ----------   \\


//  Al seleccionar un archivo se borrará el contenido del input de URL,
//  y al escribir una URL se borrará la selección del archivo.

document.addEventListener("DOMContentLoaded", function () {
  const fileInput = document.querySelector('input[name="file"]');
  const urlInput = document.querySelector('input[name="url"]');
  const form = document.getElementById("uploadForm");

  if (fileInput && urlInput) {
    fileInput.addEventListener("change", function () {
  if (fileInput.files.length > 0) {
    urlInput.value = "";
  }
});

    urlInput.addEventListener("input", function () {
      if (urlInput.value.trim() !== "") {
        fileInput.value = "";
      }
    });
  }

//     ------- FORMULARIO Y UPLOAD ---------   \\

//  Comprueba que exista una única selección para subir
//  URL o archivo local

  if (form) {
    form.addEventListener("submit", async function (e) {
    const file = fileInput.files[0];
    const url = urlInput.value.trim();

    if (!file && !url) {
      alert("Por favor, selecciona un archivo o introduce una URL.");
      e.preventDefault();
      return false;
    }

    if (file && url) {
      alert("Por favor, elige solo una opción: archivo o URL, no ambas.");
      e.preventDefault();
      return false;
    }

    // Si es archivo local, verificar duración antes de enviar
    if (file) {
      e.preventDefault(); // Cancelar el envío hasta validar
      const formData = new FormData();
      formData.append("file", file);

      try {
        const res = await fetch("/check_local_duration", {
          method: "POST",
          body: formData,
        });
        const data = await res.json();

        if (data.ok) {
          const duracion = parseFloat(data.duracion);
          if (duracion > 15) {

              /* FUTURE FEATURE: AUDIO TRIMMING
              mostrarOpcionesAvanzadas(duracion);
              */

              const advertenciaDiv = document.getElementById("advertencia");
              advertenciaDiv.innerHTML = "La duración del archivo excede el límite permitido (15s).";
              advertenciaDiv.style.display = "block";
          } else {
              form.submit();
          }
        } else {
          alert("Error al obtener la duración del archivo: " + data.error);
        }
      } catch (err) {
        console.error("Error en la solicitud:", err);
        alert("Error al comprobar duración del archivo.");
      }

      return false;
    }});
  }

  if (typeof archivo !== 'undefined' && archivo) {
    checkTaskStatus(archivo);
  }
});


//   ---------- OBTENER RESULTADOS ----------  \\

//  Realiza la comprobación de duración antes de analizar.
//  Por último genera la tabla donde se muestran los datos y gráficos
//  de la evaluación del archivo.

function checkTaskStatus(archivo) {
  const statusDiv = document.getElementById("status");
  const resultContainer = document.getElementById("resultContainer");
  const resultBody = document.getElementById("resultBody");

  function consultar() {
    fetch(`/resultado?archivo=${archivo}`)
      .then(res => res.json())
      .then(data => {
        if (data.estado === "pendiente") {
          statusDiv.innerHTML = "<p><strong>Procesando archivo...</strong></p>";
          setTimeout(consultar, 1000);
        } else if (data.estado === "error") {
          statusDiv.innerHTML = "<p style='color:red'><strong>Error al procesar el archivo.</strong></p>";
        } else {
          statusDiv.innerHTML = "<p><strong>Procesamiento completado.</strong></p>";
          resultContainer.style.display = "block";

          let size = data.tamano || "No disponible";
          let duration = data.duracion || "No disponible";
          let formato = data.formato || "No disponible";

          /* FUTURE FEATURE: AUDIO TRIMMING
          if (!isNaN(duration) && parseFloat(duration) > 15) {
            mostrarOpcionesAvanzadas(parseFloat(duration));
          }
          */

          resultBody.innerHTML = `
            <tr><td>Tamaño</td><td>${size} bytes</td></tr>
            <tr><td>Duración</td><td>${duration} segundos</td></tr>
            <tr><td>Formato</td><td>${formato}</td></tr>
          `;

          // Mostrar los gráficos de falsificación
          generarGraficosFalsificacion(
          data.metodo_eval.map((m, i) => ({
            ...m,
            id: i + 1
          }))
        );

        }
      })
      .catch(() => {
        statusDiv.innerHTML = "<p style='color:red'><strong>Error de conexión con el servidor.</strong></p>";
      });
  }

  consultar();
}

function actualizarNivelFalsificacion(element, porcentaje, metodo) {
  const dots = 70;
  const marked = Math.floor(dots * porcentaje / 100);
  const rotate = 360 / dots;

  element.innerHTML = "";

  // Crear puntos de falsificación
  for (let i = 0; i < dots; i++) {
    const punto = document.createElement("div");
    punto.className = "points";
    punto.style.setProperty("--i", i);
    punto.style.setProperty("--rot", `${rotate}deg`);
    element.appendChild(punto);
  }

  // Marcar los puntos según el porcentaje
  const pointsMarked = element.querySelectorAll('.points');
  for (let i = 0; i < marked; i++) {
    pointsMarked[i].classList.add('marked');
  }

  const color = getColor(porcentaje / 100);
  element.style.setProperty('--bgColor', color);

  // Insertar texto centrado
  const texto = document.createElement("div");
  texto.className = "text";
  texto.innerHTML = `
    <div style="font-size: 28px; font-weight: bold;">${porcentaje.toFixed(1)}%</div>
    <div style="font-size: 16px;">${metodo}</div>
  `;
  element.appendChild(texto);
}

function getColor(value) {
  const r = Math.min(255, Math.floor(value * 255));
  const g = Math.min(255, Math.floor((1 - value) * 255));
  return `rgb(${g}, ${r}, 0)`;
}

if (typeof archivo !== 'undefined' && archivo) {
  checkTaskStatus(archivo);
}


function generarGraficosFalsificacion(metodos) {
  const contenedor = document.getElementById("methodGraphs");

  // Limpiar el contenedor si ya había algo
  contenedor.innerHTML = `
    <h4>Niveles de Falsificación según Métodos de Evaluación</h4>
    <div id="graphRowsContainer"></div>
  `;

  const rowsContainer = document.getElementById("graphRowsContainer");
  rowsContainer.classList.add("graph-container");
  rowsContainer.style.flexDirection = "column"; // Apilar filas verticalmente

  let rowDiv = null;
  let count = 0;

  // Filtrar métodos con falsificación > 0
  const metodosValidos = metodos.filter(m => m.falsificacion > 0);

  metodosValidos.forEach((metodo, index) => {
    if (count % 3 === 0) {
      rowDiv = document.createElement("div");
      rowDiv.classList.add("graph-container"); // Usar mismo estilo para alinear fila
      rowsContainer.appendChild(rowDiv);
    }

    const box = document.createElement("div");
    box.classList.add("graph-box");

    const grafico = document.createElement("div");
    grafico.classList.add("circle");

    actualizarNivelFalsificacion(grafico, metodo.falsificacion * 100, metodo.nombre_metodo);

    box.appendChild(grafico);
    rowDiv.appendChild(box);

    count++;
  });
}

/* ============================================================
   FUTURE FEATURE: AUDIO TRIMMING TOOL

   Esta funcionalidad permite seleccionar un segmento de audio
   cuando la duración supera el límite permitido.

   Se desarrollará en la rama audio-trimming
=============================================================

//   ----- OPCIONES DE RECORTE DE AUDIO -----  \\

//   Visibilidad, estructura y funcionalidad de las opciones
//   avanzadas para el recorte del audio.

let videoDuration = 0;
const minSegment = 5;
const maxSegment = 15;

// Elementos
const startTimeInput = document.getElementById("startTime");
const endTimeInput = document.getElementById("endTime");
const startMarker = document.getElementById("startMarker");
const endMarker = document.getElementById("endMarker");
const timeBar = document.getElementById("timeBar");
const submitBtn = document.getElementById("submitBtn");
const highlight = document.getElementById("highlight");

function segundosAFormato(s) {
  const m = Math.floor(s / 60);
  const sec = Math.floor(s % 60);
  return `${m}:${sec.toString().padStart(2, '0')}`;
}

function formatoASegundos(str) {
  const [m, s] = str.split(":").map(Number);
  return m * 60 + s;
}

function porcentajeAPx(p) {
  return p * timeBar.offsetWidth;
}

function pxAPorcentaje(px) {
  return px / timeBar.offsetWidth;
}

function mostrarOpcionesAvanzadas(duracion) {
  videoDuration = duracion;
  document.getElementById("advancedOptions").style.display = "block";

  // Por defecto: inicio en 0, fin en 15
  let start = 0;
  let end = Math.min(15, duracion);

  setRecorte(start, end);
  habilitarArrastre();
}

function setRecorte(start, end) {
  const startP = start / videoDuration;
  const endP = end / videoDuration;

  const startPx = porcentajeAPx(startP);
  const endPx = porcentajeAPx(endP);

  startMarker.style.left = `${startPx}px`;
  endMarker.style.left = `${endPx}px`;

  startTimeInput.value = segundosAFormato(start);
  endTimeInput.value = segundosAFormato(end);

  actualizarHighlight();
  validarRecorte();
}

function actualizarHighlight() {
  const left = parseFloat(startMarker.style.left);
  const right = parseFloat(endMarker.style.left);
  highlight.style.left = `${left}px`;
  highlight.style.width = `${right - left}px`;
}

function habilitarArrastre() {
  [startMarker, endMarker].forEach(marker => {
    marker.onmousedown = e => {
      const onMove = moveEvent => {
        const rect = timeBar.getBoundingClientRect();
        let x = moveEvent.clientX - rect.left;

        x = Math.max(0, Math.min(x, timeBar.offsetWidth));
        marker.style.left = `${x}px`;

        const startSec = (parseFloat(startMarker.style.left) / timeBar.offsetWidth) * videoDuration;
        const endSec = (parseFloat(endMarker.style.left) / timeBar.offsetWidth) * videoDuration;

        startTimeInput.value = segundosAFormato(startSec);
        endTimeInput.value = segundosAFormato(endSec);
        actualizarHighlight();
        validarRecorte();
      };

      const onUp = () => {
        document.removeEventListener("mousemove", onMove);
        document.removeEventListener("mouseup", onUp);
      };

      document.addEventListener("mousemove", onMove);
      document.addEventListener("mouseup", onUp);
    };
  });
}

function validarRecorte() {
  const start = formatoASegundos(startTimeInput.value);
  const end = formatoASegundos(endTimeInput.value);
  const duracion = end - start;

  if (
    start >= 0 &&
    end <= videoDuration &&
    end > start &&
    duracion >= minSegment &&
    duracion <= maxSegment
  ) {
    submitBtn.disabled = false;
  } else {
    submitBtn.disabled = true;
  }
}

// Para sincronizar cuando cambian inputs manuales
[startTimeInput, endTimeInput].forEach(input => {
  input.addEventListener("change", () => {
    let start = formatoASegundos(startTimeInput.value);
    let end = formatoASegundos(endTimeInput.value);

    if (isNaN(start) || start < 0) start = 0;
    if (isNaN(end) || end > videoDuration) end = videoDuration;

    // Ajustar si fuera del rango permitido
    if (end - start < minSegment) end = start + minSegment;
    if (end - start > maxSegment) end = start + maxSegment;
    if (end > videoDuration) {
      end = videoDuration;
      start = end - maxSegment;
    }

    setRecorte(start, end);
  });
});
*/
import requests
import random
import time
from datetime import datetime, timezone

# CONFIGURACIÓN DEL SERVICIO
TOKEN        = "def456"
SERVICE_NAME = "service_beta"
URL          = "http://localhost:5000/logs"

SEVERITIES = ["INFO", "INFO", "DEBUG", "ERROR", "WARNING", "CRITICAL"]

MESSAGES = {
    "INFO":     [
        "Stress test: operación #{n} completada en {ms}ms.",
        "Stress test: batch #{n} procesado correctamente.",
        "Stress test: worker #{n} activo.",
    ],
    "DEBUG":    [
        "Stress test: iteración #{n} — heap size {ms}KB.",
        "Stress test: checkpoint #{n} alcanzado.",
    ],
    "ERROR":    [
        "Stress test: error de conexión en iteración #{n}.",
        "Stress test: timeout después de {ms}ms en request #{n}.",
        "Stress test: excepción en worker #{n} — reintentando.",
    ],
    "WARNING":  [
        "Stress test: uso de CPU elevado en ciclo #{n}.",
        "Stress test: cola de mensajes llena ({n} pendientes).",
    ],
    "CRITICAL": [
        "Stress test: fallo crítico en nodo #{n}.",
        "Stress test: sin conexión a base de datos tras {n} reintentos.",
    ],
}

# GENERADOR DE LOGS

def generate_log(index):
    """
    Genera un log de stress test.
    Recibe el índice para que los mensajes varíen entre sí.
    """
    severity = random.choice(SEVERITIES)
    template = random.choice(MESSAGES[severity])

    message = template.format(
        n=index,
        ms=random.randint(10, 5000),
    )

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service":   SERVICE_NAME,
        "severity":  severity,
        "message":   message
    }


# ENVÍO AL SERVIDOR

CANTIDAD = 1000

headers = {
    "Authorization": f"Token {TOKEN}",
    "Content-Type":  "application/json"
}

# Generamos los 1000 logs antes de enviar para no medir el tiempo de generación
logs = [generate_log(i) for i in range(CANTIDAD)]

print(f"enviando {CANTIDAD} logs como '{SERVICE_NAME}'")
print(f"   URL: {URL}")

try:
    start    = time.time()
    response = requests.post(URL, json=logs, headers=headers, timeout=30)
    end      = time.time()

    tiempo = end - start

    print(f"\n Status:         {response.status_code}")
    print(f"   Response:       {response.json()}")
    print(f"   Tiempo total:   {tiempo:.2f} segundos")
    print(f"   Throughput:     {CANTIDAD / tiempo:.0f} logs/segundo")

except requests.exceptions.ConnectionError:
    print(" Error: No se pudo conectar al servidor. ¿Está corriendo servidor.py?")
except requests.exceptions.Timeout:
    print(" Error: El servidor tardó más de 30 segundos. Puede estar sobrecargado.")

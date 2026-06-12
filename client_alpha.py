import requests
import random
from datetime import datetime, timezone

# CONFIGURACIÓN DEL SERVICIO
TOKEN        = "abc123"
SERVICE_NAME = "service_alpha"
URL          = "http://localhost:5000/logs"
SEVERITIES = ["INFO", "INFO", "INFO", "DEBUG", "ERROR", "WARNING"]

# INFO aparece más veces → es más probable (simula la realidad)
MESSAGES = {
    "INFO":    [
        "Solicitud procesada correctamente para usuario #{uid}.",
        "Conexión a base de datos establecida en {ms}ms.",
        "Caché actualizado. Entradas refrescadas: {n}.",
        "Servicio iniciado correctamente.",
    ],
    "DEBUG":   [
        "Iniciando validación del token de sesión #{uid}.",
        "Query ejecutada en {ms}ms: SELECT * FROM users WHERE id={uid}.",
        "Variable de entorno cargada: DB_HOST=localhost.",
    ],
    "ERROR":   [
        "Timeout al conectar con servicio externo después de {ms}ms.",
        "Usuario #{uid} no encontrado en la base de datos.",
        "Fallo en el envío del email de confirmación.",
        "Error 500: excepción no controlada en /api/checkout.",
    ],
    "WARNING": [
        "Memoria disponible por debajo del 20%.",
        "Reintento #{n} de conexión a Redis.",
        "Token de sesión próximo a expirar para usuario #{uid}.",
    ],
}

# GENERADOR DE LOGS

def generate_log():

    severity = random.choice(SEVERITIES)
    template = random.choice(MESSAGES[severity])

    # Rellenamos los placeholders con valores aleatorios
    message = template.format(
        uid=random.randint(1000, 9999),
        ms=random.randint(10, 3000),
        n=random.randint(1, 10),
    )

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),  # ISO 8601 con timezone
        "service":   SERVICE_NAME,
        "severity":  severity,
        "message":   message
    }

# ENVÍO AL SERVIDOR

# Header de autenticación requerido por el servidor
headers = {
    "Authorization": f"Token {TOKEN}",
    "Content-Type":  "application/json"
}

# Generamos una lista de 5 logs
CANTIDAD = 5
logs = [generate_log() for _ in range(CANTIDAD)]

print(f" Enviando {CANTIDAD} logs como '{SERVICE_NAME}'...")

try:
    response = requests.post(URL, json=logs, headers=headers, timeout=5)

    print(f" Status:   {response.status_code}")
    print(f" Response: {response.json()}")

except requests.exceptions.ConnectionError:
    print(" Error: No se pudo conectar al servidor. ¿Está corriendo servidor.py?")
except requests.exceptions.Timeout:
    print(" Error: El servidor tardó demasiado en responder.")

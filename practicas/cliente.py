"""
cliente_challenge.py — Challenge: enviar logs al servidor
==========================================================
Objetivo: completar las funciones marcadas con TODO
          para que el cliente pueda enviar logs al servidor.

Antes de correr:
    pip install requests
    python servidor.py   ← en otra terminal

Luego:
    python cliente_challenge.py
"""

import requests
import random
from datetime import datetime, timezone

# ── Configuración ────────────────────────────────────────────
URL_SERVIDOR  = "http://localhost:5000/logs"
TOKEN         = "token_alpha"
SERVICE_NAME  = "service_alpha"

SEVERITIES = ["INFO", "INFO", "INFO", "DEBUG", "ERROR", "WARNING"]
MESSAGES = {
    "INFO":    ["Solicitud procesada para usuario #{uid}.", "Conexión establecida en {ms}ms."],
    "DEBUG":   ["Query ejecutada en {ms}ms para usuario #{uid}."],
    "ERROR":   ["Timeout después de {ms}ms.", "Usuario #{uid} no encontrado."],
    "WARNING": ["Reintento #{n} de conexión a Redis."],
}


# ══════════════════════════════════════════════════════════════
# CHALLENGE 1 — Armar el header de autenticación
# ══════════════════════════════════════════════════════════════
def construir_headers(token):
    """
    Retorna un dict con los headers necesarios para autenticarse.
    El servidor espera: Authorization: Token <token>
    """
    # TODO: retornar dict con "Authorization" y "Content-Type"
    # Pista: "Token " + token
    return {"Authorization":"Token " + token,
            "Content-Type": "application/json"
            }


# ══════════════════════════════════════════════════════════════
# CHALLENGE 2 — Generar un log falso
# ══════════════════════════════════════════════════════════════
def generar_log():
    """
    Genera un log aleatorio con:
        timestamp, service, severity, message
    """
    # TODO: elegir severidad con random.choice(SEVERITIES)
    # TODO: elegir template de MESSAGES[severity] con random.choice()
    # TODO: rellenar template con .format(uid=..., ms=..., n=...)
    # TODO: retornar dict con los 4 campos
    # Pista: datetime.now(timezone.utc).isoformat()
    severidad = random.choice(SEVERITIES)
    template = random.choice(MESSAGES[severidad])
    mensaje = template.format(
        n = random.randint(1,10),
        uid = random.randint(1000,9999),
        ms = random.randint(10,3000),
    )
    return {
        "timestamp" : datetime.now(timezone.utc).isoformat(),
        "service" : SERVICE_NAME,
        "severity" : severidad,
        "mensaje" : template,
    }

    

# ══════════════════════════════════════════════════════════════
# CHALLENGE 3 — Enviar UN log al servidor
# ══════════════════════════════════════════════════════════════
def enviar_log(log, headers):
    """
    Hace POST al servidor con un solo log.
    Retorna el status_code y el JSON de respuesta.
    """
    # TODO: usar requests.post(URL_SERVIDOR, json=log, headers=headers)
    # TODO: retornar (response.status_code, response.json())
    response = requests.post( URL_SERVIDOR, json= log, headers=headers)
    
    return (response.status_code, response.json())

# ══════════════════════════════════════════════════════════════
# CHALLENGE 4 — Enviar MÚLTIPLES logs de una vez
# ══════════════════════════════════════════════════════════════
def enviar_lote(cantidad, headers):
    """
    Genera una lista de `cantidad` logs y los envía todos juntos
    en un solo POST (el servidor acepta listas).
    Retorna (status_code, respuesta_json)
    """
    # TODO: generar lista de logs con list comprehension
    # TODO: hacer un solo requests.post con la lista completa
    lista_logs = [enviar_lote() for _ in range(cantidad)]
    reponse = requests.post(URL_SERVIDOR, json=lista_logs, headers= headers, timeout = 30 )
    return (reponse.status_code, reponse.json())

# ══════════════════════════════════════════════════════════════
# CHALLENGE 5 — Consultar logs del servidor
# ══════════════════════════════════════════════════════════════
def consultar_logs(headers, severity=None, service=None):
    """
    Hace GET /logs con filtros opcionales.
    Retorna la lista de logs o None si hubo error.
    """
    # TODO: armar dict params solo con los filtros que no sean None
    # TODO: usar requests.get(URL_SERVIDOR, headers=headers, params=params)
    # TODO: si status_code == 200 retornar response.json(), si no retornar None
    query = "SELECT * logs WHERE 1 = 1"
    parms = {}
    
    if severity is not None:
        parms["severity"] = severity
    if service is not None:
        parms["service"] = service

    response = requests.get(URL_SERVIDOR, headers= headers, params=parms)
  
    if response.status_code == 200:
        return response.json()
    return None


# ══════════════════════════════════════════════════════════════
# Main — corre los challenges en orden
# ══════════════════════════════════════════════════════════════
if __name__ == "__main__":

    # Challenge 1
    headers = construir_headers(TOKEN)
    print("Headers:", headers)

    # Challenge 2
    log = generar_log()
    print("Log generado:", log)

    # Challenge 3
    status, respuesta = enviar_log(log, headers)
    print(f"Envío individual → {status}: {respuesta}")

    # Challenge 4
    status, respuesta = enviar_lote(5, headers)
    print(f"Envío lote (5)  → {status}: {respuesta}")

    # Challenge 5
    logs = consultar_logs(headers, severity="ERROR")
    print(f"Logs ERROR en servidor: {len(logs) if logs else 'error'}")
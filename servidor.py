from flask import Flask, request, jsonify
import sqlite3
from datetime import datetime, timezone
import json

app = Flask(__name__)

# 1. CARGA DE TOKENS VÁLIDOS
with open("tokens.json") as f:
    VALID_TOKENS = json.load(f)

# Severidades aceptadas — cualquier otra será rechazada
VALID_SEVERITIES = {"INFO", "DEBUG", "ERROR", "WARNING", "CRITICAL"}
 
# Campos que debe tener sí o sí cada log
REQUIRED_FIELDS = ["timestamp", "service", "severity", "message"]

# 2. BASE DE DATOS SQLITE
conn   = sqlite3.connect("logs.db", check_same_thread=False)
cursor = conn.cursor()

# Crea la tabla solo si no existe — seguro de correr varias veces
cursor.execute("""
    CREATE TABLE IF NOT EXISTS logs (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp   TEXT NOT NULL,
        service     TEXT NOT NULL,
        severity    TEXT NOT NULL,
        message     TEXT NOT NULL,
        received_at TEXT NOT NULL
    )
""")
conn.commit()

# 3. HELPERS
def extraer_token(req):
    header = req.headers.get("Authorization", "")

    # El header debe empezar con "Token " (con espacio)
    if not header.startswith("Token "):
        return None
    partes = header.split(" ", 1)  # Divide en máximo 2 partes
    return partes[1] if len(partes) == 2 else None

def token_es_valido(token):
    if token is None:
        return False
    return token in VALID_TOKENS.values()


def validar_log(log):

    # Verificar que sea un diccionario
    if not isinstance(log, dict):
        return False, "Cada log debe ser un objeto JSON"

    # Verificar campos requeridos
    for campo in REQUIRED_FIELDS:
        if campo not in log or not log[campo]:
            return False, f"Campo requerido faltante o vacío: '{campo}'"

    # Verificar severidad válida
    if log["severity"].upper() not in VALID_SEVERITIES:
        return False, f"Severidad inválida: '{log['severity']}'. Válidas: {VALID_SEVERITIES}"

    # Verificar que el timestamp sea parseable como fecha ISO
    try:
        datetime.fromisoformat(log["timestamp"].replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return False, f"Timestamp inválido: '{log['timestamp']}'. Usá formato ISO 8601"

    return True, None

# 4. ENDPOINT POST /logs — Recibir y guardar logs
@app.route("/logs", methods=["POST"])
def receive_logs():
    """
    Recibe uno o varios logs en formato JSON.
    Requiere token válido en el header Authorization.
    Guarda todos los logs válidos en la base de datos.

    Body acepta:
      - Un solo log: {...}
      - Una lista de logs: [{...}, {...}, ...]

    Responde:
      201 → logs guardados (incluye cuántos y si hubo errores)
      400 → body inválido o sin logs
      401 → token ausente o inválido
    """

    # — Autenticación —
    token = extraer_token(request)
    if not token_es_valido(token):
        return jsonify({"error": "Quién sos, bro?"}), 401

    # — Parsear body —
    data = request.get_json(silent=True)  # silent=True evita excepción si no es JSON
    if data is None:
        return jsonify({"error": "El body debe ser JSON válido"}), 400

    # Normalizar: si viene un dict solo, lo convertimos a lista
    if isinstance(data, dict):
        logs_data = [data]
    elif isinstance(data, list):
        logs_data = data
    else:
        return jsonify({"error": "El body debe ser un objeto o una lista de objetos"}), 400

    if len(logs_data) == 0:
        return jsonify({"error": "La lista de logs está vacía"}), 400

    # — Validar y preparar cada log —
    logs_validos   = []
    logs_invalidos = []
    now = datetime.now(timezone.utc).isoformat()  # Timestamp de recepción (mismo para el batch)

    for i, log in enumerate(logs_data):
        es_valido, error = validar_log(log)

        if es_valido:
            logs_validos.append((
                log["timestamp"],
                log["service"],
                log["severity"].upper(),  # Normalizamos a mayúsculas
                log["message"],
                now
            ))
        else:
            # Registramos qué log falló y por qué, sin frenar todo el batch
            logs_invalidos.append({"indice": i, "error": error})

    # — Guardar en SQLite de una sola vez (eficiente para 1000+ logs) —
    if logs_validos:
        cursor.executemany("""
            INSERT INTO logs (timestamp, service, severity, message, received_at)
            VALUES (?, ?, ?, ?, ?)
        """, logs_validos)
        conn.commit()

    # — Respuesta informativa —
    respuesta = {
        "guardados": len(logs_validos),
        "rechazados": len(logs_invalidos),
    }

    # Solo incluimos detalle de errores si hubo alguno
    if logs_invalidos:
        respuesta["errores"] = logs_invalidos

    return jsonify(respuesta), 201

# 5. ENDPOINT GET /logs — Consultar logs con filtros
@app.route("/logs", methods=["GET"])
def get_logs():


    # — Autenticación —
    token = extraer_token(request)
    if not token_es_valido(token):
        return jsonify({"error": "Quién sos, bro?"}), 401

    args = request.args

    # — Construir query con filtros opcionales —
    # WHERE 1=1 permite encadenar AND sin saber cuál es el primero
    query  = "SELECT * FROM logs WHERE 1=1"
    params = []

    # Filtro por fecha del evento (generado por el cliente)
    if args.get("timestamp_start"):
        query += " AND timestamp >= ?"
        params.append(args["timestamp_start"])

    if args.get("timestamp_end"):
        query += " AND timestamp <= ?"
        params.append(args["timestamp_end"])

    # Filtro por fecha de recepción en el servidor
    if args.get("received_at_start"):
        query += " AND received_at >= ?"
        params.append(args["received_at_start"])

    if args.get("received_at_end"):
        query += " AND received_at <= ?"
        params.append(args["received_at_end"])

    # Filtro por severidad (case-insensitive)
    if args.get("severity"):
        query += " AND UPPER(severity) = UPPER(?)"
        params.append(args["severity"])

    # Ordenar del más reciente al más viejo
    query += " ORDER BY timestamp DESC"

    # — Ejecutar y formatear —
    cursor.execute(query, params)
    rows = cursor.fetchall()

    logs = [
        {
            "id":          row[0],
            "timestamp":   row[1],
            "service":     row[2],
            "severity":    row[3],
            "message":     row[4],
            "received_at": row[5]
        }
        for row in rows
    ]

    return jsonify({
        "total":   len(logs),
        "filtros": dict(args),   # Devolvemos los filtros aplicados para claridad
        "logs":    logs
    }), 200


# 6. ARRANQUE
if __name__ == "__main__":
    print(" Servidor de logging iniciado en http://localhost:5000")
    print(f" Servicios autorizados: {list(VALID_TOKENS.keys())}")
    app.run(debug=True, port=5000)

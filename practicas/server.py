"""
servidor.py — Servidor central de logging
==========================================
Corré con:
    pip install flask
    python servidor.py

Endpoints:
    POST http://localhost:5000/logs   → recibe lista de logs
    GET  http://localhost:5000/logs   → consulta logs guardados
"""

import sqlite3
from datetime import datetime, timezone
from flask import Flask, request, jsonify

app = Flask(__name__)
DB_PATH = "logs.db"

# ── Tokens válidos por servicio ──────────────────────────────
TOKENS = {
    "token_alpha": "service_alpha",
    "token_beta":  "service_beta",
}

VALID_SEVERITIES = {"INFO", "DEBUG", "ERROR", "WARNING", "CRITICAL"}
REQUIRED_FIELDS  = ["timestamp", "service", "severity", "message"]


# ── Setup base de datos ──────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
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
    conn.close()


# ── Helpers ──────────────────────────────────────────────────
def extraer_token(req):
    header = req.headers.get("Authorization", "")
    if not header.startswith("Token "):
        return None
    partes = header.split(" ", 1)
    return partes[1] if len(partes) == 2 else None


def validar_log(log):
    if not isinstance(log, dict):
        return False, "tiene que ser en formato JSON"
    for campo in REQUIRED_FIELDS:
        if campo not in log or not log[campo]:
            return False, f"campo faltante o vacio: {campo}"
    if log["severity"].upper() not in VALID_SEVERITIES:
        return False, f"severidad invalida: {log['severity']}"
    return True, None


# ── POST /logs ───────────────────────────────────────────────
@app.route("/logs", methods=["POST"])
def recibir_logs():
    # Autenticación
    token = extraer_token(request)
    if token not in TOKENS:
        return jsonify({"error": "No autorizado"}), 401

    data = request.get_json()
    if data is None:
        return jsonify({"error": "Body inválido"}), 400

    # Acepta un solo log o lista de logs
    logs = data if isinstance(data, list) else [data]

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    logs_validos   = []
    logs_rechazados = []
    now = datetime.now(timezone.utc).isoformat()

    for i, log in enumerate(logs):
        es_valido, error = validar_log(log)
        if es_valido:
            logs_validos.append((
                log["timestamp"],
                log["service"],
                log["severity"].upper(),
                log["message"],
                now
            ))
        else:
            logs_rechazados.append({"indice": i, "error": error})

    if logs_validos:
        cursor.executemany("""
            INSERT INTO logs(timestamp, service, severity, message, received_at)
            VALUES (?, ?, ?, ?, ?)
        """, logs_validos)
        conn.commit()

    conn.close()

    return jsonify({
        "guardados":   len(logs_validos),
        "rechazados":  len(logs_rechazados),
        "errores":     logs_rechazados
    }), 201


# ── GET /logs ────────────────────────────────────────────────
@app.route("/logs", methods=["GET"])
def consultar_logs():
    token = extraer_token(request)
    if token not in TOKENS:
        return jsonify({"error": "No autorizado"}), 401

    args   = request.args
    query  = "SELECT * FROM logs WHERE 1=1"
    params = []

    if args.get("severity"):
        query += " AND UPPER(severity) = UPPER(?)"
        params.append(args["severity"])

    if args.get("service"):
        query += " AND service = ?"
        params.append(args["service"])

    if args.get("timestamp_start"):
        query += " AND timestamp >= ?"
        params.append(args["timestamp_start"])

    if args.get("timestamp_end"):
        query += " AND timestamp <= ?"
        params.append(args["timestamp_end"])

    query += " ORDER BY timestamp DESC"

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(query, params).fetchall()
    conn.close()

    return jsonify([dict(r) for r in rows]), 200


# ── Main ─────────────────────────────────────────────────────
if __name__ == "__main__":
    init_db()
    print("Servidor corriendo en http://localhost:5000")
    app.run(debug=True)
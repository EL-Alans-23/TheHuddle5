"""
test_challenges.py — Tests para los 8 mini-challenges del log system
=====================================================================
Cada test corresponde a un challenge. Corré con:

    python test_challenges.py

O para ver más detalle:

    python test_challenges.py -v

IMPORTANTE: completá las funciones marcadas con TODO antes de correr los tests.
"""

import unittest
import random
import time
import json
import sqlite3
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch


# ==============================================================================
# ██████╗ ██╗      ██████╗  ██████╗ ██╗   ██╗███████╗███████╗
# ██╔══██╗██║     ██╔═══██╗██╔═══██╗██║   ██║██╔════╝██╔════╝
# ██████╔╝██║     ██║   ██║██║   ██║██║   ██║█████╗  ███████╗
# ██╔══██╗██║     ██║   ██║██║▄▄ ██║██║   ██║██╔══╝  ╚════██║
# ██████╔╝███████╗╚██████╔╝╚██████╔╝╚██████╔╝███████╗███████║
# ╚═════╝ ╚══════╝ ╚═════╝  ╚══▀▀═╝  ╚═════╝ ╚══════╝╚══════╝
#
# Pegá aquí tus implementaciones. Cada bloque tiene un TODO.
# ==============================================================================


# ──────────────────────────────────────────────────────────────
# CHALLENGE 1 — extraer_token
# ──────────────────────────────────────────────────────────────
def extraer_token(req):
    """
    Extrae el token del header Authorization.
    El header tiene formato: "Token abc123"
    Si no existe o el formato es incorrecto, retorna None.
    """
    # TODO: implementar
    # Pista: req.headers.get("Authorization", "")
    #        header.startswith("Token ")
    #        header.split(" ", 1)
    header = req.headers.get("Authorization", "")
    if not header.startswith("Token "):
        return None
    partes = header.split(" ", 1)
    return partes[1] if len(partes) == 2 else None



# ──────────────────────────────────────────────────────────────
# CHALLENGE 2 — validar_log
# ──────────────────────────────────────────────────────────────
VALID_SEVERITIES = {"INFO", "DEBUG", "ERROR", "WARNING", "CRITICAL"}
REQUIRED_FIELDS  = ["timestamp", "service", "severity", "message"]

def validar_log(log):
    """
    Valida que un log sea un dict con todos los campos requeridos
    y una severidad válida.
    Retorna: (True, None) si es válido
             (False, "mensaje de error") si no lo es
    """
    # TODO: implementar los tres chequeos:
    #   1. isinstance(log, dict)
    #   2. campos requeridos presentes y no vacíos
    #   3. severidad en VALID_SEVERITIES (case-insensitive)
    if not isinstance(log,dict):
        return False , "tiene que ser en formato JSON"
    
    for campo in REQUIRED_FIELDS:
        if campo not in log or not log[campo]:
            return False, f"campo faltante o vacio {campo}"
        
    if log["severity"].upper() not in VALID_SEVERITIES:
        return False, f"Severidad invalida"
    return True, None


# ──────────────────────────────────────────────────────────────
# CHALLENGE 3 — generate_log (client_alpha)
# ──────────────────────────────────────────────────────────────
SERVICE_NAME_ALPHA = "service_alpha"
SEVERITIES_ALPHA   = ["INFO", "INFO", "INFO", "DEBUG", "ERROR", "WARNING"]
MESSAGES_ALPHA = {
    "INFO":    ["Solicitud procesada para usuario #{uid}.", "Conexión en {ms}ms."],
    "DEBUG":   ["Query en {ms}ms para usuario #{uid}."],
    "ERROR":   ["Timeout después de {ms}ms.", "Usuario #{uid} no encontrado."],
    "WARNING": ["Reintento #{n} de conexión a Redis."],
}

def generate_log_alpha():
    """
    Genera un log falso para service_alpha.
    Elige severidad aleatoriamente (INFO más probable),
    rellena el template con valores random y retorna un dict
    con timestamp, service, severity y message.
    """
    # TODO: implementar
    # Pista: random.choice(), random.randint(), datetime.now(timezone.utc).isoformat()
    severity = random.choice(SEVERITIES_ALPHA)
    template = random.choice(MESSAGES_ALPHA[severity])
    mensaje =  template.format(
        uid = random.randint(1,1000),
        ms = random.randint(10,3000),
        n = random.randint(1,10)
    )
    return{
        "timestamp" : datetime.now(timezone.utc).isoformat(),
        "service" : SERVICE_NAME_ALPHA,
        "severity": severity,
        "message" : mensaje
    }



# ──────────────────────────────────────────────────────────────
# CHALLENGE 4 — insertar logs en SQLite
# ──────────────────────────────────────────────────────────────
def insertar_logs(cursor, conn, logs_data):
    """
    Valida y guarda una lista de logs en SQLite.
    Retorna un dict: {"guardados": N, "rechazados": M, "errores": [...]}
    Usa executemany para insertar todos los válidos de una sola vez.
    """
    # TODO: implementar
    # Pista:
    #   logs_validos = []
    #   logs_invalidos = []
    #   now = datetime.now(timezone.utc).isoformat()
    #   for i, log in enumerate(logs_data): ...
    #   cursor.executemany("INSERT INTO logs (...) VALUES (?,?,?,?,?)", logs_validos)
    #   conn.commit()
    logs_validos = []
    logs_rechazados = []
    now = datetime.now(timezone.utc).isoformat()
    for i,log in enumerate(logs_data):
        es_valido,error = validar_log(log)
        if es_valido:
            logs_validos.append(
                (log["timestamp"],log["service"],log["severity"].upper(),log["message"],now)
            )
        else:
            logs_rechazados.append(
                {"indice": i , "error": error}
            )
    if logs_validos:
            cursor.executemany("""
                INSERT INTO logs(timestamp,service,severity,message,now)
                VALUES(?,?,?,?,?)
                """,logs_validos
            )
    conn.commit()
    repuesta = {
                "guardados": len(logs_validos),
                "rechazados": len(logs_rechazados),
                "errores":logs_rechazados
        }
    return repuesta,201

# ──────────────────────────────────────────────────────────────
# CHALLENGE 5 — construir query con filtros dinámicos
# ──────────────────────────────────────────────────────────────
def construir_query(args):
    """
    Construye una query SQL con filtros opcionales.
    args es un dict con cualquier combinación de:
      timestamp_start, timestamp_end,
      received_at_start, received_at_end,
      severity
    Retorna (query_string, params_list)
    """
    # TODO: implementar
    # Pista:
    #   query = "SELECT * FROM logs WHERE 1=1"
    #   params = []
    #   if args.get("severity"): query += " AND UPPER(severity) = UPPER(?)" ...
    #   query += " ORDER BY timestamp DESC"
    query = "SELECT * FROM logs WHERE 1=1"
    parms = []

    if args.get("timestamp_start"):
        query += " AND timestamp >= ?"
        parms.append(args["timestamp_start"])
    
    if args.get("timestamp_end"):
        query += " AND timestamp <= ?"
        parms.append(args["timestamp_end"])

    if args.get("received_at_start"):
        query += " AND received_at >= ?"
        parms.append(args["received_at_start"])
    
    if args.get("received_at_end"):
        query += " AND received_at <= ?"
        parms.append(args["received_at_end"])
    
    if args.get("severity"):
        query += " AND UPPER(severity) = UPPER(?)"
        parms.append(args["severity"])
    query += " ORDER BY timestamp DESC"

    return query,parms
    
    


# ──────────────────────────────────────────────────────────────
# CHALLENGE 6 — medir throughput (client_beta)
# ──────────────────────────────────────────────────────────────
def calcular_throughput(cantidad, tiempo_segundos):
    """
    Calcula logs por segundo redondeado a entero.
    cantidad: int — número de logs enviados
    tiempo_segundos: float — tiempo que tardó el envío
    Retorna: int
    """
    # TODO: implementar (es una sola línea)
    return int(cantidad/tiempo_segundos)


# ──────────────────────────────────────────────────────────────
# CHALLENGE 7 — filtro por servicio en GET /logs
# ──────────────────────────────────────────────────────────────
def construir_query_con_service(args):
    """
    Igual que construir_query() pero además soporta el filtro
    opcional ?service=service_alpha
    """
    # TODO: copiar tu implementación de construir_query()
    #       y agregar el bloque para "service"
    # Pista: AND service = ? (sin UPPER, es case-sensitive)
    query = "SELECT * FROM logs WHERE 1=1"
    parms = []

    if args.get("timestamp_start"):
        query += " AND timestamp >= ?"
        parms.append(args["timestamp_start"])
    
    if args.get("timestamp_end"):
        query += " AND timestamp <= ?"
        parms.append(args["timestamp_end"])

    if args.get("received_at_start"):
        query += " AND received_at >= ?"
        parms.append(args["received_at_start"])
    
    if args.get("received_at_end"):
        query += " AND received_at <= ?"
        parms.append(args["received_at_end"])
    
    if args.get("severity"):
        query += " AND UPPER(severity) >= UPPER(?)"
        parms.append(args["severity"])
    
    if args.get("service"):
        query += " AND service = ?"
        parms.append(args["service"])
    query += " ORDER BY timestamp DESC"
    return query,parms


# ──────────────────────────────────────────────────────────────
# CHALLENGE 8 — generate_log con pesos (client_delta)
# ──────────────────────────────────────────────────────────────
SEVERITIES_DELTA = ["INFO", "DEBUG", "WARNING", "ERROR", "CRITICAL"]
WEIGHTS_DELTA    = [60, 20, 10, 7, 3]   # INFO=60%, CRITICAL=3%
SERVICE_NAME_DELTA = "service_delta"
MESSAGES_DELTA = {
    "INFO":     ["Pago #{n} procesado en {ms}ms.", "Transacción #{n} aprobada."],
    "DEBUG":    ["Verificando tarjeta para pago #{n}.", "Antifraude: score={ms} para tx #{n}."],
    "WARNING":  ["Reintento #{n} en gateway de pagos.", "Latencia alta: {ms}ms en pago #{n}."],
    "ERROR":    ["Pago #{n} rechazado por el banco.", "Timeout en gateway tras {ms}ms."],
    "CRITICAL": ["Fallo crítico en procesador de pagos — #{n} transacciones perdidas."],
}

def generate_log_delta(index):
    """
    Genera un log de service_delta usando pesos para la severidad.
    INFO debe salir ~60% de las veces, CRITICAL ~3%.
    Retorna un dict con timestamp, service, severity y message.
    """
    # TODO: implementar
    # Pista: random.choices(SEVERITIES_DELTA, weights=WEIGHTS_DELTA, k=1)[0]
    pass


# ==============================================================================
# TESTS
# Cada clase TestChallengeN testea el challenge correspondiente.
# ==============================================================================

class TestChallenge1ExtraerToken(unittest.TestCase):
    """Challenge 1 — extraer_token()"""

    def _mock_req(self, header_value):
        req = MagicMock()
        req.headers.get = lambda key, default="": header_value if key == "Authorization" else default
        return req

    def test_token_valido(self):
        req = self._mock_req("Token abc123")
        self.assertEqual(extraer_token(req), "abc123")

    def test_token_otro_valor(self):
        req = self._mock_req("Token xyz999")
        self.assertEqual(extraer_token(req), "xyz999")

    def test_sin_header(self):
        req = self._mock_req("")
        self.assertIsNone(extraer_token(req))

    def test_formato_incorrecto_bearer(self):
        req = self._mock_req("Bearer abc123")
        self.assertIsNone(extraer_token(req))

    def test_formato_incorrecto_sin_espacio(self):
        req = self._mock_req("Tokenabc123")
        self.assertIsNone(extraer_token(req))

    def test_solo_palabra_token(self):
        req = self._mock_req("Token")
        self.assertIsNone(extraer_token(req))


class TestChallenge2ValidarLog(unittest.TestCase):
    """Challenge 2 — validar_log()"""

    def _log_valido(self):
        return {
            "timestamp": "2025-01-01T12:00:00+00:00",
            "service":   "service_alpha",
            "severity":  "INFO",
            "message":   "Todo bien."
        }

    def test_log_valido(self):
        ok, err = validar_log(self._log_valido())
        self.assertTrue(ok)
        self.assertIsNone(err)

    def test_no_es_dict(self):
        ok, err = validar_log("esto no es un log")
        self.assertFalse(ok)
        self.assertIsNotNone(err)

    def test_campo_faltante_message(self):
        log = self._log_valido()
        del log["message"]
        ok, err = validar_log(log)
        self.assertFalse(ok)

    def test_campo_vacio(self):
        log = self._log_valido()
        log["service"] = ""
        ok, err = validar_log(log)
        self.assertFalse(ok)

    def test_severidad_invalida(self):
        log = self._log_valido()
        log["severity"] = "MEGA_ERROR"
        ok, err = validar_log(log)
        self.assertFalse(ok)

    def test_severidad_case_insensitive(self):
        log = self._log_valido()
        log["severity"] = "error"
        ok, err = validar_log(log)
        self.assertTrue(ok)

    def test_todas_las_severidades_validas(self):
        for sev in ["INFO", "DEBUG", "ERROR", "WARNING", "CRITICAL"]:
            log = self._log_valido()
            log["severity"] = sev
            ok, _ = validar_log(log)
            self.assertTrue(ok, f"Falló con severidad: {sev}")


class TestChallenge3GenerateLogAlpha(unittest.TestCase):
    """Challenge 3 — generate_log_alpha()"""

    def test_retorna_dict(self):
        log = generate_log_alpha()
        self.assertIsInstance(log, dict)

    def test_tiene_todos_los_campos(self):
        log = generate_log_alpha()
        for campo in ["timestamp", "service", "severity", "message"]:
            self.assertIn(campo, log, f"Falta el campo: {campo}")

    def test_service_correcto(self):
        log = generate_log_alpha()
        self.assertEqual(log["service"], SERVICE_NAME_ALPHA)

    def test_severidad_valida(self):
        for _ in range(20):
            log = generate_log_alpha()
            self.assertIn(log["severity"], VALID_SEVERITIES)

    def test_timestamp_es_iso(self):
        log = generate_log_alpha()
        try:
            datetime.fromisoformat(log["timestamp"].replace("Z", "+00:00"))
        except ValueError:
            self.fail(f"Timestamp no es ISO válido: {log['timestamp']}")

    def test_message_no_tiene_placeholders_sin_rellenar(self):
        for _ in range(10):
            log = generate_log_alpha()
            self.assertNotIn("{uid}", log["message"])
            self.assertNotIn("{ms}",  log["message"])
            self.assertNotIn("{n}",   log["message"])


class TestChallenge4InsertarLogs(unittest.TestCase):
    """Challenge 4 — insertar_logs()"""

    def setUp(self):
        self.conn   = sqlite3.connect(":memory:")
        self.cursor = self.conn.cursor()
        self.cursor.execute("""
            CREATE TABLE logs (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp   TEXT NOT NULL,
                service     TEXT NOT NULL,
                severity    TEXT NOT NULL,
                message     TEXT NOT NULL,
                received_at TEXT NOT NULL
            )
        """)
        self.conn.commit()

    def _log(self, **kwargs):
        base = {
            "timestamp": "2025-01-01T12:00:00+00:00",
            "service":   "service_alpha",
            "severity":  "INFO",
            "message":   "Test log."
        }
        base.update(kwargs)
        return base

    def test_inserta_un_log(self):
        result = insertar_logs(self.cursor, self.conn, [self._log()])
        self.assertEqual(result["guardados"], 1)
        self.assertEqual(result["rechazados"], 0)

    def test_inserta_multiples_logs(self):
        logs = [self._log(message=f"Log {i}.") for i in range(10)]
        result = insertar_logs(self.cursor, self.conn, logs)
        self.assertEqual(result["guardados"], 10)

    def test_rechaza_log_invalido(self):
        logs = [self._log(), {"esto": "es invalido"}]
        result = insertar_logs(self.cursor, self.conn, logs)
        self.assertEqual(result["guardados"], 1)
        self.assertEqual(result["rechazados"], 1)

    def test_guarda_en_db(self):
        insertar_logs(self.cursor, self.conn, [self._log(message="Persistido.")])
        self.cursor.execute("SELECT message FROM logs")
        rows = self.cursor.fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], "Persistido.")

    def test_severity_normalizada_a_mayusculas(self):
        insertar_logs(self.cursor, self.conn, [self._log(severity="error")])
        self.cursor.execute("SELECT severity FROM logs")
        row = self.cursor.fetchone()
        self.assertEqual(row[0], "ERROR")

    def test_1000_logs(self):
        logs = [self._log(message=f"Log {i}.") for i in range(1000)]
        result = insertar_logs(self.cursor, self.conn, logs)
        self.assertEqual(result["guardados"], 1000)


class TestChallenge5ConstruirQuery(unittest.TestCase):
    """Challenge 5 — construir_query()"""

    def test_sin_filtros(self):
        query, params = construir_query({})
        self.assertIn("SELECT * FROM logs", query)
        self.assertEqual(params, [])

    def test_filtro_severity(self):
        query, params = construir_query({"severity": "ERROR"})
        self.assertIn("severity", query.lower())
        self.assertIn("ERROR", params)

    def test_filtro_timestamp_start(self):
        args = {"timestamp_start": "2025-01-01T00:00:00Z"}
        query, params = construir_query(args)
        self.assertIn("timestamp", query)
        self.assertIn("2025-01-01T00:00:00Z", params)

    def test_filtro_timestamp_end(self):
        args = {"timestamp_end": "2025-12-31T23:59:59Z"}
        query, params = construir_query(args)
        self.assertIn("2025-12-31T23:59:59Z", params)

    def test_multiples_filtros(self):
        args = {
            "severity":        "WARNING",
            "timestamp_start": "2025-01-01T00:00:00Z",
            "timestamp_end":   "2025-06-01T00:00:00Z",
        }
        query, params = construir_query(args)
        self.assertEqual(len(params), 3)

    def test_ordena_descendente(self):
        query, _ = construir_query({})
        self.assertIn("ORDER BY timestamp DESC", query)

    def test_filtros_no_presentes_no_agregan_params(self):
        query, params = construir_query({"severity": "INFO"})
        self.assertEqual(len(params), 1)


class TestChallenge6Throughput(unittest.TestCase):
    """Challenge 6 — calcular_throughput()"""

    def test_throughput_basico(self):
        resultado = calcular_throughput(1000, 2.0)
        self.assertEqual(resultado, 500)

    def test_throughput_redondeo(self):
        resultado = calcular_throughput(1000, 3.0)
        self.assertIsInstance(resultado, int)

    def test_throughput_rapido(self):
        resultado = calcular_throughput(1000, 0.5)
        self.assertEqual(resultado, 2000)

    def test_throughput_lento(self):
        resultado = calcular_throughput(100, 10.0)
        self.assertEqual(resultado, 10)


class TestChallenge7FiltroService(unittest.TestCase):
    """Challenge 7 — construir_query_con_service()"""

    def test_sin_filtros(self):
        query, params = construir_query_con_service({})
        self.assertIn("SELECT * FROM logs", query)
        self.assertEqual(params, [])

    def test_filtro_service(self):
        query, params = construir_query_con_service({"service": "service_alpha"})
        self.assertIn("service", query.lower())
        self.assertIn("service_alpha", params)

    def test_service_y_severity(self):
        args = {"service": "service_gamma", "severity": "ERROR"}
        query, params = construir_query_con_service(args)
        self.assertIn("service_gamma", params)
        self.assertIn("ERROR", params)
        self.assertEqual(len(params), 2)

    def test_sin_service_no_filtra(self):
        query, params = construir_query_con_service({"severity": "INFO"})
        self.assertNotIn("service_alpha", params)
        self.assertEqual(len(params), 1)

    def test_sigue_ordenando_descendente(self):
        query, _ = construir_query_con_service({})
        self.assertIn("ORDER BY timestamp DESC", query)


class TestChallenge8GenerateLogDelta(unittest.TestCase):
    """Challenge 8 — generate_log_delta() con pesos"""

    def test_retorna_dict(self):
        log = generate_log_delta(1)
        self.assertIsInstance(log, dict)

    def test_tiene_todos_los_campos(self):
        log = generate_log_delta(1)
        for campo in ["timestamp", "service", "severity", "message"]:
            self.assertIn(campo, log)

    def test_service_correcto(self):
        log = generate_log_delta(1)
        self.assertEqual(log["service"], SERVICE_NAME_DELTA)

    def test_severidad_valida(self):
        for i in range(20):
            log = generate_log_delta(i)
            self.assertIn(log["severity"], VALID_SEVERITIES)

    def test_placeholders_rellenos(self):
        for i in range(10):
            log = generate_log_delta(i)
            self.assertNotIn("{n}",  log["message"])
            self.assertNotIn("{ms}", log["message"])

    def test_distribucion_de_pesos(self):
        """
        Genera 1000 logs y verifica que INFO salga más que CRITICAL.
        No testea proporciones exactas, solo que los pesos tienen efecto.
        """
        conteo = {s: 0 for s in SEVERITIES_DELTA}
        for i in range(1000):
            log = generate_log_delta(i)
            conteo[log["severity"]] += 1
        self.assertGreater(conteo["INFO"], conteo["CRITICAL"] * 5,
            "INFO debería salir mucho más que CRITICAL por el peso 60 vs 3")


# ==============================================================================
# RUNNER
# ==============================================================================

if __name__ == "__main__":
    unittest.main(verbosity=2)
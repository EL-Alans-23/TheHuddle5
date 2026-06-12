#  Log System — Sistema de Logging Distribuido

Sistema centralizado de recolección y consulta de logs, construido con **Python + Flask + SQLite**.  
Múltiples servicios simulados envían logs al servidor central con autenticación por token.

---

##  Estructura del proyecto

```
log-system/
├── servidor.py       # Servidor Flask — API REST central
├── client_alpha.py   # Servicio simulado básico (5 logs)
├── client_beta.py    # Servicio simulado de stress test (1000 logs)
├── tokens.json       # Tokens de autenticación por servicio
├── logs.db           # Base de datos SQLite (se crea automáticamente)
├── .gitignore
└── README.md
```

---

## ⚙️ Requisitos

- Python 3.8 o superior

### Instalación de dependencias

```bash
pip install flask requests
```

---

## 🚀 Cómo usar

### 1. Iniciar el servidor

```bash
python servidor.py
```

El servidor se levanta en `http://localhost:5000`.  
La base de datos `logs.db` se crea automáticamente al primer arranque.

---

### 2. Enviar logs desde los clientes

```bash
# Servicio básico — 5 logs
python client_alpha.py

# Stress test — 1000 logs de una sola vez
python client_beta.py
```
---
## Autenticación

Cada servicio se identifica con un token definido en `tokens.json`:

```json
{
    "service_alpha": "abc123",
    "service_beta":  "def456",
}
```

Los clientes envían su token en el header HTTP:

```
Authorization: Token abc123
```

Si el token no es válido, el servidor responde:

```json
{ "error": "Quién sos, bro?" }
```
Con código **401 Unauthorized**.

---

## Endpoints de la API
### `POST /logs`
Recibe uno o más logs y los guarda en la base de datos.
**Header requerido:**
```
Authorization: Token <tu_token>
```
**Body (JSON) — un solo log:**
```json
{
    "timestamp": "2025-01-01T12:00:00+00:00",
    "service":   "service_alpha",
    "severity":  "ERROR",
    "message":   "Timeout inesperado."
}
```
**Body (JSON) — varios logs a la vez:**
```json
[
    { "timestamp": "2025-01-01T12:00:00+00:00", "service": "service_alpha", "severity": "ERROR",   "message": "Timeout."       },
    { "timestamp": "2025-01-01T12:00:01+00:00", "service": "service_alpha", "severity": "INFO",    "message": "Reconectado."   },
    { "timestamp": "2025-01-01T12:00:02+00:00", "service": "service_alpha", "severity": "WARNING", "message": "CPU al 90%."    }
]
```

**Respuesta exitosa (`201`):**
```json
{
    "guardados":  3,
    "rechazados": 0
}
```

**Si algunos logs son inválidos (`201` igual, con detalle):**
```json
{
    "guardados":  2,
    "rechazados": 1,
    "errores": [
        { "indice": 2, "error": "Severidad inválida: 'MEGA_ERROR'" }
    ]
}
```
---
### `GET /logs`

Consulta los logs almacenados con filtros opcionales.

**Header requerido:**
```
Authorization: Token <tu_token>
```

**Filtros disponibles (query params):**

| Parámetro           | Descripción                                      |
|---------------------|--------------------------------------------------|
| `severity`          | Nivel exacto: `INFO`, `DEBUG`, `ERROR`, `WARNING`, `CRITICAL` |
| `timestamp_start`   | Logs generados desde esta fecha (ISO 8601)       |
| `timestamp_end`     | Logs generados hasta esta fecha (ISO 8601)       |
| `received_at_start` | Logs recibidos por el servidor desde esta fecha  |
| `received_at_end`   | Logs recibidos por el servidor hasta esta fecha  |

**Ejemplos:**

```
# Todos los logs
GET /logs

# Solo errores
GET /logs?severity=ERROR

# Logs de una franja horaria
GET /logs?timestamp_start=2025-01-01T00:00:00Z&timestamp_end=2025-01-01T23:59:59Z

# Errores recibidos hoy
GET /logs?severity=ERROR&received_at_start=2025-06-04T00:00:00Z
```

**Respuesta (`200`):**
```json
{
    "total": 2,
    "filtros": { "severity": "ERROR" },
    "logs": [
        {
            "id":          1,
            "timestamp":   "2025-01-01T12:00:00+00:00",
            "service":     "service_alpha",
            "severity":    "ERROR",
            "message":     "Timeout inesperado.",
            "received_at": "2025-01-01T12:00:01+00:00"
        }
    ]
}
```

---

## 🧪 Pruebas rápidas con curl

```bash
# ── POST: Enviar un log manual ────────────────────────────────
curl -X POST http://localhost:5000/logs \
  -H "Content-Type: application/json" \
  -H "Authorization: Token abc123" \
  -d '{"timestamp":"2025-01-01T10:00:00Z","service":"service_alpha","severity":"INFO","message":"Prueba manual."}'

# ── POST: Enviar varios logs a la vez ─────────────────────────
curl -X POST http://localhost:5000/logs \
  -H "Content-Type: application/json" \
  -H "Authorization: Token abc123" \
  -d '[{"timestamp":"2025-01-01T10:00:00Z","service":"service_alpha","severity":"INFO","message":"Log 1."},{"timestamp":"2025-01-01T10:00:01Z","service":"service_alpha","severity":"ERROR","message":"Log 2."}]'

# ── GET: Todos los logs ────────────────────────────────────────
curl http://localhost:5000/logs \
  -H "Authorization: Token abc123"

# ── GET: Solo errores ─────────────────────────────────────────
curl "http://localhost:5000/logs?severity=ERROR" \
  -H "Authorization: Token abc123"

# ── GET: Filtro por fecha ──────────────────────────────────────
curl "http://localhost:5000/logs?timestamp_start=2025-01-01T00:00:00Z&timestamp_end=2025-12-31T23:59:59Z" \
  -H "Authorization: Token abc123"

# ── POST: Token inválido (debe dar 401) ───────────────────────
curl -X POST http://localhost:5000/logs \
  -H "Content-Type: application/json" \
  -H "Authorization: Token TOKEN_FALSO" \
  -d '{"timestamp":"2025-01-01T10:00:00Z","service":"hacker","severity":"INFO","message":"No soy sospechoso."}'
```

---

## 🗃️ Estructura de la base de datos

Tabla `logs` en `logs.db`:

| Campo        | Tipo    | Descripción                                        |
|--------------|---------|----------------------------------------------------|
| `id`         | INTEGER | Clave primaria autoincremental                     |
| `timestamp`  | TEXT    | Fecha del evento — generada por el cliente (ISO 8601) |
| `service`    | TEXT    | Nombre del servicio que originó el log             |
| `severity`   | TEXT    | Nivel: `INFO`, `DEBUG`, `ERROR`, `WARNING`, `CRITICAL` |
| `message`    | TEXT    | Descripción del evento                             |
| `received_at`| TEXT    | Fecha en que el servidor recibió el log (ISO 8601) |

---

## ✅ Checklist del challenge

- [x] Múltiples servicios simulados generando logs (alpha, beta, gamma)
- [x] Logs enviados en JSON con `POST /logs`
- [x] Logs guardados correctamente en base de datos SQLite
- [x] Endpoint `GET /logs` con filtros funcionales (timestamp, received_at, severity)
- [x] Tokens únicos por servicio y verificación en el servidor
- [x] Respuestas HTTP claras: 201, 200, 400, 401
- [x] Código comentado para lectura futura
- [x] Validación de campos requeridos y severidades válidas
- [x] Soporte para 1000+ logs sin errores (`executemany`)
- [x] Respuesta informa cuántos logs se guardaron y cuántos se rechazaron

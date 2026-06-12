# Enviar un log al servidor
# En este ejercicio, debes completar la función enviar_log que envía un log al 
# servidor central utilizando la biblioteca requests.
# para saber el endpoint de destino verirficar la documentacion de la 
# API https://live-coding-server.onrender.com
import requests

token = 'token_super_secreto_123'

url = 'https://live-coding-server.onrender.com/logs?severity=INFO'

log = {
    "timestamp": "2024-08-27T12:00:00",
    "service_name": "ServicioEjemplo",
    "severity": "WARNING",
    "message": "Alerta de sistema"
}

def enviar_log(log, url, token):
    # 1. Configurar los headers con el token de autorización
    headers = {
        'Authorization': token,
        'Content-Type' : 'application/json'
    }
    # 2. Enviar una solicitud POST al servidor con el log
    enviar = requests.post(url, json=log, headers = headers)
    # 3. Verificar si la solicitud fue exitosa (código de estado 201)
    if enviar.status_code == 201:
        return True
    else:
        return False
        # 4. Retornar True si fue exitoso, False si no

# utiliza tu funcion para enviar tu los al servicio de logs
enviar_log(log,url,token)
print ('logs enviados completamente')
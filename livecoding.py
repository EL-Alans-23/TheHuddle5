import requests


# Vas a consumir la API de
# Rick and Morty API

# Obtener personajes desde la API
# Filtrar datos relevantes
# Generar logs según ciertas condiciones

BASE_URL = "https://rickandmortyapi.com/api/character"

def enviar_log(log):

    print("LOG ENVIADO:", log)


def procesar_personajes():
    # 1. Hacer GET a la API
    response = requests.get(BASE_URL)
    print (response)
    # respuesta = response.json()
    # if response.status_code == 200:
    #     for personajes in respuesta:
    #         if personajes == "Dead":
    #             log = {
    #                 'severity' : "WARNING"
    #             }
    #             return log
    #         if personajes == "unknow":
    #             log = {
    #                 'severity' : "INFO"
    #             }
    #             return log
    #         if personajes == "Alive":
    #             log = None
    #             return log
    #         enviar_log(log)
    # 2. Verificar status code 200
    # 3. Recorrer los personajes
    # 4. Generar logs según condiciones:
      
    #    - Si el personaje está "Dead" → log WARNING
    #    - Si está "unknown" → log INFO
    #    - Si es "Alive" → no log
    # 5. Enviar cada log con enviar_log()
    


if __name__ == "__main__":
    procesar_personajes()
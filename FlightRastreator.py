import os
import json
import requests
from datetime import date, datetime, timedelta

# Lee la clave desde GitHub Secrets (no pongas tu clave real aquí si el repo es público)
API_KEY = os.environ.get("SERPAPI_KEY", "PON_AQUI_TU_API_KEY_SI_PRUEBAS_EN_LOCAL")

DESTINOS_JAPON = "HND,NRT,KIX,OKA,FUK,NGO,CTS"
NOMBRES_AEROPUERTOS = {
    "HND": "Tokio (Haneda)",
    "NRT": "Tokio (Narita)",
    "KIX": "Osaka (Kansai)",
    "OKA": "Okinawa (Naha)",
    "FUK": "Fukuoka",
    "NGO": "Nagoya",
    "CTS": "Sapporo",
}

ARCHIVO_HISTORICO = "historico.json"
ARCHIVO_HTML = "index.html"


def buscar_japon_flexible(origen, año, meses, duracion_dias, pasos=10):
    url = "https://serpapi.com/search"
    resultados = []

    fecha_actual = date(año, min(meses), 1)
    while fecha_actual.month <= max(meses) and fecha_actual.year == año:
        if fecha_actual.month in meses:
            fecha_vuelta = fecha_actual + timedelta(days=duracion_dias)

            params = {
                "engine": "google_flights",
                "api_key": API_KEY,
                "departure_id": origen,
                "arrival_id": DESTINOS_JAPON,
                "outbound_date": fecha_actual.isoformat(),
                "return_date": fecha_vuelta.isoformat(),
                "currency": "EUR",
                "hl": "es",
                "sort_by": 2,
            }

            res = requests.get(url, params=params)
            if res.status_code == 200:
                data = res.json()
                mejores = data.get("best_flights", []) or data.get("other_flights", [])
                if mejores:
                    top = mejores[0]
                    aeropuerto_llegada = top["flights"][-1]["arrival_airport"]["id"]
                    aerolinea = top["flights"][0].get("airline", "Desconocida")
                    precio = top.get("price")

                    resultados.append({
                        "ida": fecha_actual.isoformat(),
                        "vuelta": fecha_vuelta.isoformat(),
                        "destino": aeropuerto_llegada,
                        "precio": precio,
                        "aerolinea": aerolinea,
                    })
            else:
                print(f"Error en {fecha_actual}: {res.status_code}")

        fecha_actual += timedelta(days=pasos)

    resultados.sort(key=lambda x: x["precio"])
    return resultados


def cargar_historico():
    if os.path.exists(ARCHIVO_HISTORICO):
        with open(ARCHIVO_HISTORICO, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

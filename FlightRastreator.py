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


def guardar_historico(historico):
    with open(ARCHIVO_HISTORICO, "w", encoding="utf-8") as f:
        json.dump(historico, f, indent=2, ensure_ascii=False)


def generar_html(resultados, historico, ultima_actualizacion):
    filas_html = ""
    for r in resultados:
        clave = f"{r['ida']}_{r['vuelta']}"
        registros = historico.get(clave, [])
        precio_actual = r["precio"]

        # Comparación con la lectura anterior
        badge = '<span class="badge igual">Nuevo</span>'
        if len(registros) >= 2:
            precio_anterior = registros[-2]["precio"]
            diff = precio_actual - precio_anterior
            if diff < 0:
                badge = f'<span class="badge bajada">▼ {abs(diff)} €</span>'
            elif diff > 0:
                badge = f'<span class="badge subida">▲ +{diff} €</span>'
            else:
                badge = '<span class="badge igual">= Sin cambios</span>'

        ciudad = NOMBRES_AEROPUERTOS.get(r["destino"], r["destino"])
        min_historico = min((reg["precio"] for reg in registros), default=precio_actual)

        filas_html += f"""
        <div class="card">
            <div class="card-header">
                <span class="destino">{ciudad} ({r['destino']})</span>
                <span class="precio">{precio_actual} €</span>
            </div>
            <div class="card-body">
                <div class="fechas">📅 {r['ida']} → {r['vuelta']}</div>
                <div class="meta">
                    <span>✈️ {r['aerolinea']}</span>
                    {badge}
                </div>
                <div class="minimo">Mínimo registrado: {min_historico} €</div>
            </div>
        </div>
        """

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Rastreador Vuelos Japón</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: #0f172a;
            color: #f8fafc;
            margin: 0;
            padding: 16px;
        }}
        .container {{
            max-width: 500px;
            margin: 0 auto;
        }}
        h1 {{
            font-size: 1.4rem;
            margin-bottom: 4px;
            text-align: center;
        }}
        .subtitle {{
            text-align: center;
            color: #94a3b8;
            font-size: 0.85rem;
            margin-bottom: 20px;
        }}
        .card {{
            background: #1e293b;
            border-radius: 12px;
            padding: 14px 16px;
            margin-bottom: 12px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.2);
        }}
        .card-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 8px;
        }}
        .destino {{
            font-weight: 700;
            font-size: 1.05rem;
            color: #38bdf8;
        }}
        .precio {{
            font-weight: 800;
            font-size: 1.25rem;
            color: #f8fafc;
        }}
        .fechas {{
            font-size: 0.9rem;
            color: #cbd5e1;
            margin-bottom: 8px;
        }}
        .meta {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 0.85rem;
            color: #94a3b8;
        }}
        .minimo {{
            margin-top: 8px;
            font-size: 0.78rem;
            color: #64748b;
            border-top: 1px solid #334155;
            padding-top: 6px;
        }}
        .badge {{
            padding: 3px 8px;
            border-radius: 999px;
            font-weight: 600;
            font-size: 0.78rem;
        }}
        .bajada {{ background: #064e3b; color: #34d399; }}
        .subida {{ background: #7f1d1d; color: #f87171; }}
        .igual  {{ background: #334155; color: #cbd5e1; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🇯🇵 Vuelos a Japón (21 días)</h1>
        <div class="subtitle">Abril - Mayo 2027 desde BCN · Actualizado: {ultima_actualizacion}</div>
        {filas_html}
    </div>
</body>
</html>
"""
    with open(ARCHIVO_HTML, "w", encoding="utf-8") as f:
        f.write(html)


if __name__ == "__main__":
    print("Buscando el vuelo más barato a Japón (21 días en abril/mayo)...")
    gangas = buscar_japon_flexible(origen="BCN", año=2027, meses=[4, 5], duracion_dias=21, pasos=10)

    hoy = datetime.now().strftime("%d/%m/%Y %H:%M")
    historico = cargar_historico()

    for g in gangas:
        clave = f"{g['ida']}_{g['vuelta']}"
        if clave not in historico:
            historico[clave] = []
        historico[clave].append({
            "fecha_consulta": date.today().isoformat(),
            "precio": g["precio"],
            "destino": g["destino"],
            "aerolinea": g["aerolinea"],
        })

    guardar_historico(historico)
    generar_html(gangas, historico, hoy)
    print(f"Listo. Generado {ARCHIVO_HTML} y actualizado {ARCHIVO_HISTORICO}.")

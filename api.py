from flask import Flask, request, jsonify
import swisseph as swe
from datetime import datetime

app = Flask(__name__)

# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def signo_from_grau(grau):
    signos = [
        "Áries", "Touro", "Gêmeos", "Câncer",
        "Leão", "Virgem", "Libra", "Escorpião",
        "Sagitário", "Capricórnio", "Aquário", "Peixes"
    ]
    return signos[int(grau // 30)]


def calcular_aspectos(planetas_dict):
    aspectos_principais = {
        "conjunção": 0,
        "oposição": 180,
        "trígono": 120,
        "quadratura": 90,
        "sextil": 60
    }

    orbes = {
        "conjunção": 8,
        "oposição": 8,
        "trígono": 8,
        "quadratura": 8,
        "sextil": 6
    }

    nomes = list(planetas_dict.keys())
    resultado = []

    for i in range(len(nomes)):
        for j in range(i + 1, len(nomes)):
            p1, p2 = nomes[i], nomes[j]
            g1 = planetas_dict[p1]["grau"]
            g2 = planetas_dict[p2]["grau"]

            diff = abs(g1 - g2)
            diff = min(diff, 360 - diff)

            for asp, alvo in aspectos_principais.items():
                if abs(diff - alvo) <= orbes[asp]:
                    resultado.append({
                        "planeta1": p1,
                        "planeta2": p2,
                        "tipo": asp,
                        "orb": round(abs(diff - alvo), 2)
                    })

    return resultado


# ============================================================
# HEALTHCHECK (evita erro no Render)
# ============================================================

@app.route("/", methods=["GET"])
def health():
    return {"status": "ok"}, 200


# ============================================================
# ENDPOINT PRINCIPAL
# ============================================================

@app.route("/mapa", methods=["POST"])
def mapa():
    try:
        body = request.get_json()

        data = body.get("data")
        hora = body.get("hora")
        lat = body.get("latitude")
        lon = body.get("longitude")

        if not data or not hora or lat is None or lon is None:
            return jsonify({
                "erro": "Envie data, hora, latitude e longitude."
            }), 400

        try:
            dt = datetime.strptime(f"{data} {hora}", "%Y-%m-%d %H:%M")
        except ValueError:
            return jsonify({
                "erro": "Formato inválido. Use data YYYY-MM-DD e hora HH:MM."
            }), 400

        jd = swe.julday(
            dt.year, dt.month, dt.day,
            dt.hour + dt.minute / 60
        )

        planetas_lista = {
            "Sol": swe.SUN,
            "Lua": swe.MOON,
            "Mercúrio": swe.MERCURY,
            "Vênus": swe.VENUS,
            "Marte": swe.MARS,
            "Júpiter": swe.JUPITER,
            "Saturno": swe.SATURN,
            "Urano": swe.URANUS,
            "Netuno": swe.NEPTUNE,
            "Plutão": swe.PLUTO
        }

        casas_raw, asc_mc = swe.houses(jd, lat, lon)

        planetas = {}
        for nome, planeta in planetas_lista.items():
            pos, _ = swe.calc_ut(jd, planeta)
            grau = pos[0]

            planetas[nome] = {
                "signo": signo_from_grau(grau),
                "grau": round(grau, 2),
                "casa": sum(grau >= h for h in casas_raw) or 12,
                "retrógrado": pos[3] < 0
            }

        casas = {}
        for i in range(12):
            grau = casas_raw[i]
            casas[str(i + 1)] = {
                "grau": round(grau, 2),
                "signo": signo_from_grau(grau)
            }

        aspectos = calcular_aspectos(planetas)

        return jsonify({
            "planetas": planetas,
            "casas": casas,
            "aspectos": aspectos
        })

    except Exception as e:
        return jsonify({
            "erro": "Erro interno no servidor",
            "detalhe": str(e)
        }), 500


# ============================================================
# EXECUÇÃO LOCAL
# ============================================================

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

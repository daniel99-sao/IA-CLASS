"""API de recolección de datos de control de buses (Flask + SQLite).

Ejecutar:  python servidor.py
Panel:     http://127.0.0.1:5000/
"""
import csv
import hmac
import io
from datetime import datetime, timezone

from flask import Flask, Response, jsonify, request

import config
import db

PAGINA = """<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Telemetría de buses</title>
<style>
body{font-family:system-ui,sans-serif;margin:1.5rem;background:#f6f7f9;color:#1c1f24}
.tabla{overflow-x:auto}
table{border-collapse:collapse;width:100%;background:#fff}
th,td{padding:.45rem .7rem;border-bottom:1px solid #e3e6ea;text-align:right;font-size:.9rem;white-space:nowrap}
th:first-child,td:first-child{text-align:left}
th{background:#eef0f3}
td.alerta{background:#ffe5e5;color:#a40000;font-weight:600}
h1{font-size:1.3rem} h2{font-size:1.05rem;margin-top:2rem}
.estado{color:#667;font-size:.85rem}
</style></head><body>
<h1>Telemetría de buses</h1>
<p class="estado" id="estado">Cargando…</p>
<div class="tabla"><table id="buses"><thead></thead><tbody></tbody></table></div>
<h2>Últimas alertas</h2>
<div class="tabla"><table id="alertas"><thead><tr>
<th>Hora (UTC)</th><th>Bus</th><th>Variable</th><th>Valor</th><th>Tipo</th><th>Umbral</th>
</tr></thead><tbody></tbody></table></div>
<script>
let VARS = {};
const hora = t => t.replace("T", " ").slice(0, 19);
function celda(tr, texto, clase) {
  const td = document.createElement("td");
  td.textContent = texto;
  if (clase) td.className = clase;
  tr.appendChild(td);
}
async function pedir(url) { const r = await fetch(url); return r.json(); }
async function actualizar() {
  try {
    if (!Object.keys(VARS).length) {
      VARS = await pedir("/api/variables");
      const tr = document.createElement("tr");
      ["Bus", "Ruta", "Hora (UTC)"].concat(Object.values(VARS).map(v => v.nombre + " (" + v.unidad + ")"))
        .forEach(t => { const th = document.createElement("th"); th.textContent = t; tr.appendChild(th); });
      document.querySelector("#buses thead").appendChild(tr);
    }
    const buses = await pedir("/api/buses");
    const cuerpo = document.querySelector("#buses tbody");
    cuerpo.replaceChildren();
    buses.forEach(b => {
      const tr = document.createElement("tr");
      celda(tr, b.bus_id); celda(tr, b.ruta || "-"); celda(tr, hora(b.ts));
      Object.keys(VARS).forEach(k => celda(tr, b[k] === null ? "-" : b[k], b.en_alerta.includes(k) ? "alerta" : ""));
      cuerpo.appendChild(tr);
    });
    const alertas = await pedir("/api/alertas?limite=15");
    const ca = document.querySelector("#alertas tbody");
    ca.replaceChildren();
    alertas.forEach(a => {
      const tr = document.createElement("tr");
      celda(tr, hora(a.ts)); celda(tr, a.bus_id); celda(tr, a.variable);
      celda(tr, a.valor); celda(tr, a.tipo); celda(tr, a.umbral);
      ca.appendChild(tr);
    });
    document.getElementById("estado").textContent =
      "Actualizado " + new Date().toLocaleTimeString() + " · " + buses.length + " buses";
  } catch (e) {
    document.getElementById("estado").textContent = "Sin conexión con el servidor";
  }
}
actualizar(); setInterval(actualizar, 5000);
</script></body></html>"""


def ahora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def es_numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def validar(datos):
    """Devuelve (lectura, errores). Si hay errores, lectura es None."""
    if not isinstance(datos, dict):
        return None, ["El cuerpo debe ser un objeto JSON"]
    errores = []

    bus_id = str(datos.get("bus_id") or "").strip()
    if not bus_id:
        errores.append("bus_id es obligatorio")

    ts = str(datos.get("ts") or ahora())
    try:
        datetime.fromisoformat(ts)
    except ValueError:
        errores.append("ts debe estar en formato ISO 8601")

    ruta = str(datos["ruta"]).strip() if datos.get("ruta") else None
    lectura = {"bus_id": bus_id, "ruta": ruta, "ts": ts}

    rangos = {n: (r["min"], r["max"]) for n, r in config.VARIABLES.items()}
    rangos.update(config.GPS)
    hay_dato = False
    for campo, (minimo, maximo) in rangos.items():
        valor = datos.get(campo)
        if valor is None:
            lectura[campo] = None
            continue
        if not es_numero(valor):
            errores.append(f"{campo} debe ser numérico")
        elif not minimo <= valor <= maximo:
            errores.append(f"{campo} fuera de rango ({minimo} a {maximo})")
        else:
            lectura[campo] = float(valor)
            hay_dato = True

    if not hay_dato and not errores:
        errores.append("La lectura no trae ninguna variable")
    return (None if errores else lectura), errores


def evaluar_alertas(lectura):
    """Devuelve lista de (variable, valor, tipo, umbral)."""
    alertas = []
    for nombre, regla in config.VARIABLES.items():
        valor = lectura.get(nombre)
        if valor is None:
            continue
        if "alerta_max" in regla and valor > regla["alerta_max"]:
            alertas.append((nombre, valor, "alto", regla["alerta_max"]))
        if "alerta_min" in regla and valor < regla["alerta_min"]:
            alertas.append((nombre, valor, "bajo", regla["alerta_min"]))
    return alertas


def limite_de(valor, defecto, maximo=1000):
    try:
        return max(1, min(int(valor), maximo))
    except (TypeError, ValueError):
        return defecto


def crear_app(ruta_db=None, api_key=None):
    app = Flask(__name__)
    app.config["RUTA_DB"] = ruta_db or config.DB_PATH
    app.config["API_KEY"] = api_key or config.API_KEY
    db.iniciar(app.config["RUTA_DB"])

    @app.get("/")
    def panel():
        return Response(PAGINA, mimetype="text/html")

    @app.get("/salud")
    def salud():
        return jsonify(estado="ok", hora=ahora())

    @app.get("/api/variables")
    def variables():
        return jsonify(config.VARIABLES)

    @app.post("/api/lecturas")
    def recibir_lectura():
        clave = request.headers.get("X-API-Key", "")
        if not hmac.compare_digest(clave, app.config["API_KEY"]):
            return jsonify(error="API key inválida"), 401
        lectura, errores = validar(request.get_json(silent=True))
        if errores:
            return jsonify(errores=errores), 400
        alertas = evaluar_alertas(lectura)
        id_lectura = db.guardar_lectura(app.config["RUTA_DB"], lectura, alertas)
        return jsonify(id=id_lectura, alertas=[a[0] for a in alertas]), 201

    @app.get("/api/buses")
    def buses():
        filas = db.ultimas_por_bus(app.config["RUTA_DB"])
        for fila in filas:
            fila["en_alerta"] = [a[0] for a in evaluar_alertas(fila)]
        return jsonify(filas)

    @app.get("/api/lecturas")
    def lecturas():
        filas = db.listar_lecturas(
            app.config["RUTA_DB"],
            bus_id=request.args.get("bus_id"),
            desde=request.args.get("desde"),
            limite=limite_de(request.args.get("limite"), 100),
        )
        return jsonify(filas)

    @app.get("/api/alertas")
    def alertas():
        return jsonify(db.listar_alertas(app.config["RUTA_DB"], limite_de(request.args.get("limite"), 50)))

    @app.get("/api/exportar.csv")
    def exportar():
        filas = db.listar_lecturas(app.config["RUTA_DB"], bus_id=request.args.get("bus_id"), limite=100000)
        salida = io.StringIO()
        escritor = csv.DictWriter(salida, fieldnames=["id"] + db.CAMPOS)
        escritor.writeheader()
        escritor.writerows(filas)
        return Response(
            salida.getvalue(),
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=lecturas.csv"},
        )

    return app


if __name__ == "__main__":
    crear_app().run(host="0.0.0.0", port=5000)

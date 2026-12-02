"""Simula buses enviando lecturas al servidor (sustituye al dispositivo a bordo en pruebas).

Ejemplo:  python simulador.py --buses 3 --intervalo 2
"""
import argparse
import os
import random
import time
from datetime import datetime, timezone

import requests


class BusSimulado:
    def __init__(self, bus_id, ruta, lat, lon):
        self.bus_id, self.ruta, self.lat, self.lon = bus_id, ruta, lat, lon
        self.velocidad = 0.0
        self.temp = 80.0
        self.combustible = random.uniform(60, 100)
        self.llantas = random.uniform(100, 115)
        self.pasajeros = random.randint(0, 40)

    def paso(self):
        self.velocidad = max(0, min(90, self.velocidad + random.uniform(-12, 14)))
        self.temp += random.uniform(-1.5, 1.8) + (0.4 if self.velocidad > 60 else -0.2)
        self.temp = max(70, min(118, self.temp))
        self.combustible = max(0, self.combustible - random.uniform(0.02, 0.15))
        self.llantas -= random.uniform(0, 0.05)
        self.pasajeros = max(0, min(180, self.pasajeros + random.randint(-8, 10)))
        self.lat += random.uniform(-0.0004, 0.0006)
        self.lon += random.uniform(-0.0004, 0.0006)
        return {
            "bus_id": self.bus_id,
            "ruta": self.ruta,
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "latitud": round(self.lat, 6),
            "longitud": round(self.lon, 6),
            "velocidad_kmh": round(self.velocidad, 1),
            "rpm": round(700 + self.velocidad * 28 + random.uniform(-80, 80)),
            "temp_motor_c": round(self.temp, 1),
            "presion_aceite_kpa": round(random.uniform(140, 460)),
            "nivel_combustible_pct": round(self.combustible, 1),
            "voltaje_bateria_v": round(random.uniform(24.5, 28.5), 1),
            "presion_llantas_psi": round(self.llantas, 1),
            "pasajeros": self.pasajeros,
        }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--url", default="http://127.0.0.1:5000")
    p.add_argument("--api-key", default=os.environ.get("API_KEY", "cambiar-esta-clave"))
    p.add_argument("--buses", type=int, default=3)
    p.add_argument("--intervalo", type=float, default=2.0, help="segundos entre envíos")
    p.add_argument("--iteraciones", type=int, default=0, help="0 = infinito")
    a = p.parse_args()

    flota = [BusSimulado(f"BUS-{i + 1:03d}", f"R{(i % 4) + 1}", 6.2442 + i * 0.01, -75.5812 + i * 0.01)
             for i in range(a.buses)]
    n = 0
    while a.iteraciones == 0 or n < a.iteraciones:
        for bus in flota:
            datos = bus.paso()
            try:
                r = requests.post(f"{a.url}/api/lecturas", json=datos,
                                  headers={"X-API-Key": a.api_key}, timeout=5)
                extra = f" ALERTAS: {r.json().get('alertas')}" if r.ok and r.json().get("alertas") else ""
                print(f"{datos['bus_id']} -> {r.status_code}{extra}")
            except requests.RequestException as e:
                print(f"{datos['bus_id']} -> sin conexión ({e.__class__.__name__}); se reintenta")
        n += 1
        time.sleep(a.intervalo)


if __name__ == "__main__":
    main()

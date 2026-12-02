"""Pruebas automáticas.  Ejecutar:  python -m unittest pruebas -v"""
import os
import tempfile
import unittest

import servidor

CLAVE = {"X-API-Key": "clave-de-prueba"}
BASE = {"bus_id": "BUS-001", "ruta": "R1", "velocidad_kmh": 40, "temp_motor_c": 88, "pasajeros": 20}


class PruebasAPI(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.cliente = servidor.crear_app(os.path.join(self.tmp, "t.db"), "clave-de-prueba").test_client()

    def test_rechaza_sin_api_key(self):
        self.assertEqual(self.cliente.post("/api/lecturas", json=BASE).status_code, 401)

    def test_acepta_lectura_valida(self):
        r = self.cliente.post("/api/lecturas", json=BASE, headers=CLAVE)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.get_json()["alertas"], [])

    def test_rechaza_valor_fuera_de_rango(self):
        r = self.cliente.post("/api/lecturas", json={**BASE, "temp_motor_c": 900}, headers=CLAVE)
        self.assertEqual(r.status_code, 400)

    def test_rechaza_texto_y_booleanos(self):
        for malo in ("alto", True):
            r = self.cliente.post("/api/lecturas", json={**BASE, "rpm": malo}, headers=CLAVE)
            self.assertEqual(r.status_code, 400)

    def test_exige_bus_id_y_alguna_variable(self):
        self.assertEqual(self.cliente.post("/api/lecturas", json={"rpm": 900}, headers=CLAVE).status_code, 400)
        self.assertEqual(self.cliente.post("/api/lecturas", json={"bus_id": "X"}, headers=CLAVE).status_code, 400)

    def test_genera_alerta_por_sobretemperatura(self):
        r = self.cliente.post("/api/lecturas", json={**BASE, "temp_motor_c": 112}, headers=CLAVE)
        self.assertEqual(r.get_json()["alertas"], ["temp_motor_c"])
        self.assertEqual(self.cliente.get("/api/alertas").get_json()[0]["tipo"], "alto")

    def test_alerta_por_combustible_bajo(self):
        r = self.cliente.post("/api/lecturas", json={**BASE, "nivel_combustible_pct": 8}, headers=CLAVE)
        self.assertIn("nivel_combustible_pct", r.get_json()["alertas"])

    def test_buses_devuelve_ultima_lectura(self):
        self.cliente.post("/api/lecturas", json={**BASE, "velocidad_kmh": 10}, headers=CLAVE)
        self.cliente.post("/api/lecturas", json={**BASE, "velocidad_kmh": 55}, headers=CLAVE)
        buses = self.cliente.get("/api/buses").get_json()
        self.assertEqual(len(buses), 1)
        self.assertEqual(buses[0]["velocidad_kmh"], 55)

    def test_exporta_csv(self):
        self.cliente.post("/api/lecturas", json=BASE, headers=CLAVE)
        r = self.cliente.get("/api/exportar.csv")
        self.assertEqual(r.mimetype, "text/csv")
        self.assertIn("BUS-001", r.get_data(as_text=True))

    def test_panel_y_salud(self):
        self.assertEqual(self.cliente.get("/").status_code, 200)
        self.assertEqual(self.cliente.get("/salud").get_json()["estado"], "ok")


if __name__ == "__main__":
    unittest.main()

"""Configuración central: variables de control, rangos físicos y umbrales de alerta."""
import os

API_KEY = os.environ.get("API_KEY", "cambiar-esta-clave")
DB_PATH = os.environ.get("DB_PATH", "telemetria.db")

# min / max: rango físicamente posible. Fuera de él la lectura se RECHAZA
#            (sensor defectuoso o error de transmisión).
# alerta_min / alerta_max: umbral operativo. La lectura se GUARDA y se genera una alerta.
# Los valores son de ejemplo: calíbralos con las fichas del fabricante de tu flota.
VARIABLES = {
    "velocidad_kmh":         {"nombre": "Velocidad",       "unidad": "km/h",  "min": 0,   "max": 140, "alerta_max": 80},
    "rpm":                   {"nombre": "Revoluciones",    "unidad": "rpm",   "min": 0,   "max": 4000, "alerta_max": 2800},
    "temp_motor_c":          {"nombre": "Temp. motor",     "unidad": "°C",    "min": -20, "max": 150, "alerta_max": 105},
    "presion_aceite_kpa":    {"nombre": "Presión aceite",  "unidad": "kPa",   "min": 0,   "max": 800, "alerta_min": 150},
    "nivel_combustible_pct": {"nombre": "Combustible",     "unidad": "%",     "min": 0,   "max": 100, "alerta_min": 15},
    "voltaje_bateria_v":     {"nombre": "Batería",         "unidad": "V",     "min": 0,   "max": 36,  "alerta_min": 23, "alerta_max": 30},
    "presion_llantas_psi":   {"nombre": "Presión llantas", "unidad": "psi",   "min": 0,   "max": 160, "alerta_min": 90, "alerta_max": 125},
    "pasajeros":             {"nombre": "Pasajeros",       "unidad": "pers.", "min": 0,   "max": 250, "alerta_max": 160},
}

GPS = {"latitud": (-90, 90), "longitud": (-180, 180)}

# Telemetría de buses (Python)

Recolecta variables de control de buses (velocidad, RPM, temperatura del motor,
presión de aceite, combustible, batería, llantas, pasajeros y GPS), las valida,
las guarda en SQLite y genera alertas cuando se superan los umbrales.

## Archivos
| Archivo | Función |
|---|---|
| `config.py` | Variables, rangos válidos y umbrales de alerta (editar aquí para agregar variables) |
| `db.py` | Base de datos SQLite |
| `servidor.py` | API Flask + panel web en `/` |
| `simulador.py` | Simula buses que envían datos (para pruebas) |
| `pruebas.py` | 10 pruebas automáticas |

## Uso
```bash
pip install -r requirements.txt
python -m unittest pruebas -v          # pruebas
python servidor.py                     # servidor en http://127.0.0.1:5000
python simulador.py --buses 3          # en otra terminal
```

## API
| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/lecturas` | Recibe una lectura (JSON). Requiere cabecera `X-API-Key` |
| GET | `/api/buses` | Última lectura de cada bus, con variables en alerta |
| GET | `/api/lecturas?bus_id=&desde=&limite=` | Historial |
| GET | `/api/alertas?limite=` | Últimas alertas |
| GET | `/api/exportar.csv?bus_id=` | Exportación a CSV |
| GET | `/api/variables` | Catálogo de variables y unidades |

Ejemplo de envío desde un dispositivo a bordo:
```bash
curl -X POST http://SERVIDOR:5000/api/lecturas \
  -H "Content-Type: application/json" -H "X-API-Key: TU_CLAVE" \
  -d '{"bus_id":"BUS-001","ruta":"R1","velocidad_kmh":42,"temp_motor_c":91,"latitud":6.2442,"longitud":-75.5812}'
```

## Antes de producción
- Cambia la clave: `API_KEY=una-clave-larga python servidor.py` (la del código es solo de ejemplo).
- Usa HTTPS (proxy inverso con Nginx/Caddy) y un servidor WSGI (`gunicorn "servidor:crear_app()"`).
- Los umbrales de `config.py` son de ejemplo: calíbralos con el fabricante de la flota.
- Para muchos buses, migra de SQLite a PostgreSQL.

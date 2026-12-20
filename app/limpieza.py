"""Normalización de los datos crudos a tablas limpias.

Reglas (ver esquema técnico, anexo de datos):
- Las marcas de tiempo en epoch milisegundos pasan a ISO 8601 UTC.
- Los códigos de estación se tratan como texto de 5 dígitos (se conservan
  los ceros a la izquierda).
- Un delayMinutes ausente significa "desconocido" (None), no cero.
- Las cadenas vacías se convierten en None.

Validación (protocolo_datos.md):
- Coordenadas fuera de la península se descartan (None).
- Retrasos negativos se fijan a cero; retrasos irreales (> 12 h) se
  descartan.
- Velocidades fuera de rango (0-350 km/h) se descartan.
- Los códigos de tren se normalizan a mayúsculas sin espacios.
"""

from datetime import datetime, timezone

# Rangos de validación (protocolo_datos.md).
LAT_MIN, LAT_MAX = 35.0, 44.5   # península e islas próximas
LON_MIN, LON_MAX = -10.0, 5.0
VELOCIDAD_MAX_KMH = 350
RETRASO_MAX_MIN = 12 * 60       # 12 horas

CAMPOS_TREN = [
    "id", "codigo", "producto", "origen", "destino", "proxima_parada",
    "retraso_min", "velocidad_kmh", "lat", "lon", "ts_captura", "sintetico",
]
CAMPOS_PASO = [
    "estacion", "tren", "sentido", "hora_prevista", "retraso_min",
    "estado", "sintetico",
]


def epoch_ms_a_iso(valor):
    """Convierte epoch milisegundos a ISO 8601 UTC; None si no hay valor."""
    if valor is None:
        return None
    return datetime.fromtimestamp(valor / 1000, tz=timezone.utc).isoformat()


def texto_o_none(valor):
    """Convierte cadenas vacías o espacios en None; recorta el resto."""
    if valor is None:
        return None
    valor = str(valor).strip()
    return valor if valor else None


def codigo_estacion(valor):
    """Normaliza un código de estación como texto de 5 dígitos."""
    texto = texto_o_none(valor)
    return texto.zfill(5) if texto else None


def codigo_tren(valor):
    """Normaliza un código de tren: mayúsculas y sin espacios."""
    texto = texto_o_none(valor)
    return texto.upper().replace(" ", "") if texto else None


def coordenada(valor, minimo, maximo):
    """Coordenada dentro de rango; None si falta, no es número o es
    imposible para la red peninsular."""
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return None
    return numero if minimo <= numero <= maximo else None


def retraso_min(valor):
    """Retraso en minutos: negativo -> 0; irreal (> 12 h) -> None."""
    if valor is None:
        return None
    try:
        numero = int(valor)
    except (TypeError, ValueError):
        return None
    if numero < 0:
        return 0
    return numero if numero <= RETRASO_MAX_MIN else None


def velocidad_kmh(valor):
    """Velocidad dentro de 0-350 km/h; None si falta o es imposible."""
    if valor is None:
        return None
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return None
    return numero if 0 <= numero <= VELOCIDAD_MAX_KMH else None


def limpiar_tren(crudo, ts_captura=None, sintetico=False):
    """Normaliza un registro de la flota (GET /api/v1/fleet)."""
    return {
        "id": texto_o_none(crudo.get("id")),
        "codigo": codigo_tren(crudo.get("trainCode")),
        "producto": texto_o_none(crudo.get("productName")),
        "origen": texto_o_none(crudo.get("originName")),
        "destino": texto_o_none(crudo.get("destinationName")),
        "proxima_parada": texto_o_none(crudo.get("nextStationName")),
        "retraso_min": retraso_min(crudo.get("delayMinutes")),
        "velocidad_kmh": velocidad_kmh(crudo.get("speedKmh")),
        "lat": coordenada(crudo.get("latitude"), LAT_MIN, LAT_MAX),
        "lon": coordenada(crudo.get("longitude"), LON_MIN, LON_MAX),
        "ts_captura": ts_captura or texto_o_none(crudo.get("timestamp")),
        "sintetico": sintetico,
    }


def limpiar_flota(captura, sintetico=False):
    """Normaliza la captura completa de flota a la tabla `trenes`."""
    ts = texto_o_none(captura.get("updatedAt"))
    return [limpiar_tren(t, ts_captura=ts,
                         sintetico=sintetico or t.get("demoSintetico") is True)
            for t in captura.get("trains", [])]


def limpiar_paso(crudo, sentido, sintetico=False):
    """Normaliza una fila del tablero de estación (salida o llegada)."""
    return {
        "estacion": codigo_estacion(crudo.get("stationCode")),
        "tren": texto_o_none(crudo.get("trainCode")),
        "sentido": sentido,
        "hora_prevista": epoch_ms_a_iso(crudo.get("plannedTime")),
        "retraso_min": retraso_min(crudo.get("delayMinutes")),
        "estado": texto_o_none(crudo.get("circulationState")),
        "sintetico": sintetico,
    }


def limpiar_tablero(captura, sintetico=False):
    """Normaliza el tablero a la tabla `pasos_estacion`."""
    pasos = [limpiar_paso(p, "salida", sintetico)
             for p in captura.get("departures", [])]
    pasos += [limpiar_paso(p, "llegada", sintetico)
              for p in captura.get("arrivals", [])]
    return pasos

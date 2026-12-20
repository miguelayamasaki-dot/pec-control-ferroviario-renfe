"""Ingesta de datos: capturas JSON locales (offline) o API en directo.

El modo por defecto es offline: lee las capturas guardadas en datos/ y no
hace ninguna petición de red. El modo tiempo_real descarga una captura nueva
de RadarDeTrenes (API pública sin clave, con límites de uso por IP).
"""

import json

import requests

from . import config

# Claves que debe tener una captura de flota para considerarse válida.
CLAVES_FLOTA = {"trains", "updatedAt"}
CLAVES_TREN = {"id", "trainCode", "latitude", "longitude", "delayMinutes"}
CLAVES_TABLERO = {"departures", "arrivals", "updatedAt"}


class ErrorIngesta(ValueError):
    """La captura no tiene el esquema esperado."""


def validar_flota(captura):
    """Comprueba el esquema mínimo de una captura de flota."""
    if not isinstance(captura, dict) or not CLAVES_FLOTA <= captura.keys():
        raise ErrorIngesta("captura de flota sin las claves "
                           f"{sorted(CLAVES_FLOTA)}")
    for tren in captura["trains"]:
        if not CLAVES_TREN <= tren.keys():
            raise ErrorIngesta(
                f"tren sin las claves {sorted(CLAVES_TREN)}: "
                f"{sorted(tren.keys())}")


def validar_tablero(captura):
    """Comprueba el esquema mínimo de un tablero de estación."""
    if not isinstance(captura, dict) or not CLAVES_TABLERO <= captura.keys():
        raise ErrorIngesta("tablero sin las claves "
                           f"{sorted(CLAVES_TABLERO)}")


def cargar_captura(ruta, validar):
    """Lee una captura JSON local y valida su esquema."""
    with open(ruta, encoding="utf-8") as f:
        captura = json.load(f)
    validar(captura)
    return captura


def descargar_flota(tipo="ld"):
    """Descarga la flota en circulación (una sola petición, cuota 10/min)."""
    respuesta = requests.get(
        f"{config.URL_API}/fleet",
        params={"type": tipo},
        headers={"User-Agent": "PEC-UCJC-estudiante (trabajo de master)"},
        timeout=30,
    )
    respuesta.raise_for_status()
    captura = respuesta.json()
    validar_flota(captura)
    return captura


def descargar_tablero(estacion="60000"):
    """Descarga el tablero de una estación (cuota 40/min)."""
    respuesta = requests.get(
        f"{config.URL_API}/stations/{estacion}/board-renfe",
        headers={"User-Agent": "PEC-UCJC-estudiante (trabajo de master)"},
        timeout=30,
    )
    respuesta.raise_for_status()
    captura = respuesta.json()
    validar_tablero(captura)
    return captura


def obtener_flota(modo=None):
    """Devuelve la captura de flota según el modo configurado."""
    modo = modo or config.MODO_DATOS
    if modo == "tiempo_real":
        return descargar_flota()
    return cargar_captura(config.CAPTURA_FLOTA, validar_flota)


def obtener_tablero(modo=None):
    """Devuelve el tablero de estación según el modo configurado."""
    modo = modo or config.MODO_DATOS
    if modo == "tiempo_real":
        return descargar_tablero()
    return cargar_captura(config.CAPTURA_TABLERO, validar_tablero)

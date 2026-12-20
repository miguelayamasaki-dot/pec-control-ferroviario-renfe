"""Pruebas del esquema de salida de la ingesta (modo offline)."""

import pytest

from app import ingesta


def test_captura_flota_offline_es_valida():
    captura = ingesta.obtener_flota()
    assert captura["trains"], "la captura offline debería tener trenes"
    for tren in captura["trains"]:
        assert ingesta.CLAVES_TREN <= tren.keys()


def test_captura_tablero_offline_es_valida():
    captura = ingesta.obtener_tablero()
    assert captura["departures"] or captura["arrivals"]


def test_tablero_una_sola_estacion():
    captura = ingesta.obtener_tablero()
    pasos = captura["departures"] + captura["arrivals"]
    assert len({p.get("stationCode") for p in pasos}) == 1


def test_validar_flota_rechaza_esquema_roto():
    with pytest.raises(ingesta.ErrorIngesta):
        ingesta.validar_flota({"trains": [{"id": "x"}]})
    with pytest.raises(ingesta.ErrorIngesta):
        ingesta.validar_flota({"otra": "cosa"})


def test_validar_tablero_rechaza_esquema_roto():
    with pytest.raises(ingesta.ErrorIngesta):
        ingesta.validar_tablero({"departures": []})


def test_offline_no_hace_red(monkeypatch):
    def _prohibido(*args, **kwargs):
        raise AssertionError("el modo offline no debe hacer peticiones")
    monkeypatch.setattr(ingesta.requests, "get", _prohibido)
    ingesta.obtener_flota(modo="offline")
    ingesta.obtener_tablero(modo="offline")

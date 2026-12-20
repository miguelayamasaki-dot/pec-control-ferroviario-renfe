"""Pruebas de las reglas de detección de alertas."""

from app import alertas, limpieza


def _tren(codigo, retraso, velocidad=250.0):
    return limpieza.limpiar_tren({
        "id": f"ld-{codigo}", "trainCode": codigo, "productName": "AVE",
        "originName": "Madrid", "destinationName": "Barcelona",
        "nextStationName": "Zaragoza", "delayMinutes": retraso,
        "speedKmh": velocidad, "latitude": 40.4, "longitude": -3.7,
    })


def test_retraso_anomalo_genera_alerta():
    activas = alertas.generar_alertas([_tren("T1", 20)])
    assert len(activas) == 1
    assert activas[0]["motivo"] == "Retraso anómalo"
    assert activas[0]["tren"] == "T1"


def test_retraso_severo_tiene_prioridad_sobre_anomalo():
    motivos = [a["motivo"] for a in alertas.generar_alertas([_tren("T1", 45)])]
    assert motivos == ["Retraso severo"]


def test_retraso_bajo_umbral_no_alerta():
    assert alertas.generar_alertas([_tren("T1", 10)]) == []


def test_tren_detenido_genera_alerta():
    activas = alertas.generar_alertas([_tren("T1", 6, velocidad=0)])
    assert any(a["motivo"] == "Tren detenido en vía" for a in activas)


def test_retraso_desconocido_nunca_alerta():
    """Un delayMinutes ausente no es un cero: no genera alerta."""
    assert alertas.generar_alertas([_tren("T1", None)]) == []


def test_velocidad_ausente_no_es_detenido():
    assert alertas.generar_alertas([_tren("T1", 3, velocidad=None)]) == []


def test_alerta_lleva_contexto_del_tren():
    activa = alertas.generar_alertas([_tren("T1", 20)])[0]
    assert activa["origen"] == "Madrid"
    assert activa["destino"] == "Barcelona"
    assert activa["retraso_min"] == 20
    assert activa["sintetico"] is False

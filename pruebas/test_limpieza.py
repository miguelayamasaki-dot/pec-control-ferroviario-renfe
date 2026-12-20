"""Pruebas de las reglas de limpieza y validación (protocolo_datos.md)."""

from app import limpieza


def _crudo(**cambios):
    base = {"id": "ld-1", "trainCode": "01022", "productName": "AVE",
            "originName": "Madrid", "destinationName": "Sevilla",
            "nextStationName": "Córdoba", "delayMinutes": 0,
            "speedKmh": 250.0, "latitude": 40.4, "longitude": -3.7}
    base.update(cambios)
    return base


def test_coordenadas_fuera_de_peninsula_se_descartan():
    limpio = limpieza.limpiar_tren(_crudo(latitude=55.0))
    assert limpio["lat"] is None
    limpio = limpieza.limpiar_tren(_crudo(longitude=-20.0))
    assert limpio["lon"] is None


def test_coordenadas_validas_se_conservan():
    limpio = limpieza.limpiar_tren(_crudo())
    assert limpio["lat"] == 40.4 and limpio["lon"] == -3.7


def test_retraso_negativo_a_cero():
    assert limpieza.limpiar_tren(_crudo(delayMinutes=-7))["retraso_min"] == 0


def test_retraso_irreal_se_descarta():
    assert limpieza.limpiar_tren(_crudo(delayMinutes=9999))["retraso_min"] is None


def test_retraso_ausente_es_none_no_cero():
    limpio = limpieza.limpiar_tren(_crudo(delayMinutes=None))
    assert limpio["retraso_min"] is None


def test_velocidad_fuera_de_rango_se_descarta():
    assert limpieza.limpiar_tren(_crudo(speedKmh=400))["velocidad_kmh"] is None
    assert limpieza.limpiar_tren(_crudo(speedKmh=-1))["velocidad_kmh"] is None


def test_velocidad_cero_se_conserva():
    """Un tren detenido (0 km/h) es un dato válido, no un hueco."""
    assert limpieza.limpiar_tren(_crudo(speedKmh=0))["velocidad_kmh"] == 0


def test_codigo_se_normaliza():
    limpio = limpieza.limpiar_tren(_crudo(trainCode=" ave 01022 "))
    assert limpio["codigo"] == "AVE01022"


def test_limpieza_no_modifica_crudo():
    crudo = _crudo(trainCode="ave1", delayMinutes=-3)
    limpieza.limpiar_tren(crudo)
    assert crudo["trainCode"] == "ave1" and crudo["delayMinutes"] == -3


def test_cadenas_vacias_a_none():
    limpio = limpieza.limpiar_tren(_crudo(productName="  "))
    assert limpio["producto"] is None


def test_codigo_estacion_conserva_ceros():
    assert limpieza.codigo_estacion("7100") == "07100"


def test_epoch_ms_a_iso():
    assert limpieza.epoch_ms_a_iso(0) == "1970-01-01T00:00:00+00:00"
    assert limpieza.epoch_ms_a_iso(None) is None

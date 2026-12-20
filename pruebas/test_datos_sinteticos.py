"""Pruebas de la capa de anomalías simuladas."""

from app import datos_sinteticos, limpieza


def _flota_limpia():
    crudos = [
        {"id": "ld-a1", "trainCode": "A1", "productName": "AVE",
         "originName": "Madrid", "destinationName": "Sevilla",
         "nextStationName": "Córdoba", "delayMinutes": 0,
         "speedKmh": 250.0, "latitude": 40.4, "longitude": -3.7},
        {"id": "ld-a2", "trainCode": "A2", "productName": "ALVIA",
         "originName": "Madrid", "destinationName": "Bilbao",
         "nextStationName": "Valladolid", "delayMinutes": 3,
         "speedKmh": 180.0, "latitude": 41.6, "longitude": -4.7},
        {"id": "ld-a3", "trainCode": "A3", "productName": "AVLO",
         "originName": "Madrid", "destinationName": "Valencia",
         "nextStationName": "Cuenca", "delayMinutes": 1,
         "speedKmh": 240.0, "latitude": 40.1, "longitude": -2.1},
    ]
    return [limpieza.limpiar_tren(c) for c in crudos]


def test_anomalias_van_marcadas():
    sinteticos = datos_sinteticos.generar_anomalias(_flota_limpia())
    assert sinteticos
    for t in sinteticos:
        assert t["sintetico"] is True


def test_anomalias_son_anomalas():
    """Cada anomalía dispara una regla: retraso >= umbral o detenido."""
    for t in datos_sinteticos.generar_anomalias(_flota_limpia()):
        assert t["retraso_min"] >= 15 or t["velocidad_kmh"] == 0


def test_anomalias_deterministas_con_semilla():
    flota = _flota_limpia()
    uno = datos_sinteticos.generar_anomalias(flota, semilla=7)
    otro = datos_sinteticos.generar_anomalias(flota, semilla=7)
    assert [t["id"] for t in uno] == [t["id"] for t in otro]


def test_ids_distinguidos_del_original():
    flota = _flota_limpia()
    ids_reales = {t["id"] for t in flota}
    for t in datos_sinteticos.generar_anomalias(flota):
        assert t["id"] not in ids_reales
        assert t["id"].endswith(tuple(f"-SIM{i}" for i in range(10)))


def test_flota_original_no_se_toca():
    flota = _flota_limpia()
    datos_sinteticos.generar_anomalias(flota)
    assert all(not t.get("sintetico") for t in flota)

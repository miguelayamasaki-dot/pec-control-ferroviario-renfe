"""Pruebas del registro de métricas de uso."""

from app import metricas


def test_registrar_y_resumir(tmp_path):
    registro = tmp_path / "metricas.jsonl"
    metricas.registrar("agente", latencia_ms=120, herramienta="reglas",
                       tokens=0, coste_eur=0.0, ruta=registro)
    metricas.registrar("herramienta", latencia_ms=5,
                       herramienta="consultar_retrasos", ruta=registro)
    resumen = metricas.resumen(ruta=registro)
    assert resumen["peticiones"] == 2
    assert resumen["errores"] == 0
    assert resumen["latencia_media_ms"] == 62.5
    assert resumen["tokens_total"] == 0


def test_resumen_sin_registro(tmp_path):
    resumen = metricas.resumen(ruta=tmp_path / "nada.jsonl")
    assert resumen["peticiones"] == 0
    assert resumen["coste_total_eur"] == 0


def test_error_se_cuenta(tmp_path):
    registro = tmp_path / "metricas.jsonl"
    metricas.registrar("agente", error="fallo de red", ruta=registro)
    assert metricas.resumen(ruta=registro)["errores"] == 1


def test_cronometro_mide():
    with metricas.Cronometro() as c:
        sum(range(1000))
    assert c.ms >= 0

"""Pruebas de la base documental y la cita de fuentes."""

from app import rag


def test_buscar_devuelve_fragmentos_relevantes():
    hallazgos = rag.buscar("retraso severo 30 minutos")
    assert hallazgos
    fuente, fragmento, puntos = hallazgos[0]
    assert fuente.endswith(".md") and puntos > 0
    assert "severo" in " ".join(f for _, f, _ in hallazgos).lower()


def test_consulta_sin_relacion_no_recupera_nada():
    assert rag.buscar("receta de cocina bizcocho chocolate") == []


def test_responder_incluye_fuentes():
    resultado = rag.responder_con_fuentes("tren detenido en vía")
    assert resultado["fuentes"]
    assert all(f.endswith(".md") for f in resultado["fuentes"])


def test_respuesta_sobre_retrasos_cita_protocolo_retrasos():
    resultado = rag.responder_con_fuentes(
        "qué hago con un retraso anómalo de un tren")
    assert "protocolo_retrasos.md" in resultado["fuentes"]


def test_fragmentos_no_vacios():
    docs = rag.cargar_documentos()
    assert len(docs) >= 3
    for _, texto in docs:
        assert rag.fragmentar(texto)

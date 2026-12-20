"""Pruebas de guardrails del agente y de las herramientas."""

from app import agente, alertas, datos_sinteticos, ingesta, limpieza


def _contexto():
    trenes = limpieza.limpiar_flota(ingesta.obtener_flota())
    pasos = limpieza.limpiar_tablero(ingesta.obtener_tablero())
    sinteticos = datos_sinteticos.generar_anomalias(trenes)
    todos = trenes + sinteticos
    return todos, pasos, alertas.generar_alertas(todos)


def _agente():
    trenes, pasos, activas = _contexto()
    return agente.crear_agente(trenes, pasos, activas)


def test_fabrica_devuelve_reglas_sin_clave():
    assert _agente().modo == "reglas"


def test_fuera_de_ambito_se_rechaza():
    respuesta = _agente().responder("cuál es la capital de Francia")
    assert "red ferroviaria" in respuesta
    assert "París" not in respuesta


def test_consulta_retrasos_responde_con_cifras():
    respuesta = _agente().responder("¿qué trenes llevan más retraso?")
    assert "min" in respuesta


def test_consulta_incidencias_detecta_anomalias_simuladas():
    respuesta = _agente().responder("¿hay alguna incidencia activa?")
    assert "incidencia" in respuesta.lower()


def test_consulta_documental_cita_fuente():
    respuesta = _agente().responder(
        "¿qué dice el protocolo sobre un retraso severo?")
    assert "Fuente:" in respuesta
    assert ".md" in respuesta


def test_consulta_pasos_lista_salidas():
    respuesta = _agente().responder("¿cuáles son las próximas salidas?")
    assert "salidas" in respuesta.lower()


def test_herramientas_solo_lista_cerrada():
    from app.herramientas import ESQUEMA_ANTHROPIC, Herramientas
    trenes, pasos, activas = _contexto()
    h = Herramientas(trenes, pasos, activas)
    nombres = {t["name"] for t in ESQUEMA_ANTHROPIC}
    assert nombres == {"consultar_trenes", "consultar_retrasos",
                       "consultar_incidencias", "consultar_pasos_estacion",
                       "buscar_documentos"}
    assert all(hasattr(h, n) for n in nombres)


def test_herramienta_desconocida_se_rechaza():
    from app.herramientas import Herramientas
    trenes, pasos, activas = _contexto()
    h = Herramientas(trenes, pasos, activas)
    agente_api = agente.AgenteAnthropic.__new__(agente.AgenteAnthropic)
    agente_api._herramientas = h
    resultado = agente_api._ejecutar("borrar_datos", {})
    assert "error" in resultado

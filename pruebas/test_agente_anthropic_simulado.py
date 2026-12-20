"""Contrato local del agente con una API simulada, sin claves ni red."""
import sys
from types import SimpleNamespace as N

from app import agente, config, metricas


def _respuesta(tipo, contenido):
    return N(stop_reason=tipo, content=contenido,
             usage=N(input_tokens=5, output_tokens=5))


def _crear(monkeypatch, tmp_path, responder):
    monkeypatch.setattr(config, 'MODO_AGENTE', 'anthropic')
    monkeypatch.setattr(config, 'ANTHROPIC_API_KEY', 'solo-simulacion-no-es-clave')
    monkeypatch.setattr(config, 'FICHERO_METRICAS', tmp_path / 'metricas.jsonl')
    fake = N(Anthropic=lambda **kwargs: N(messages=N(create=responder)))
    monkeypatch.setitem(sys.modules, 'anthropic', fake)
    return agente.crear_agente([], [], [])


def test_dos_rondas_recuperan_fuente_y_registran_latencia(monkeypatch, tmp_path):
    llamadas = []

    def responder(**kwargs):
        llamadas.append(kwargs)
        if len(llamadas) == 1:
            assert {t['name'] for t in kwargs['tools']} == {
                'consultar_trenes', 'consultar_retrasos', 'consultar_incidencias',
                'consultar_pasos_estacion', 'buscar_documentos',
            }
            return _respuesta('tool_use', [N(
                type='tool_use', name='buscar_documentos', id='doc1',
                input={'consulta': 'retraso anómalo de 15 minutos'},
            )])
        resultado = kwargs['messages'][-1]['content'][0]
        assert resultado['type'] == 'tool_result' and resultado['tool_use_id'] == 'doc1'
        assert 'protocolo_retrasos.md' in resultado['content']
        return _respuesta('end_turn', [N(type='text', text='Fuente: protocolo_retrasos.md')])

    a = _crear(monkeypatch, tmp_path, responder)
    assert a.modo == 'anthropic'
    assert a.responder('¿Qué dice el protocolo?') == 'Fuente: protocolo_retrasos.md'
    assert len(llamadas) == 2
    herramienta, modelo = metricas.leer_eventos()
    assert herramienta['herramienta'] == 'buscar_documentos'
    assert modelo['herramienta'] == 'anthropic' and modelo['tokens'] == 20
    assert modelo['latencia_ms'] >= 0 and 'error' not in modelo


def test_tope_de_rondas_registra_error(monkeypatch, tmp_path):
    llamadas = []

    def responder(**kwargs):
        llamadas.append(1)
        return _respuesta('tool_use', [N(type='tool_use', name='consultar_incidencias',
                                        id='alerta', input={})])

    a = _crear(monkeypatch, tmp_path, responder)
    assert 'límite de pasos' in a.responder('¿Hay incidencias?')
    assert len(llamadas) == 6
    assert metricas.leer_eventos()[-1]['error'] == 'tope de rondas alcanzado'

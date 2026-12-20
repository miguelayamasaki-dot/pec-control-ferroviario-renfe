"""Agente de IA del centro de control, con guardrails claros.

Guardrails aplicados en ambos modos:
- Dominio limitado: solo red ferroviaria; lo demás se rechaza.
- Lista cerrada de herramientas (herramientas.ESQUEMA_ANTHROPIC).
- Límite de tokens por llamada al modelo (config.MAX_TOKENS_RESPUESTA).
- Cita obligatoria de fuente cuando responde con la base documental.

Modos:
- "reglas" (por defecto): agente determinista sin coste (0 EUR), para
  desarrollar y probar todo el flujo sin activar facturación.
- "anthropic": modelo de Anthropic con tool use. Requiere
  ANTHROPIC_API_KEY en el entorno; los tokens se registran en métricas.
"""

import os
import re

from . import config, metricas
from .herramientas import ESQUEMA_ANTHROPIC, Herramientas

RECHAZO_FUERA_DE_AMBITO = (
    "Solo puedo responder sobre el estado de la red ferroviaria: trenes, "
    "retrasos, incidencias, estaciones y protocolos de actuación.")

SISTEMA_ANTHROPIC = (
    "Eres el agente de un centro de control ferroviario de la red española. "
    "REGLAS ESTRICTAS: (1) Solo respondes sobre la red ferroviaria; si la "
    "petición es de otro ámbito, recházala brevemente. (2) Razona usando "
    "únicamente las herramientas disponibles; nunca inventes datos. "
    "(3) Cuando uses buscar_documentos, cita siempre la fuente que devuelve. "
    "(4) Responde en español, breve y con cifras concretas de las "
    "herramientas.")

# Intenciones reconocidas por el agente de reglas (patrón -> herramienta).
# El orden importa: gana el primer patrón que coincide, así que las
# consultas documentales ("¿qué dice el protocolo de retrasos?") se
# reconocen antes que la palabra "retraso".
_PATRONES = [
    (r"\b(protocolo|procedimiento|actuar|actuaci[oó]n|norma|documento)",
     "documentos"),
    (r"\b(retras|demora|puntual)", "retrasos"),
    (r"\b(incidencia|alerta|anomal|problema|detenid)", "incidencias"),
    (r"\b(salida|llegada|tablero|estaci[oó]n|horario)", "pasos"),
    (r"\b(tren|trenes|flota|circulando|mapa|d[oó]nde)", "trenes"),
]


def _formatea_tren(t):
    retraso = (f"{t['retraso_min']} min de retraso"
               if t.get("retraso_min") is not None else "retraso desconocido")
    return (f"- {t.get('producto') or 'Tren'} {t.get('codigo')}: "
            f"{t.get('origen')} -> {t.get('destino')}, {retraso}, "
            f"próxima parada {t.get('proxima_parada')}")


class AgenteReglas:
    """Agente determinista: mismas herramientas y guardrails, coste 0 EUR."""

    modo = "reglas"

    def __init__(self, herramientas: Herramientas):
        self._herramientas = herramientas

    def responder(self, pregunta: str) -> str:
        with metricas.Cronometro() as c:
            respuesta = self._responder(pregunta)
        metricas.registrar("agente", latencia_ms=c.ms,
                           herramienta=self.modo, tokens=0, coste_eur=0.0)
        return respuesta

    def _responder(self, pregunta: str) -> str:
        texto = pregunta.lower()
        for patron, intencion in _PATRONES:
            if re.search(patron, texto):
                break
        else:
            return RECHAZO_FUERA_DE_AMBITO

        if intencion == "retrasos":
            trenes = self._herramientas.consultar_retrasos(
                config.UMBRAL_INCIDENCIA_MIN)
            if not trenes:
                return ("Ningún tren supera el umbral de "
                        f"{config.UMBRAL_INCIDENCIA_MIN} min de retraso.")
            lineas = [_formatea_tren(t) for t in trenes[:10]]
            return (f"{len(trenes)} tren(es) con retraso >= "
                    f"{config.UMBRAL_INCIDENCIA_MIN} min:\n" + "\n".join(lineas))
        if intencion == "incidencias":
            alertas = self._herramientas.consultar_incidencias()
            if not alertas:
                return "No hay incidencias activas."
            lineas = [f"- {a['motivo']}: tren {a['tren']} "
                      f"({a['origen']} -> {a['destino']}, "
                      f"{a['retraso_min']} min)" for a in alertas]
            return f"{len(alertas)} incidencia(s) activa(s):\n" + "\n".join(lineas)
        if intencion == "pasos":
            pasos = self._herramientas.consultar_pasos_estacion()
            salidas = [p for p in pasos if p["sentido"] == "salida"][:10]
            lineas = [f"- {p['tren']} a las {p['hora_prevista']} "
                      f"(retraso {p['retraso_min']} min)" for p in salidas]
            return "Próximas salidas del tablero:\n" + "\n".join(lineas)
        if intencion == "documentos":
            hallazgos = self._herramientas.buscar_documentos(pregunta)
            if not hallazgos["fragmentos"]:
                return "No hay documentos que traten ese tema."
            cita = ", ".join(hallazgos["fuentes"])
            return (hallazgos["fragmentos"][0]
                    + f"\n\nFuente: {cita}")
        trenes = self._herramientas.consultar_trenes()
        return (f"Circulan {len(trenes)} trenes. "
                "Puedo filtrar por origen, destino o producto si me dices cuál.")


class AgenteAnthropic:
    """Agente con modelo de Anthropic (tool use), guardrails y métricas."""

    modo = "anthropic"

    def __init__(self, herramientas: Herramientas, api_key: str,
                 modelo: str):
        import anthropic  # import diferido: no es dependencia del modo reglas
        self._cliente = anthropic.Anthropic(api_key=api_key)
        self._herramientas = herramientas
        self._modelo = modelo

    def _ejecutar(self, nombre, argumentos):
        """Ejecuta una herramienta de la lista cerrada (guardrail)."""
        if not hasattr(self._herramientas, nombre):
            return {"error": f"herramienta no permitida: {nombre}"}
        metodo = getattr(self._herramientas, nombre)
        if not callable(metodo) or nombre.startswith("_"):
            return {"error": f"herramienta no permitida: {nombre}"}
        return metodo(**argumentos)

    def responder(self, pregunta: str) -> str:
        mensajes = [{"role": "user", "content": pregunta}]
        tokens_total = 0
        texto = None
        with metricas.Cronometro() as c:
            for _ in range(6):  # tope de rondas herramienta-modelo
                respuesta = self._cliente.messages.create(
                    model=self._modelo,
                    max_tokens=config.MAX_TOKENS_RESPUESTA,
                    system=SISTEMA_ANTHROPIC,
                    tools=ESQUEMA_ANTHROPIC,
                    messages=mensajes,
                )
                tokens_total += (respuesta.usage.input_tokens
                                 + respuesta.usage.output_tokens)
                if respuesta.stop_reason != "tool_use":
                    texto = "".join(b.text for b in respuesta.content
                                    if b.type == "text")
                    break
                mensajes.append({"role": "assistant",
                                 "content": respuesta.content})
                resultados = []
                for bloque in respuesta.content:
                    if bloque.type != "tool_use":
                        continue
                    salida = self._ejecutar(bloque.name, bloque.input)
                    resultados.append({
                        "type": "tool_result",
                        "tool_use_id": bloque.id,
                        "content": str(salida),
                    })
                mensajes.append({"role": "user", "content": resultados})
        # La latencia solo está disponible al salir del cronómetro.
        metricas.registrar("agente", latencia_ms=c.ms,
                           herramienta=self.modo, tokens=tokens_total,
                           error="tope de rondas alcanzado" if texto is None else None)
        if texto is None:
            return "No he podido completar la consulta dentro del límite de pasos."
        return texto or RECHAZO_FUERA_DE_AMBITO


def crear_agente(trenes, pasos, alertas, directorio_protocolos=None):
    """Fábrica: Anthropic si está configurado; si no, reglas (0 EUR)."""
    herramientas = Herramientas(trenes, pasos, alertas,
                                directorio_protocolos)
    clave = config.ANTHROPIC_API_KEY or os.environ.get("ANTHROPIC_API_KEY", "")
    if config.MODO_AGENTE == "anthropic" and clave:
        return AgenteAnthropic(herramientas, clave, config.MODELO_ANTHROPIC)
    return AgenteReglas(herramientas)

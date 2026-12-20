"""Herramientas del agente: la única vía por la que consulta datos.

Guardrail estructural: el agente no lee los datos directamente, solo a
través de esta lista cerrada de herramientas, cada una con su métrica de
uso (petición y latencia).
"""

from . import metricas, rag


class Herramientas:
    """Acceso acotado a trenes, pasos, alertas y documentos."""

    def __init__(self, trenes, pasos, alertas, directorio_protocolos=None):
        self._trenes = trenes
        self._pasos = pasos
        self._alertas = alertas
        self._dir_docs = directorio_protocolos

    def consultar_trenes(self, texto=None):
        """Trenes cuyo origen, destino o producto contiene el texto dado."""
        with metricas.Cronometro() as c:
            if not texto:
                encontrados = self._trenes
            else:
                buscado = texto.lower()
                encontrados = [
                    t for t in self._trenes
                    if buscado in " ".join(str(t.get(campo) or "") for campo in
                                           ("origen", "destino", "producto",
                                            "codigo")).lower()
                ]
        metricas.registrar("herramienta", latencia_ms=c.ms,
                           herramienta="consultar_trenes")
        return encontrados

    def consultar_retrasos(self, umbral_min=15):
        """Trenes con retraso igual o superior al umbral, de mayor a menor."""
        with metricas.Cronometro() as c:
            con_retraso = [t for t in self._trenes
                           if t.get("retraso_min") is not None
                           and t["retraso_min"] >= umbral_min]
            con_retraso.sort(key=lambda t: t["retraso_min"], reverse=True)
        metricas.registrar("herramienta", latencia_ms=c.ms,
                           herramienta="consultar_retrasos")
        return con_retraso

    def consultar_incidencias(self):
        """Alertas activas generadas por las reglas de detección."""
        with metricas.Cronometro() as c:
            alertas = list(self._alertas)
        metricas.registrar("herramienta", latencia_ms=c.ms,
                           herramienta="consultar_incidencias")
        return alertas

    def consultar_pasos_estacion(self, estacion=None):
        """Pasos previstos por la estación (salidas y llegadas del tablero)."""
        with metricas.Cronometro() as c:
            pasos = self._pasos
        metricas.registrar("herramienta", latencia_ms=c.ms,
                           herramienta="consultar_pasos_estacion")
        return pasos

    def buscar_documentos(self, consulta):
        """Busca en la base documental y devuelve fragmentos con fuente."""
        with metricas.Cronometro() as c:
            resultado = rag.responder_con_fuentes(
                consulta, directorio=self._dir_docs)
        metricas.registrar("herramienta", latencia_ms=c.ms,
                           herramienta="buscar_documentos")
        return resultado


# Esquema de herramientas para la API de Anthropic (tool use). Misma lista
# cerrada: el modelo no puede llamar a nada fuera de ella.
ESQUEMA_ANTHROPIC = [
    {
        "name": "consultar_trenes",
        "description": "Lista trenes en circulación; filtra por texto en "
                       "origen, destino, producto o código.",
        "input_schema": {
            "type": "object",
            "properties": {"texto": {"type": "string"}},
        },
    },
    {
        "name": "consultar_retrasos",
        "description": "Trenes con retraso igual o superior al umbral en "
                       "minutos, ordenados de mayor a menor retraso.",
        "input_schema": {
            "type": "object",
            "properties": {"umbral_min": {"type": "integer", "default": 15}},
        },
    },
    {
        "name": "consultar_incidencias",
        "description": "Alertas activas: retrasos anómalos o severos y "
                       "trenes detenidos en vía.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "consultar_pasos_estacion",
        "description": "Salidas y llegadas previstas del tablero de la "
                       "estación de referencia.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "buscar_documentos",
        "description": "Busca protocolos ferroviarios en la base "
                       "documental; devuelve fragmentos con su fuente, que "
                       "debe citarse en la respuesta.",
        "input_schema": {
            "type": "object",
            "properties": {"consulta": {"type": "string"}},
            "required": ["consulta"],
        },
    },
]

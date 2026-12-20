"""Configuración del proyecto: rutas, umbrales y modo de datos.

Los secretos nunca van en el código: la clave de Anthropic se lee de la
variable de entorno ANTHROPIC_API_KEY (ver .env.example).
"""

import os
from pathlib import Path

# Raíz del proyecto (carpeta que contiene app/, datos/ y pruebas/).
RAIZ = Path(__file__).resolve().parent.parent

DATOS = RAIZ / "datos"
CAPTURA_FLOTA = DATOS / "muestra_flota_renfe_y_demo.json"
CAPTURA_TABLERO = DATOS / "muestra_tablero_ficticio.json"
DIR_PROTOCOLOS = DATOS / "protocolos"
FICHERO_METRICAS = DATOS / "metricas.jsonl"

# Modo de datos: "offline" usa las capturas guardadas; "tiempo_real" consulta
# la API. Por defecto offline: el desarrollo no necesita red ni consume cuota.
MODO_DATOS = os.environ.get("PEC_MODO_DATOS", "offline")
URL_API = "https://radardetrenes.com/api/v1"

# Regla de incidencias: retraso en minutos a partir del cual se genera alerta.
UMBRAL_INCIDENCIA_MIN = int(os.environ.get("PEC_UMBRAL_INCIDENCIA", "15"))
# Retraso a partir del cual la alerta se considera severa.
UMBRAL_SEVERO_MIN = 30

# Agente: si hay clave de Anthropic y PEC_AGENTE=anthropic, se usa la API;
# si no, el agente de reglas funciona sin coste (0 EUR).
MODO_AGENTE = os.environ.get("PEC_AGENTE", "reglas")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
MODELO_ANTHROPIC = os.environ.get("PEC_MODELO", "claude-haiku-4-5-20251001")
# Guardrail de coste: máximo de tokens de salida por llamada al modelo.
MAX_TOKENS_RESPUESTA = 800

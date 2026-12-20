"""Monitorización: registro de peticiones, latencias, errores y coste.

Cada evento se añade como una línea JSON a datos/metricas.jsonl. El panel
lee ese fichero y muestra el resumen. Registrar el coste lo hace visible;
no limita el gasto (el tope se impone fuera de la app).
"""

import json
import time
from datetime import datetime, timezone
from pathlib import Path

from . import config


def ahora_iso():
    return datetime.now(timezone.utc).isoformat()


def registrar(tipo, latencia_ms=None, herramienta=None, tokens=None,
              coste_eur=None, error=None, ruta=None):
    """Añade un evento de métrica al registro JSONL."""
    evento = {"ts": ahora_iso(), "tipo": tipo}
    if herramienta is not None:
        evento["herramienta"] = herramienta
    if latencia_ms is not None:
        evento["latencia_ms"] = round(latencia_ms, 1)
    if tokens is not None:
        evento["tokens"] = tokens
    if coste_eur is not None:
        evento["coste_eur"] = coste_eur
    if error is not None:
        evento["error"] = str(error)
    destino = Path(ruta) if ruta else config.FICHERO_METRICAS
    destino.parent.mkdir(parents=True, exist_ok=True)
    with open(destino, "a", encoding="utf-8") as f:
        f.write(json.dumps(evento, ensure_ascii=False) + "\n")
    return evento


def leer_eventos(ruta=None):
    """Lee todos los eventos registrados (lista vacía si no hay fichero)."""
    origen = Path(ruta) if ruta else config.FICHERO_METRICAS
    if not origen.exists():
        return []
    with open(origen, encoding="utf-8") as f:
        return [json.loads(linea) for linea in f if linea.strip()]


def resumen(ruta=None):
    """Resume el registro: conteos, latencia media, tokens y coste total."""
    eventos = leer_eventos(ruta)
    latencias = [e["latencia_ms"] for e in eventos if "latencia_ms" in e]
    errores = [e for e in eventos if "error" in e]
    return {
        "peticiones": len(eventos),
        "errores": len(errores),
        "latencia_media_ms": round(sum(latencias) / len(latencias), 1)
        if latencias else 0.0,
        "tokens_total": sum(e.get("tokens", 0) for e in eventos),
        "coste_total_eur": round(sum(e.get("coste_eur", 0) for e in eventos), 6),
    }


class Cronometro:
    """Mide la latencia de una operación con `with Cronometro() as c:`."""

    def __enter__(self):
        self.inicio = time.perf_counter()
        return self

    def __exit__(self, *exc):
        self.ms = (time.perf_counter() - self.inicio) * 1000
        return False

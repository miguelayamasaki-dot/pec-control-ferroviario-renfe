"""Detección de situaciones relevantes sobre la tabla limpia de trenes.

Reglas (configurables en config.py):
- retraso_min >= UMBRAL_SEVERO_MIN  -> alerta "Retraso severo"
- retraso_min >= UMBRAL_INCIDENCIA_MIN -> alerta "Retraso anómalo"
- velocidad_kmh == 0 (detenido, no ausente) -> alerta "Tren detenido en vía"

Un retraso desconocido (None) nunca genera alerta: no es un cero.
"""

from . import config


def generar_alertas(trenes):
    """Evalúa las reglas sobre cada tren y devuelve la lista de alertas."""
    alertas = []
    for tren in trenes:
        retraso = tren.get("retraso_min")
        velocidad = tren.get("velocidad_kmh")
        if retraso is not None and retraso >= config.UMBRAL_SEVERO_MIN:
            motivo = "Retraso severo"
        elif retraso is not None and retraso >= config.UMBRAL_INCIDENCIA_MIN:
            motivo = "Retraso anómalo"
        elif velocidad == 0:
            motivo = "Tren detenido en vía"
        else:
            continue
        alertas.append({
            "tren": tren.get("codigo") or tren.get("id"),
            "motivo": motivo,
            "retraso_min": retraso,
            "origen": tren.get("origen"),
            "destino": tren.get("destino"),
            "ts": tren.get("ts_captura"),
            "sintetico": tren.get("sintetico", False),
        })
    return alertas

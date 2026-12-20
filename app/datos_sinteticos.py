"""Anomalías simuladas para probar el centro de control sin gasto.

Genera copias modificadas de trenes reales con situaciones anómalas
(retrasos grandes, trenes detenidos). Todas llevan sintetico=True para no
mezclarse jamás con los datos reales.
"""

import copy
import random


def generar_anomalias(trenes, n=3, semilla=42):
    """Devuelve n trenes sintéticos con anomalías, marcados sintetico=True.

    Determinista con la semilla por defecto: las pruebas y las demos
    siempre ven las mismas anomalías.
    """
    azar = random.Random(semilla)
    candidatos = [t for t in trenes if t.get("velocidad_kmh") is not None]
    elegidos = azar.sample(candidatos, k=min(n, len(candidatos)))
    anomalias = []
    for i, tren in enumerate(elegidos):
        copia = copy.deepcopy(tren)
        copia["id"] = f"{copia['id']}-SIM{i}"
        copia["sintetico"] = True
        if i % 2 == 0:
            # Anomalía de retraso anómalo/severo.
            copia["retraso_min"] = azar.randint(20, 55)
        else:
            # Anomalía de tren detenido fuera de estación.
            copia["velocidad_kmh"] = 0
            copia["retraso_min"] = max(copia["retraso_min"] or 0, 18)
        anomalias.append(copia)
    return anomalias

"""Base de conocimiento documental (RAG) con cita obligatoria de fuente.

Los documentos de protocolo viven en datos/protocolos/*.md. La recuperación
es léxica (solape de términos), sin llamadas a APIs de embeddings: funciona
sin coste y sin red. Cada respuesta incluye el documento del que sale.
"""

import re
from pathlib import Path

from . import config

# Palabras vacías habituales en español, para puntuar el solape real.
VACIAS = {
    "el", "la", "los", "las", "de", "del", "en", "y", "o", "a", "un", "una",
    "que", "se", "es", "por", "con", "para", "al", "su", "sus", "como",
    "si", "no", "lo", "le", "les", "más", "cuando", "hay", "está", "son",
}


def cargar_documentos(directorio=None):
    """Carga los documentos Markdown: lista de (nombre, texto)."""
    carpeta = Path(directorio) if directorio else config.DIR_PROTOCOLOS
    docs = []
    for ruta in sorted(carpeta.glob("*.md")):
        docs.append((ruta.name, ruta.read_text(encoding="utf-8")))
    return docs


def fragmentar(texto):
    """Divide un documento en fragmentos (bloques separados por líneas
    en blanco), conservando su posición para citar."""
    return [bloque.strip() for bloque in re.split(r"\n\s*\n", texto)
            if bloque.strip()]


def terminos(texto):
    """Términos significativos de un texto, en minúsculas."""
    return {t for t in re.findall(r"[a-záéíóúñü]{3,}", texto.lower())
            if t not in VACIAS}


def buscar(consulta, k=3, directorio=None):
    """Devuelve los k fragmentos más relevantes como (fuente, fragmento,
    puntos). Solo entran resultados con al menos un término en común."""
    buscados = terminos(consulta)
    resultados = []
    for nombre, texto in cargar_documentos(directorio):
        for fragmento in fragmentar(texto):
            puntos = len(buscados & terminos(fragmento))
            if puntos:
                resultados.append((nombre, fragmento, puntos))
    resultados.sort(key=lambda r: r[2], reverse=True)
    return resultados[:k]


def responder_con_fuentes(consulta, k=3, directorio=None):
    """Respuesta fundamentada: fragmentos recuperados con su cita.

    Devuelve {"fragmentos": [...], "fuentes": [...]}; el agente debe citar
    siempre estas fuentes al usar esta información.
    """
    hallazgos = buscar(consulta, k=k, directorio=directorio)
    return {
        "fragmentos": [f for _, f, _ in hallazgos],
        "fuentes": sorted({nombre for nombre, _, _ in hallazgos}),
    }

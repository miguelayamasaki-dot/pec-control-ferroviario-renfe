"""Panel del centro de control ferroviario (Streamlit).

Ejecutar:  streamlit run app/panel.py

Cinco vistas sobre las tablas limpias: estado de la red (mapa), retrasos,
incidencias, consulta en lenguaje natural y monitorización. Por defecto
funciona offline con las capturas guardadas y el agente de reglas (0 EUR).
"""

import pandas as pd
import streamlit as st

try:
    from . import (alertas, agente, config, datos_sinteticos, ingesta,
                   limpieza, metricas)
except ImportError:  # streamlit ejecuta este archivo como script suelto
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from app import (alertas, agente, config, datos_sinteticos, ingesta,
                     limpieza, metricas)


def cargar_datos():
    """Ingesta + limpieza + anomalías simuladas + alertas."""
    datos_ficticios = config.MODO_DATOS != "tiempo_real"
    trenes = limpieza.limpiar_flota(ingesta.obtener_flota())
    pasos = limpieza.limpiar_tablero(ingesta.obtener_tablero(),
                                      sintetico=datos_ficticios)
    sinteticos = ([] if datos_ficticios else
                  datos_sinteticos.generar_anomalias(trenes))
    todos = trenes + sinteticos
    return todos, pasos, alertas.generar_alertas(todos)


def main():
    st.set_page_config(page_title="Centro de control ferroviario",
                       layout="wide")
    st.title("Centro de control ferroviario")
    st.caption(f"Modo de datos: {config.MODO_DATOS} · "
               f"Agente: {config.MODO_AGENTE if config.ANTHROPIC_API_KEY else 'reglas'} · "
               "Documento de trabajo de la PEC, no la entrega final")

    if config.MODO_DATOS != "tiempo_real":
        st.info("Modo local: posiciones reales de Renfe sin retraso informado. "
                "El tablero y las filas marcadas como sintéticas son de demostración.")

    trenes, pasos, lista_alertas = cargar_datos()

    pestanas = st.tabs(["Estado de la red", "Retrasos", "Incidencias",
                        "Consulta", "Monitorización"])

    with pestanas[0]:
        st.subheader("Estado de la red")
        df = pd.DataFrame(trenes)
        if not df.empty:
            df["color"] = df["retraso_min"].apply(
                lambda r: "rojo" if r is not None and r >= 15 else
                ("ámbar" if r is not None and r >= 5 else "verde"))
            st.map(df.dropna(subset=["lat", "lon"])[["lat", "lon"]])
            st.dataframe(df[["codigo", "producto", "origen", "destino",
                             "proxima_parada", "retraso_min",
                             "velocidad_kmh", "color", "sintetico"]],
                         use_container_width=True)

    with pestanas[1]:
        st.subheader("Retrasos")
        umbral = st.slider("Umbral de retraso (min)", 0, 60,
                           config.UMBRAL_INCIDENCIA_MIN)
        con_retraso = [t for t in trenes
                       if t.get("retraso_min") is not None
                       and t["retraso_min"] >= umbral]
        con_retraso.sort(key=lambda t: t["retraso_min"], reverse=True)
        st.dataframe(pd.DataFrame(con_retraso)[
            ["codigo", "producto", "origen", "destino", "retraso_min",
             "sintetico"]], use_container_width=True)

    with pestanas[2]:
        st.subheader("Incidencias y alertas")
        if lista_alertas:
            st.dataframe(pd.DataFrame(lista_alertas),
                         use_container_width=True)
        else:
            st.info("No hay incidencias activas.")

    with pestanas[3]:
        st.subheader("Consulta en lenguaje natural")
        pregunta = st.text_input("Pregunta sobre la red ferroviaria")
        if pregunta:
            agente_activo = agente.crear_agente(trenes, pasos, lista_alertas)
            st.markdown(agente_activo.responder(pregunta))
            st.caption(f"Agente en modo {agente_activo.modo}")
        else:
            st.caption("Ejemplos: ¿qué trenes llevan más retraso?, "
                       "¿hay incidencias?, ¿qué dice el protocolo de retrasos?")

    with pestanas[4]:
        st.subheader("Monitorización")
        st.json(metricas.resumen())
        st.caption("Registrar el coste lo hace visible; no limita el gasto.")


if __name__ == "__main__":
    main()

"""Centro de control ferroviario con IA agéntica (PEC Programación, Máster IA UCJC).

Paquete principal. Módulos:
- config: rutas y constantes del proyecto.
- ingesta: lectura de la API o de capturas JSON locales (modo offline).
- limpieza: normalización de los datos crudos a tablas limpias.
- datos_sinteticos: generación de anomalías simuladas marcadas.
- alertas: reglas de detección de situaciones relevantes.
- rag: base de conocimiento documental con cita de fuente.
- herramientas: herramientas que el agente puede usar.
- agente: agente de IA (Anthropic si hay clave; modo reglas sin coste si no).
- metricas: registro de peticiones, latencias, errores y coste.
- panel: interfaz Streamlit (se ejecuta con `streamlit run app/panel.py`).
"""

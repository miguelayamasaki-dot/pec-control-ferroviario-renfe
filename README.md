# Centro de control ferroviario (PEC - documento de trabajo)

Prototipo académico de un panel de control ferroviario. En el modo local
combina posiciones oficiales de Renfe con datos de demostración, detecta
retrasos e incidencias con reglas y
responde consultas mediante un agente. No es una herramienta operativa.

Este repositorio es el componente técnico de la PEC. La memoria
explicativa se redacta aparte.

## Qué hace

1. **Ingesta**: lee una muestra mixta y un tablero ficticio sin red por defecto; el modo en
   directo consulta la flota de larga distancia y el tablero de Atocha.
2. **Limpieza y validación**: descarta coordenadas fuera de la península,
   retrasos negativos o irreales, velocidades fuera de rango, y normaliza
   códigos de tren (reglas en `datos/protocolos/protocolo_datos.md`).
3. **Datos simulados**: genera anomalías de prueba marcadas como
   `sintetico` para probar las alertas sin esperar a una incidencia real.
4. **Alertas**: reglas de retraso anómalo (>= 15 min), severo (>= 30 min)
   y tren detenido en vía.
5. **Agente con guardrails**: responde solo sobre la red ferroviaria,
   usa una lista cerrada de herramientas, limita tokens por respuesta y
   cita la fuente cuando usa la base documental (RAG sobre
   `datos/protocolos/`). Dos modos: `reglas` (determinista, 0 EUR) y
   `anthropic` (modelo de Anthropic con tool use).
6. **Métricas**: registra cada petición con latencia, herramienta,
   tokens y coste. Registrar no limita el gasto: el límite real se
   configura en la consola de Anthropic.

## Requisitos

- Python 3.10 o superior. Hay instrucciones para macOS, Linux y Windows (PowerShell).
- La primera instalación (`pip install`) sí necesita conexión.
- Después, el panel funciona sin conexión en modo offline con las
  muestras locales incluidas en `datos/`. Excepción: el mapa base de la vista
  Estado de la red carga sus teselas de Carto por red; sin conexión se
  ven los puntos de los trenes sin la geografía de fondo (las demás
  vistas funcionan igual).

## Instalación y ejecución

Abre una terminal en la carpeta raíz del proyecto, donde están `requirements.txt` y `app/`.

### macOS y Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app/panel.py
```

### Windows (PowerShell)

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app/panel.py
```

Si no tienes el lanzador `py`, usa `python -m venv .venv` en la primera línea. Comprueba que ese comando usa Python 3.10 o superior. Puedes usar el Python de `.venv` directamente: no necesitas activar el entorno ni cambiar la política de ejecución de PowerShell. Los comandos de Windows no se han probado en ese sistema.

Abre la URL local que indique Streamlit (normalmente http://localhost:8501). El panel tiene cinco pestañas: Estado de la red (mapa), Retrasos, Incidencias, Consulta y Monitorización.

## Pruebas

Usa el mismo Python del entorno virtual, desde la raíz del proyecto:

```bash
# macOS y Linux
.venv/bin/python -m pytest pruebas/ -q
```

```powershell
# Windows (PowerShell)
.\.venv\Scripts\python.exe -m pytest pruebas/ -q
```

Las pruebas no necesitan red ni clave de Anthropic: usan las muestras locales de `datos/`, el agente de reglas y un cliente Anthropic simulado.

## Datos en directo

Por defecto `PEC_MODO_DATOS=offline` lee dos archivos locales:

- **Flota:** 144 posiciones GPS, capturadas el 20 de diciembre de 2026 a
  las 14:07:11 CET (13:07:11 UTC), y 8 trenes ficticios marcados como tales.
  Origen de los datos reales: **Renfe Operadora**, [ficha oficial del
  recurso](https://data.renfe.com/dataset/posicion-vehiculos-av-ld-md/resource/dec31ddc-dcd4-4834-9907-70824c87e1bf),
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) y [condiciones
  de reutilización de Renfe](https://data.renfe.com/legal). Adaptación de
  GTFS-RT al esquema de la aplicación: se conservan código y posición GPS
  junto con la marca temporal original. El recurso no da velocidad ni
  retraso: ambos quedan como desconocidos en los registros reales. Las
  alertas de la muestra proceden de trenes ficticios, no de Renfe.
- **Tablero:** salidas y llegadas totalmente ficticias, etiquetadas como
  simulación; no corresponde al tablero real de Atocha.

Con `PEC_MODO_DATOS=tiempo_real`, el programa consulta la API pública de
[RadarDeTrenes](https://radardetrenes.com), intermediario de fuentes de
[Renfe Operadora](https://data.renfe.com/) y [ADIF](https://www.adif.es/).
Consulta sus [condiciones y atribución](https://radardetrenes.com/docs) y
[licencias y fuentes](https://radardetrenes.com/sobre) antes de cualquier
reutilización. La licencia CC BY 4.0 de RadarDeTrenes cubre su propia
elaboración, no las fuentes originales ni la cartografía de terceros. El
repositorio no redistribuye las capturas de RadarDeTrenes. Este proyecto no está
respaldado por Renfe, ADIF ni RadarDeTrenes.

## Activar el agente de Anthropic (opcional, con coste; ejemplo para macOS con zsh)

1. No actives este modo hasta confirmar el presupuesto y comprobar el límite
   aplicable en Claude Console. En esta configuración, el uso de la API se gestiona y factura por separado en Claude Console.
2. En macOS con zsh, activa el entorno con `source .venv/bin/activate` e instala el SDK:
   `python -m pip install 'anthropic>=0.40'`.
3. Usa una clave de la API de Anthropic en la variable de entorno
   `ANTHROPIC_API_KEY`. En el shell zsh de macOS, introdúcela sin mostrarla:

   ```zsh
   read -rs 'ANTHROPIC_API_KEY?Clave API de Anthropic (oculta): '
   export ANTHROPIC_API_KEY
   PEC_AGENTE=anthropic PEC_MODO_DATOS=offline python -m streamlit run app/panel.py
   ```

   No pegues la clave en el chat, en un comando guardado o en GitHub. El
   proyecto no carga automáticamente `.env`. Al terminar y detener el panel,
   ejecuta `unset ANTHROPIC_API_KEY` en esa misma terminal.
4. En «Consulta», verifica que dice «Agente en modo anthropic», que la
   respuesta documental cita el archivo recuperado y que Monitorización
   registra tokens. El panel no calcula el coste de Anthropic: un 0 aquí
   no equivale a una llamada gratis. Comprueba el coste en Claude Console.

El modo predeterminado sigue siendo `reglas` (sin coste de API).

## Estructura

```
app/            código del panel (ingesta, limpieza, alertas, RAG,
                herramientas, agente, métricas, panel Streamlit)
datos/          muestras locales y protocolos de la base documental
pruebas/        pruebas unitarias de cada componente
```

## Pruebas y límites

La versión pública pasó 49 pruebas automatizadas y una prueba del panel en Linux. Se verificó una consulta real con Claude: eligió la herramienta de búsqueda y citó los protocolos recuperados. En macOS se probó la versión inicial en modo local, no esta copia pública. Las posiciones guardadas son datos oficiales de Renfe; el tablero y las alertas de ejemplo son simulados. No se verificó la API ferroviaria en directo en esta versión.

# Protocolo de calidad de datos del panel

Documento de trabajo del panel de control ferroviario de la PEC. No es un
documento oficial de ningún operador.

## Limpieza obligatoria

Los datos crudos de la API no entran directamente en las tablas. Antes se
aplican estas reglas: coordenadas fuera de la península se descartan,
retrasos negativos se fijan a cero, retrasos irreales (más de 12 horas) se
descartan, velocidades fuera de rango (0-350 km/h) se descartan, y los
códigos de tren se normalizan a mayúsculas sin espacios.

## Campos críticos

Un tren sin código o sin retraso válido no genera alertas: las reglas de
detección solo actúan sobre campos críticos presentes. Los trenes con
fijación sintética de posición (fixSource synthetic) se muestran en el
mapa pero se distinguen en las tablas.

## Persistencia

Las tablas limpias se guardan en disco con la hora de la consulta para
poder reconstruir el estado de la red en un momento dado. Las capturas
originales de la API se conservan sin modificar en la carpeta de datos.

## Datos simulados

Las anomalías de prueba se generan aparte y van marcadas con el campo
sintetico. Nunca se mezclan con datos reales sin esa marca, para que las
pruebas no contaminen las alertas reales ni el panel final.

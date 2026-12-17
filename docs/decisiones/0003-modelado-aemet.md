%md
# 0003 - Reglas de modelado de AEMET

- **Fecha:** 2026-12-15
- **Estado:** Aceptada

## Contexto
Exploración (`exploracion/04_explorar_aemet`) con el inventario de estaciones y la
primera quincena de julio de 2026 (926 estaciones en el inventario, 848 con datos),
y metadatos oficiales (`docs/fuentes/`):

- **Dos conjuntos de datos:** inventario de estaciones y climatologías diarias.
- **API en dos pasos:** la respuesta trae una URL firmada que caduca en unos minutos.
  Límite de 40 peticiones por minuto. Con todas las estaciones, máximo unos 15 días
  por petición. Errores 5xx intermitentes observados.
- **Retraso de publicación de unos 4 días** (datos validados).
- **Ficheros en codificación ISO-8859-15**, no UTF-8.
- **Números como texto con coma decimal** (`36,8`), aunque los metadatos dicen `float`.
- **Valores especiales:** en precipitación, `Ip` (inferior a 0,1 mm) y `Acum`
  (acumulada); en intensidad de precipitación, `-0,3` como valor centinela;
  en dirección del viento, `99` (variable) y `88` (sin dato).
- **Horas en UTC;** las de presión, redondeadas a la hora entera (`24` = medianoche
  al final del día); `Varias` cuando el extremo se repite.
- **La precipitación se mide de 07 a 07**, no de medianoche a medianoche.
- **Nombres de provincia incoherentes** dentro de AEMET (`BALEARES` / `ILLES BALEARS`;
  `SANTA CRUZ DE TENERIFE` / `STA. CRUZ DE TENERIFE`) y distintos de los de MoMo
  (sin tildes, otro orden de palabras).
- **Estaciones a altitudes muy distintas** dentro de una misma provincia
  (p. ej., Puerto de Navacerrada, a 1.892 m, en Madrid).
- **Los nombres de campo de los metadatos** (`hrmedia`) difieren de los reales (`hrMedia`).
- **Licencia:** uso autorizado citando a AEMET como autora.

## Decisión
1. **Bronze:** dos tablas (estaciones y diarios) en carpetas separadas; JSON multilínea,
   codificación ISO-8859-15 y todo como texto.
2. **Expectation de formato en bronze:** cada valor numérico debe ser un número (tras
   cambiar la coma por punto) o un valor especial conocido (`Ip`, `Acum`); cualquier
   otro, aviso.
3. **Silver de diarios, solo los campos útiles para la pregunta:** `tmax`, `tmin`,
   `tmed`, `hrMedia`, `hrMax`, `hrMin`, `prec` y `velmedia`. El resto sigue en bronze.
4. **Precipitación:** `Ip` → 0,0 con la marca `prec_inapreciable`; `Acum` → nulo con la
   marca `prec_acumulada` (la cantidad se incluye en un total posterior).
5. **Provincias:** tabla de correspondencia (variantes de nombre de AEMET → código INE),
   para cruzar con MoMo por código y nunca por nombre.
6. **La provincia de cada estación sale del inventario**, que es la fuente de referencia.
7. **Coordenadas** convertidas de grados-minutos-segundos a grados decimales.
8. **Se aplaza** la decisión de qué estaciones representan a cada provincia: se tomará
   en gold, con datos.
9. **Tipos:** los 8 campos de silver como DECIMAL(5,1). Verificado: como máximo 1 decimal
   (la humedad llega como entero). El tamaño cubre extremos que no aparecen en la muestra
   de julio: temperaturas negativas y precipitaciones torrenciales.

## Alternativas consideradas
- **Llevar todos los campos a silver:** coste de limpieza (horas, centinelas, códigos de
  dirección) sin uso en el análisis.
- **Cruzar por nombre de provincia:** imposible sin una correspondencia explícita.
- **Media simple de todas las estaciones de una provincia:** sesgada por la altitud.

## Consecuencias
- (+) Silver solo contiene campos limpios y con uso.
- (+) Los valores no previstos se detectan en bronze en lugar de perderse.
- (−) La tabla de correspondencia de provincias se mantiene a mano.
- (−) Los últimos ~4 días tendrán mortalidad sin temperatura; se marcarán en gold.
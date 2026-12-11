# 0002 - Reglas de modelado de MoMo en silver

- **Fecha:** 2026-12-09
- **Estado:** Aceptada

## Contexto
La exploración (`exploracion/01_explorar_momo`) y la comparación de descargas
(`exploracion/02_comparar_descargas_momo`) mostraron que:

- Cada fila es una combinación ámbito × sexo × grupo de edad × fecha de defunción,
  publicada en una descarga concreta.
- El código INE se repite entre niveles: `1` es Andalucía (ccaa) y Araba/Álava
  (provincia). Además, llega sin el cero inicial.
- En el nivel nacional, `cod_ambito` y `cod_ine_ambito` son nulos. En SQL, nulo = nulo
  no es verdadero: un cruce con `==` pierde esas filas (104.472 por descarga) sin error.
- Todas las medidas, incluidos q01 y q99, tienen hasta 2 decimales (verificado en todas las filas).
- En 98.292 filas, defunciones_observadas viene vacía en origen: grupo de 0 a 14 años en provincias pequeñas, entre 2015 y 2019, a menudo años completos.
- Los totales ("all", "+65") no siempre coinciden con la suma de sus partes.
- Entre las descargas del 2 y del 9 de diciembre de 2026 cambian 39.767 filas (0,53%),
  todas de 2026:
  - **Últimos 30 días:** dominan los cambios en observadas (media 2,53; máx. 130,91),
    por notificaciones atrasadas.
  - **Resto de 2026:** dominan los cambios en esperadas base y atribuibles (recálculo
    del modelo); las observadas apenas cambian (media 0,45; máx. 3,19).

## Decisión
1. **Clave:** (`ambito`, `cod_ine_norm`, `cod_sexo`, `cod_gedad`, `fecha_defuncion`).
2. **Códigos normalizados** en columnas nuevas (bronze conserva los originales):
   - `cod_ine_norm`: dos dígitos (`1` → `01`); nivel nacional: `00`.
   - `cod_ambito_norm`: código ISO; nivel nacional: `ES`.
3. **Tipos:** `fecha_defuncion` como DATE; Todas las medidas, incluidos q01 y q99, como DECIMAL(10,2).
4. **Agregados:** nunca se recalculan sumando filas; se usa la fila publicada por MoMo
   para cada nivel. La coherencia entre totales y partes se vigila con un control aparte.
5. **Datos revisables**, calculados respecto a `fecha_descarga` (no a la fecha de
   ejecución), para que reprocesar dé siempre el mismo resultado:
   - `observadas_provisional`: fecha de defunción dentro de los 30 días anteriores
     a la descarga.
   - `estimacion_revisable`: fecha de defunción del mismo año que la descarga.
6. **Calidad:** Calidad: en bronze, expectations de formato; en silver, de disponibilidad y de reglas de negocio, que ignoran los nulos. Cada expectation mide una sola cosa.
7. **Las observadas vacías en origen se mantienen nulas**: no se imputan ceros, porque un dato no publicado no equivale a ninguna defunción.

## Alternativas consideradas
- **Dejar nulos los códigos nacionales:** obliga a usar `eqNullSafe` en cada cruce;
  un olvido pierde filas sin ningún error.
- **Defunciones como DOUBLE:** introduce artefactos de coma flotante en sumas
  y comparaciones.
- **Una única marca `es_provisional`:** no distingue las correcciones de notificación
  (semanas) del recálculo del modelo (año en curso).
- **Ingerir solo una ventana de fechas reciente:** arriesgado mientras no sepamos si
  MoMo recalcula el año anterior al cambiar de año.
- **Imputar 0 a las observadas vacías**: confundiría 'dato no publicado' con 'ninguna defunción'.

## Consecuencias
- (+) Cruces seguros con `==` y cifras idénticas a las oficiales.
- (+) Marcas de revisión reproducibles y justificadas con datos.
- (−) `00` es una convención propia (`ES` sí es el código ISO oficial de España),
  documentada aquí.
- (−) Las ventanas se basan en una sola comparación de descargas; se revisarán con
  más descargas, en particular en enero (ver issue).
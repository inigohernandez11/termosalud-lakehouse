from pyspark import pipelines as dp

# Ver docs/decisiones/0004-cdc-momo.md
CLAVE = ["ambito", "cod_ine_norm", "cod_sexo", "cod_gedad", "fecha_defuncion"]

MEDIDAS = [
    "defunciones_observadas",
    "defunciones_estimadas_base",
    "defunciones_estimadas_base_q01",
    "defunciones_estimadas_base_q99",
    "defunciones_atrib_exc_temp",
    "defunciones_atrib_def_temp",
]

# Cambian en cada descarga aunque los datos no cambien: no se guardan en el historial
COLUMNAS_VOLATILES = ["fecha_descarga", "_fichero_origen", "observadas_provisional", "estimacion_revisable"]


# --- SCD tipo 1: la versión vigente de cada combinación ---
dp.create_streaming_table(
    name="silver.momo_actual",
    comment="MoMo, versión vigente de cada combinación (SCD tipo 1), con las marcas de la última descarga.",
    table_properties={"quality": "silver"},
)

dp.create_auto_cdc_flow(
    target="silver.momo_actual",
    source="silver.momo_limpio",
    keys=CLAVE,
    sequence_by="fecha_descarga",
    stored_as_scd_type=1,
)


# --- SCD tipo 2: todas las versiones, con su periodo de validez ---
dp.create_streaming_table(
    name="silver.momo_historico",
    comment="MoMo, historial de revisiones (SCD tipo 2). Solo hay versión nueva cuando cambia alguna medida.",
    table_properties={"quality": "silver"},
)

dp.create_auto_cdc_flow(
    target="silver.momo_historico",
    source="silver.momo_limpio",
    keys=CLAVE,
    sequence_by="fecha_descarga",
    stored_as_scd_type=2,
    except_column_list=COLUMNAS_VOLATILES,
    track_history_column_list=MEDIDAS,
)
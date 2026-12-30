from pyspark import pipelines as dp
from pyspark.sql import functions as F

# Ver docs/decisiones/0003-modelado-aemet.md (puntos 3, 4 y 9)
CLAVE = ["indicativo", "fecha"]
CAMPOS = ["tmax", "tmin", "tmed", "hrMedia", "hrMax", "hrMin", "velmedia"]  # prec va aparte


def a_decimal(columna):
    """'36,8' -> 36.8 como DECIMAL(5,1). Si no es un número, nulo."""
    return F.expr(f"try_cast(replace({columna}, ',', '.') AS DECIMAL(5,1))")


# Tabla limpia: todas las descargas, con tipos reales (igual que silver.momo_limpio)
@dp.table(
    name="silver.aemet_diarios_limpio",
    comment="Climatologías diarias de AEMET limpias: una fila por estación, día y descarga. Ocho campos como DECIMAL(5,1).",
    table_properties={"quality": "silver"},
)
@dp.expect_or_drop("clave_valida", "indicativo IS NOT NULL AND fecha IS NOT NULL")
@dp.expect("tmax_mayor_o_igual_que_tmin", "tmax IS NULL OR tmin IS NULL OR tmax >= tmin")
@dp.expect("humedad_entre_0_y_100", "hrMedia IS NULL OR hrMedia BETWEEN 0 AND 100")
@dp.expect("precipitacion_no_negativa", "prec IS NULL OR prec >= 0")
def aemet_diarios_limpio():
    prec = F.col("prec")
    return spark.readStream.table("bronze.aemet_diarios_raw").select(
        "indicativo",
        F.expr("try_to_date(fecha, 'yyyy-MM-dd')").alias("fecha"),
        *[a_decimal(c).alias(c) for c in CAMPOS],
        F.when(prec == "Ip", F.lit(0).cast("decimal(5,1)"))
         .when(prec == "Acum", F.lit(None).cast("decimal(5,1)"))
         .otherwise(a_decimal("prec"))
         .alias("prec"),
        prec.eqNullSafe("Ip").alias("prec_inapreciable"),
        prec.eqNullSafe("Acum").alias("prec_acumulada"),
        "fecha_descarga",
        "_fichero_origen",
    )


# Valor vigente de cada estación y día (SCD tipo 1)
dp.create_streaming_table(
    name="silver.aemet_diarios_actual",
    comment="Climatologías diarias de AEMET: valor vigente por estación y día (SCD tipo 1).",
    table_properties={"quality": "silver"},
)

dp.create_auto_cdc_flow(
    target="silver.aemet_diarios_actual",
    source="silver.aemet_diarios_limpio",
    keys=CLAVE,
    sequence_by="fecha_descarga",
    stored_as_scd_type=1,
)

# Columnas cuyo cambio crea una versión nueva en el historial:
# los 8 campos medidos y las dos marcas de precipitación
CAMPOS_HISTORIAL = CAMPOS + ["prec", "prec_inapreciable", "prec_acumulada"]

# Historial de correcciones de AEMET (SCD tipo 2).
# Decidido con el criterio fijado antes de medir (notebook 07 y decisión 0005).
dp.create_streaming_table(
    name="silver.aemet_diarios_historico",
    comment="Climatologías diarias de AEMET: historial de correcciones (SCD tipo 2). Solo hay versión nueva cuando cambia algún campo medido.",
    table_properties={"quality": "silver"},
)

dp.create_auto_cdc_flow(
    target="silver.aemet_diarios_historico",
    source="silver.aemet_diarios_limpio",
    keys=CLAVE,
    sequence_by="fecha_descarga",
    stored_as_scd_type=2,
    except_column_list=["fecha_descarga", "_fichero_origen"],
    track_history_column_list=CAMPOS_HISTORIAL,
)
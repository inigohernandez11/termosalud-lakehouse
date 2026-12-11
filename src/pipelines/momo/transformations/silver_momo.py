from pyspark import pipelines as dp
from pyspark.sql import functions as F

# Ver docs/decisiones/0002-modelado-momo.md
DIAS_OBSERVADAS_PROVISIONALES = 30

MEDIDAS = [
    "defunciones_observadas",
    "defunciones_estimadas_base",
    "defunciones_estimadas_base_q01",
    "defunciones_estimadas_base_q99",
    "defunciones_atrib_exc_temp",
    "defunciones_atrib_def_temp",
]


def convertir(columna, tipo):
    """Convierte texto al tipo indicado. Si no puede, devuelve nulo en vez de fallar."""
    return F.expr(f"try_cast({columna} AS {tipo})").alias(columna)


@dp.table(
    name="silver.momo_limpio",
    comment="MoMo limpio: tipos, códigos normalizados y marcas de datos revisables. Una fila por combinación y descarga.",
    table_properties={"quality": "silver"},
)
@dp.expect("ambito_valido", "ambito IN ('nacional', 'ccaa', 'provincia')")
@dp.expect("sexo_valido", "cod_sexo IN ('1', '6', 'all')")
@dp.expect("edad_valida", "cod_gedad IN ('all', '+65', '0-14', '15-44', '45-64', '65-74', '75-84', '+85')")
@dp.expect("fecha_convertida", "fecha_defuncion IS NOT NULL")
@dp.expect("observadas_informadas", "defunciones_observadas IS NOT NULL")
@dp.expect("esperadas_informadas", "defunciones_estimadas_base IS NOT NULL")
@dp.expect(
    "defunciones_no_negativas",
    "(defunciones_observadas IS NULL OR defunciones_observadas >= 0) "
    "AND (defunciones_estimadas_base IS NULL OR defunciones_estimadas_base >= 0)",
)
@dp.expect(
    "intervalo_coherente",
    "defunciones_estimadas_base_q01 IS NULL OR defunciones_estimadas_base_q99 IS NULL "
    "OR defunciones_estimadas_base_q01 <= defunciones_estimadas_base_q99",
)
def momo_limpio():
    es_nacional = F.col("ambito") == "nacional"

    return (
        spark.readStream.table("momo_raw")
        .select(
            "ambito",
            F.when(es_nacional, F.lit("ES")).otherwise(F.col("cod_ambito")).alias("cod_ambito_norm"),
            F.when(es_nacional, F.lit("00")).otherwise(F.lpad("cod_ine_ambito", 2, "0")).alias("cod_ine_norm"),
            F.when(es_nacional, F.lit("España")).otherwise(F.col("nombre_ambito")).alias("nombre_ambito"),
            "cod_sexo", "nombre_sexo",
            "cod_gedad", "nombre_gedad",
            F.expr("try_to_date(fecha_defuncion)").alias("fecha_defuncion"),
            *[convertir(m, "DECIMAL(10,2)") for m in MEDIDAS],
            "fecha_descarga",
            "_fichero_origen",
        )
        .withColumn(
            "observadas_provisional",
            F.col("fecha_defuncion") >= F.date_sub("fecha_descarga", DIAS_OBSERVADAS_PROVISIONALES),
        )
        .withColumn(
            "estimacion_revisable",
            F.year("fecha_defuncion") == F.year("fecha_descarga"),
        )
        .withColumn(
            "defunciones_exceso",
            F.col("defunciones_observadas") - F.col("defunciones_estimadas_base"),
        )
    )
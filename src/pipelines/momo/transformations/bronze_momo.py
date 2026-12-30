from pyspark import pipelines as dp
from pyspark.sql import functions as F

# Más adelante lo parametrizaremos para que cambie entre dev, test y prod
RUTA_MOMO = "/Volumes/termosalud_dev/landing/raw/momo/"

MEDIDAS = [
    "defunciones_observadas",
    "defunciones_estimadas_base",
    "defunciones_estimadas_base_q01",
    "defunciones_estimadas_base_q99",
    "defunciones_atrib_exc_temp",
    "defunciones_atrib_def_temp",
]

# Si el valor viene informado, debe poder convertirse a número (ver docs/decisiones/0002)
FORMATO_VALIDO = {
    f"{m}_formato_valido": f"{m} IS NULL OR try_cast({m} AS DECIMAL(10,2)) IS NOT NULL"
    for m in MEDIDAS
}


@dp.table(
    name="momo_raw",
    comment="MoMo (ISCIII) en bruto: una copia completa por descarga, columnas como texto.",
        # Decisión 0006: los CSV antiguos se borran del volume, así que un full refresh no debe vaciar bronze
    table_properties={"quality": "bronze", "pipelines.reset.allowed": "false"},
)
@dp.expect("fecha_descarga_informada", "fecha_descarga IS NOT NULL")
@dp.expect_all(FORMATO_VALIDO)
def momo_raw():
    return (
        spark.readStream
        .format("cloudFiles")
        .option("cloudFiles.format", "csv")
        .option("header", "true")
        .load(RUTA_MOMO)
        .select(
            "*",
            F.col("_metadata.file_path").alias("_fichero_origen"),
            F.col("_metadata.file_modification_time").alias("_fecha_fichero"),
            F.current_timestamp().alias("_ingestado_en"),
            F.col("_metadata.file_size").alias("_tamano_fichero"),
        )
        .withColumn(
            "fecha_descarga",
            F.to_date(F.regexp_extract("_fichero_origen", r"fecha_descarga=(\d{4}-\d{2}-\d{2})", 1)),
        )
    )
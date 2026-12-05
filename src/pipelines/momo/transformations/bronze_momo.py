from pyspark import pipelines as dp
from pyspark.sql import functions as F

# Más adelante lo parametrizaremos para que cambie entre dev, test y prod
RUTA_MOMO = "/Volumes/termosalud_dev/landing/raw/momo/"


@dp.table(
    name="momo_raw",
    comment="MoMo (ISCIII) en bruto: una copia completa por descarga, columnas como texto.",
    table_properties={"quality": "bronze"},
)
@dp.expect("fecha_descarga_informada", "fecha_descarga IS NOT NULL")
def momo_raw():
    return (
        spark.readStream
        .format("cloudFiles")                     # Auto Loader
        .option("cloudFiles.format", "csv")
        .option("header", "true")
        .load(RUTA_MOMO)
        .select(
            "*",
            F.col("_metadata.file_path").alias("_fichero_origen"),
            F.col("_metadata.file_modification_time").alias("_fecha_fichero"),
            F.current_timestamp().alias("_ingestado_en"),
            F.col("_metadata.file_size").alias("_tamano_fichero")
        )
        .withColumn(
            "fecha_descarga",
            F.to_date(F.regexp_extract("_fichero_origen", r"fecha_descarga=(\d{4}-\d{2}-\d{2})", 1)),
        )
    )
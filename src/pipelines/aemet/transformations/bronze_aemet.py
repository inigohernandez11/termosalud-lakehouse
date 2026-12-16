from pyspark import pipelines as dp
from pyspark.sql import functions as F

# Más adelante lo parametrizaremos para que cambie entre dev, test y prod
RUTA_AEMET = "/Volumes/termosalud_dev/landing/raw/aemet"

# Campos que pasarán a silver (ver docs/decisiones/0003-modelado-aemet.md)
CAMPOS_NUMERICOS = ["tmax", "tmin", "tmed", "hrMedia", "hrMax", "hrMin", "velmedia"]

# Si el valor viene informado, debe ser un número (con coma o punto decimal)
FORMATO_VALIDO = {
    f"{c}_formato_valido": f"{c} IS NULL OR try_cast(replace({c}, ',', '.') AS DOUBLE) IS NOT NULL"
    for c in CAMPOS_NUMERICOS
}
# La precipitación admite además sus dos valores especiales
FORMATO_VALIDO["prec_formato_valido"] = (
    "prec IS NULL OR prec IN ('Ip', 'Acum') "
    "OR try_cast(replace(prec, ',', '.') AS DOUBLE) IS NOT NULL"
)


def leer_json_aemet(subcarpeta):
    """Lee con Auto Loader los JSON de AEMET de una subcarpeta y añade trazabilidad."""
    return (
        spark.readStream
        .format("cloudFiles")
        .option("cloudFiles.format", "json")
        .option("multiLine", "true")
        .option("encoding", "ISO-8859-15")
        .load(f"{RUTA_AEMET}/{subcarpeta}/")
        .select(
            "*",
            F.col("_metadata.file_path").alias("_fichero_origen"),
            F.col("_metadata.file_modification_time").alias("_fecha_fichero"),
            F.col("_metadata.file_size").alias("_tamano_fichero"),
            F.current_timestamp().alias("_ingestado_en"),
        )
        .withColumn(
            "fecha_descarga",
            F.to_date(F.regexp_extract("_fichero_origen", r"fecha_descarga=(\d{4}-\d{2}-\d{2})", 1)),
        )
    )


@dp.table(
    name="aemet_estaciones_raw",
    comment="Inventario de estaciones de AEMET en bruto: una copia completa por descarga, columnas como texto.",
    table_properties={"quality": "bronze"},
)
@dp.expect("fecha_descarga_informada", "fecha_descarga IS NOT NULL")
@dp.expect("indicativo_informado", "indicativo IS NOT NULL")
def aemet_estaciones_raw():
    return leer_json_aemet("estaciones")


@dp.table(
    name="aemet_diarios_raw",
    comment="Climatologías diarias de AEMET en bruto: un fichero por tramo de fechas descargado, columnas como texto.",
    table_properties={"quality": "bronze"},
)
@dp.expect("fecha_descarga_informada", "fecha_descarga IS NOT NULL")
@dp.expect("clave_informada", "indicativo IS NOT NULL AND fecha IS NOT NULL")
@dp.expect_all(FORMATO_VALIDO)
def aemet_diarios_raw():
    return leer_json_aemet("diarios")
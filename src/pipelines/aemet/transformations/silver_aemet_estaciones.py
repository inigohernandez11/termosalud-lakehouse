from pyspark import pipelines as dp
from pyspark.sql import functions as F
from pyspark.sql.window import Window

# Ver docs/decisiones/0003-modelado-aemet.md
# AEMET da las coordenadas como grados, minutos, segundos y hemisferio: '372500N', '055245W'
PATRON_DMS = r"^(\d{2,3})(\d{2})(\d{2})([NSEW])$"


def dms_a_decimal(columna):
    """'372500N' -> 37.416667 ; '055245W' -> -5.879167. Si el formato no encaja, devuelve nulo."""
    texto = F.col(columna)
    grados = F.regexp_extract(texto, PATRON_DMS, 1).cast("int")
    minutos = F.regexp_extract(texto, PATRON_DMS, 2).cast("int")
    segundos = F.regexp_extract(texto, PATRON_DMS, 3).cast("int")
    hemisferio = F.regexp_extract(texto, PATRON_DMS, 4)

    valor = grados + minutos / 60 + segundos / 3600
    signo = F.when(hemisferio.isin("S", "W"), -1).otherwise(1)
    return F.when(texto.rlike(PATRON_DMS), (valor * signo).cast("decimal(9,6)"))


@dp.materialized_view(
    name="silver.aemet_estaciones",
    comment="Inventario de AEMET: última versión de cada estación, con código INE de provincia y coordenadas en grados decimales.",
    table_properties={"quality": "silver"},
)
@dp.expect_or_fail("provincia_reconocida", "cod_ine_provincia IS NOT NULL")
@dp.expect("coordenadas_en_espana", "latitud BETWEEN 27 AND 44 AND longitud BETWEEN -19 AND 5")
def aemet_estaciones():
    ultima_version = Window.partitionBy("indicativo").orderBy(F.desc("fecha_descarga"))

    estaciones = (
        spark.read.table("bronze.aemet_estaciones_raw")
        .withColumn("_orden", F.row_number().over(ultima_version))
        .filter("_orden = 1")
    )
    provincias = spark.read.table("silver.aemet_provincias")

    return (
        estaciones.join(provincias, estaciones.provincia == provincias.provincia_aemet, "left")
        .select(
            "indicativo",
            "nombre",
            F.col("provincia").alias("provincia_aemet"),
            "cod_ine_provincia",
            F.expr("try_cast(altitud AS INT)").alias("altitud"),
            dms_a_decimal("latitud").alias("latitud"),
            dms_a_decimal("longitud").alias("longitud"),
            "fecha_descarga",
        )
    )
from pyspark import pipelines as dp

# Nombre de provincia tal como lo escribe AEMET -> código INE de la provincia (01-52).
# 54 nombres para 52 provincias: Baleares y Santa Cruz de Tenerife aparecen escritas de dos formas.
PROVINCIAS_AEMET = [
    ("A CORUÑA", "15"),
    ("ALBACETE", "02"),
    ("ALICANTE", "03"),
    ("ALMERIA", "04"),
    ("ARABA/ALAVA", "01"),
    ("ASTURIAS", "33"),
    ("AVILA", "05"),
    ("BADAJOZ", "06"),
    ("BALEARES", "07"),
    ("BARCELONA", "08"),
    ("BIZKAIA", "48"),
    ("BURGOS", "09"),
    ("CACERES", "10"),
    ("CADIZ", "11"),
    ("CANTABRIA", "39"),
    ("CASTELLON", "12"),
    ("CEUTA", "51"),
    ("CIUDAD REAL", "13"),
    ("CORDOBA", "14"),
    ("CUENCA", "16"),
    ("GIPUZKOA", "20"),
    ("GIRONA", "17"),
    ("GRANADA", "18"),
    ("GUADALAJARA", "19"),
    ("HUELVA", "21"),
    ("HUESCA", "22"),
    ("ILLES BALEARS", "07"),
    ("JAEN", "23"),
    ("LA RIOJA", "26"),
    ("LAS PALMAS", "35"),
    ("LEON", "24"),
    ("LLEIDA", "25"),
    ("LUGO", "27"),
    ("MADRID", "28"),
    ("MALAGA", "29"),
    ("MELILLA", "52"),
    ("MURCIA", "30"),
    ("NAVARRA", "31"),
    ("OURENSE", "32"),
    ("PALENCIA", "34"),
    ("PONTEVEDRA", "36"),
    ("SALAMANCA", "37"),
    ("SANTA CRUZ DE TENERIFE", "38"),
    ("SEGOVIA", "40"),
    ("SEVILLA", "41"),
    ("SORIA", "42"),
    ("STA. CRUZ DE TENERIFE", "38"),
    ("TARRAGONA", "43"),
    ("TERUEL", "44"),
    ("TOLEDO", "45"),
    ("VALENCIA", "46"),
    ("VALLADOLID", "47"),
    ("ZAMORA", "49"),
    ("ZARAGOZA", "50"),
]


@dp.materialized_view(
    name="silver.aemet_provincias",
    comment="Correspondencia entre el nombre de provincia de AEMET y el código INE (01-52). Escrita a mano: 54 nombres para 52 provincias.",
    table_properties={"quality": "silver"},
)
@dp.expect_or_fail(
    "codigo_ine_valido",
    "length(cod_ine_provincia) = 2 AND cod_ine_provincia BETWEEN '01' AND '52'",
)
def aemet_provincias():
    return spark.createDataFrame(PROVINCIAS_AEMET, "provincia_aemet STRING, cod_ine_provincia STRING")
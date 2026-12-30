"""
Descarga las climatologías diarias de AEMET OpenData (todas las estaciones) para un tramo de fechas.

La API key se lee de la variable de entorno AEMET_API_KEY: nunca se escribe en el código.

Uso:
    python descargar_aemet.py --inicio 2026-07-01 --fin 2026-07-15

Crea (por defecto, en la carpeta data/ del repositorio, que está en .gitignore):
    data/aemet/diarios/fecha_descarga=AAAA-MM-DD/aemet_diarios_AAAAMMDD_AAAAMMDD.json

Esa estructura es la misma que la del volume: basta con subir la carpeta fecha_descarga=... a
/Volumes/termosalud_dev/landing/raw/aemet/diarios/
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

URL_BASE = "https://opendata.aemet.es/opendata/api/valores/climatologicos/diarios/datos"
MAX_DIAS = 15  # con todas las estaciones, AEMET no admite tramos más largos
INTENTOS = 5
CODIFICACION = "ISO-8859-15"  # los ficheros de AEMET no vienen en UTF-8
# Carpeta data/ del repositorio (este script está en herramientas/). Está en .gitignore: los datos nunca se suben a Git
CARPETA_DATOS = Path(__file__).resolve().parent.parent / "data"


def pedir(url, api_key=None):
    """GET con reintentos: espera ante 429 (límite de peticiones) y ante errores 5xx del servidor."""
    cabeceras = {"api_key": api_key} if api_key else {}
    for intento in range(1, INTENTOS + 1):
        try:
            peticion = urllib.request.Request(url, headers=cabeceras)
            with urllib.request.urlopen(peticion, timeout=60) as respuesta:
                return respuesta.read()
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise  # 401, 404...: reintentar no lo arregla
            espera = 60 if e.code == 429 else 5 * 2 ** (intento - 1)
            print(f"  HTTP {e.code}; reintento {intento}/{INTENTOS} dentro de {espera} s")
        except urllib.error.URLError as e:
            espera = 5 * 2 ** (intento - 1)
            print(f"  Error de red ({e.reason}); reintento {intento}/{INTENTOS} dentro de {espera} s")
        time.sleep(espera)
    sys.exit(f"Sin respuesta de AEMET tras {INTENTOS} intentos.")


def main():
    p = argparse.ArgumentParser(description="Descarga climatologías diarias de AEMET (todas las estaciones).")
    p.add_argument("--inicio", required=True, type=date.fromisoformat, help="primer día (AAAA-MM-DD)")
    p.add_argument("--fin", required=True, type=date.fromisoformat, help="último día (AAAA-MM-DD)")
    p.add_argument("--salida", type=Path, default=CARPETA_DATOS,
                   help="carpeta local de destino (por defecto, data/ del repositorio, ignorada por Git)")
    p.add_argument("--fecha-descarga", type=date.fromisoformat, default=date.today(),
                   help="fecha de la carpeta fecha_descarga=... (por defecto, hoy)")
    a = p.parse_args()

    dias = (a.fin - a.inicio).days + 1
    if not 1 <= dias <= MAX_DIAS:
        sys.exit(f"El tramo debe tener entre 1 y {MAX_DIAS} días (tiene {dias}).")

    api_key = os.environ.get("AEMET_API_KEY")
    if not api_key:
        sys.exit("Falta la variable de entorno AEMET_API_KEY.")

    url = f"{URL_BASE}/fechaini/{a.inicio}T00:00:00UTC/fechafin/{a.fin}T23:59:59UTC/todasestaciones"

    # Paso 1: AEMET devuelve un "sobre" con una URL temporal donde están los datos
    try:
        sobre = json.loads(pedir(url, api_key).decode(CODIFICACION))
    except urllib.error.HTTPError as e:
        sys.exit(f"AEMET respondió HTTP {e.code}. Si es 401, revisa la API key.")
    if sobre.get("estado") != 200:
        sys.exit(f"AEMET no devolvió datos: {sobre.get('estado')} {sobre.get('descripcion')}")

    # Paso 2: descargar los datos enseguida, porque la URL caduca en unos minutos
    contenido = pedir(sobre["datos"])
    registros = json.loads(contenido.decode(CODIFICACION))
    if not isinstance(registros, list) or not registros:
        sys.exit("La respuesta de datos no es una lista de registros: no se guarda nada.")

    carpeta = a.salida / "aemet" / "diarios" / f"fecha_descarga={a.fecha_descarga}"
    carpeta.mkdir(parents=True, exist_ok=True)
    fichero = carpeta / f"aemet_diarios_{a.inicio:%Y%m%d}_{a.fin:%Y%m%d}.json"
    fichero.write_bytes(contenido)  # tal cual llega, sin cambiar la codificación

    fechas = sorted({r.get("fecha") for r in registros})
    estaciones = {r.get("indicativo") for r in registros}
    print(f"Guardado: {fichero}")
    print(f"  {len(registros)} registros, {len(estaciones)} estaciones, del {fechas[0]} al {fechas[-1]}")


if __name__ == "__main__":
    main()

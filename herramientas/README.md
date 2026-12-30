# Herramientas

Scripts que se ejecutan **en el ordenador local**, no en Databricks: Free Edition no tiene salida a internet.

Los datos que descargan se guardan en `data/`, en la raíz del repositorio. Esa carpeta está en `.gitignore`: está junto al proyecto, pero nunca se sube a Git.

## `descargar_aemet.py`

Descarga las climatologías diarias de AEMET OpenData (todas las estaciones) para un tramo de hasta 15 días y las guarda con la misma estructura que el volume:

```
data/aemet/diarios/fecha_descarga=AAAA-MM-DD/aemet_diarios_AAAAMMDD_AAAAMMDD.json
```

Uso (macOS), desde la raíz del repositorio:

```bash
# 1. Copiar la API key y cargarla sin que aparezca en pantalla ni en el historial
export AEMET_API_KEY="$(pbpaste | tr -d '[:space:]')"
pbcopy < /dev/null   # vaciar el portapapeles

# 2. Descargar
python3 herramientas/descargar_aemet.py --inicio 2026-12-01 --fin 2026-12-15
```

Después, subir la carpeta `fecha_descarga=...` a `/Volumes/termosalud_dev/landing/raw/aemet/diarios/` y ejecutar el pipeline `termosalud_aemet`.

Notas:
- La API key nunca se escribe en el código ni en el repositorio.
- Dentro de una misma descarga, los tramos no deben solaparse (decisión 0005).
- Reintenta ante errores 429 y 5xx. Un 401 indica que la API key no es válida.

## Copias de MoMo

Cada CSV de MoMo se guarda comprimido en `data/momo/` (decisión 0006), porque MoMo no permite volver a descargar versiones antiguas.

```bash
gzip -k momo_AAAAMMDD.csv
mv momo_AAAAMMDD.csv.gz data/momo/
```
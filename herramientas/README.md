# Herramientas

Scripts que se ejecutan **en el ordenador local**, no en Databricks: Free Edition no tiene salida a internet.

## `descargar_aemet.py`

Descarga las climatologías diarias de AEMET OpenData (todas las estaciones) para un tramo de hasta 15 días y las guarda con la misma estructura que el volume:

```
~/termosalud_descargas/aemet/diarios/fecha_descarga=AAAA-MM-DD/aemet_diarios_AAAAMMDD_AAAAMMDD.json
```

Uso (macOS):

```bash
# 1. Copiar la API key y cargarla sin que aparezca en pantalla ni en el historial
export AEMET_API_KEY="$(pbpaste | tr -d '[:space:]')"
pbcopy < /dev/null   # vaciar el portapapeles

# 2. Descargar
python3 descargar_aemet.py --inicio 2026-12-01 --fin 2026-12-15
```

Después, subir la carpeta `fecha_descarga=...` a `/Volumes/termosalud_dev/landing/raw/aemet/diarios/` y ejecutar el pipeline `termosalud_aemet`.

Notas:
- La API key nunca se escribe en el código ni en el repositorio.
- Los datos se guardan fuera del repositorio, para no subirlos a Git.
- Dentro de una misma descarga, los tramos no deben solaparse (decisión 0005).
- Reintenta ante errores 429 y 5xx. Un 401 indica que la API key no es válida.
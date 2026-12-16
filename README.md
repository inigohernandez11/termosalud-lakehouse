# termosalud-lakehouse

Lakehouse en Databricks que cruza la mortalidad diaria (MoMo, ISCIII), las
temperaturas de AEMET y los umbrales oficiales de calor del Ministerio de
Sanidad para medir el impacto del calor en la salud por provincia.

**Estado:** en desarrollo.

## Pregunta que responde
Cuando una provincia supera su umbral oficial de calor, ¿cuánto sube la
mortalidad, con cuánto retraso y en qué grupos de población?

## Fuentes de datos
| Fuente | Qué aporta | Formato | Frecuencia |
|---|---|---|---|
| MoMo (ISCIII) | Mortalidad diaria observada y esperada | CSV | Diaria |
| AEMET OpenData | Temperaturas diarias por estación | API REST (JSON) | Diaria |
| Plan Calor (Ministerio de Sanidad) | Umbrales de calor por zona de meteosalud | PDF | Anual |

Los datos no se incluyen en este repositorio. Cada fuente se cita según sus
condiciones de reutilización.

## Arquitectura (prevista)
- **Ingesta incremental** con Auto Loader y COPY INTO desde un Volume de Unity Catalog.
- **Arquitectura medallón** (bronze → silver → gold) con Lakeflow Declarative
  Pipelines y controles de calidad con expectations.
- **CDC con SCD tipo 2** para las revisiones de los datos provisionales de MoMo
  y para los umbrales que cambian cada año.
- **Orquestación** con Lakeflow Jobs.
- **Gobernanza** con Unity Catalog: permisos, row filters y column masks.
- **CI/CD** con pytest, Declarative Automation Bundles y GitHub Actions.

## Entornos
Desarrollo y test en Databricks Free Edition; producción en un workspace de pago
durante una ventana limitada. Ver [decisión 0001](docs/decisiones/0001-entornos.md).

## Decisiones de diseño
Cada decisión relevante está documentada en [docs/decisiones](docs/decisiones/).

## Hoja de ruta
- [x] Diseño inicial y decisión de entornos
- [x] MoMo: ingesta incremental (bronze)
- [x] MoMo: análisis de revisiones entre descargas
- [x] MoMo: capa silver con controles de calidad
- [ ] MoMo: CDC (SCD tipo 2)
- [x] AEMET: ingesta incremental (bronze)
- [ ] AEMET: capa silver y correspondencia de provincias
- [ ] Plan Calor: extracción de umbrales (SCD tipo 2)
- [ ] Capa gold e indicadores
- [ ] Orquestación con Lakeflow Jobs
- [ ] Gobernanza con Unity Catalog
- [ ] CI/CD y despliegue a producción
- [ ] Optimización de rendimiento y costes

## Limitaciones
Análisis descriptivo: no es un estudio epidemiológico ni establece relaciones
causales. MoMo y el Plan Calor usan sus propios modelos estadísticos; este
proyecto integra, limpia, modela y calcula indicadores a partir de ellos.

## Autor
Íñigo Hernández Rodríguez · https://www.linkedin.com/in/iherrod/

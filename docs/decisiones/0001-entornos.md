# 0001 - Entornos: dev y test en Free Edition, producción en workspace de pago

- **Fecha:** 2026-12-01
- **Estado:** Aceptada

## Contexto
Databricks Free Edition restringe la salida a internet a una lista de dominios
de confianza. La prueba de conectividad del 1/12/2026 confirmó que MoMo (ISCIII),
AEMET OpenData y Sanidad están bloqueados, así que no es posible llamar a sus
APIs desde Databricks Free Edition.

## Decisión
- Desarrollo (`termosalud_dev`) y test (`termosalud_test`) en Free Edition,
  con ficheros de muestra subidos manualmente a un Volume.
- Producción en un workspace de pago, con ingesta REST en notebooks
  orquestada por Lakeflow Jobs.
- La producción funciona durante una ventana limitada (2-4 semanas) para
  acumular ejecuciones reales y revisiones de MoMo; después se pausa.

## Alternativas consideradas
- **GitHub Actions como ingesta:** gratis, pero usa una herramienta de CI/CD
  para algo que no es su función.
- **AWS Lambda + EventBridge:** gratis y realista, pero aporta poco a un
  perfil que ya incluye Lambda en experiencia profesional.
- **Todo en un workspace de pago:** más simple, pero con coste también
  durante el desarrollo.

## Consecuencias
- (+) Solo hay coste durante la ventana de producción.
- (+) Separación real entre dev/test y prod, desplegando el mismo código
  con Declarative Automation Bundles.
- (−) En dev la ingesta no llama a las APIs; se controla con una variable
  del bundle (muestra en dev, API en prod).
- (−) Hay que mantener dos workspaces.

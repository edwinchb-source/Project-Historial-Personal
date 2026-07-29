# Módulo de Importación Masiva

## Objetivo

Permitir la carga controlada de colaboradores y experiencias desde archivos Excel sin insertar filas incompletas o inconsistentes.

## Orden de uso

1. Abrir `Importación Excel` desde el menú lateral.
2. Seleccionar `Colaboradores` o `Experiencias`.
3. Presionar `Guardar plantilla` y completar la hoja principal.
4. Seleccionar el archivo Excel.
5. Presionar `Analizar archivo`.
6. Revisar las filas válidas y observadas.
7. Exportar el resultado cuando se necesite corregir el Excel.
8. Presionar `Importar válidos`.

## Reglas de seguridad

- El análisis no modifica la base de datos.
- Las filas observadas nunca se importan.
- La importación de cada lote usa una transacción SQLite.
- Un error crítico revierte el lote completo.
- Los colaboradores existentes solo se actualizan cuando se activa la opción correspondiente.
- Las experiencias no se importan cuando existe superposición de fechas para el mismo colaborador.
- Las fechas se normalizan internamente a `AAAA-MM-DD`. El importador acepta `AAAA-MM-DD` y `DD-MM-AAAA`, sin modificar el resto de módulos del proyecto.

## Plantillas incluidas

- `templates/plantilla_colaboradores.xlsx`
- `templates/plantilla_experiencias.xlsx`

## Archivos incorporados

- `services/importador_excel.py`
- `controllers/importacion.py`
- `views/importacion.py`

## Archivos modificados

- `views/principal.py`
- `views/components/menu_lateral.py`
- `requirements.txt`

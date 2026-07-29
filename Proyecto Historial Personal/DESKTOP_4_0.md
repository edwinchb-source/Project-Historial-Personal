# MAININ Workforce Planner Desktop 4.0

## Alcance del corte

Desktop 4.0 alinea la aplicación Python con las funciones centrales instaladas
en Web/PWA 5.0. La API y PostgreSQL continúan siendo la única fuente
institucional cuando el equipo opera en modo central.

Funciones incorporadas:

- Planificador multiactividad con guardado permanente.
- Versionamiento de planes.
- Apertura, detalle, duplicación e historial.
- Flujo Borrador, En revisión, Aprobado, Ejecutado y Cancelado.
- Habilitaciones: EMO, SCTR, inducción, licencia y autorización.
- Disponibilidad, descanso, indisponibilidad y bloqueos.
- Validación de habilitación sobre la distribución.
- Reportes gerenciales de cobertura, vacantes, experiencia y vencimientos.
- Exportación CSV compatible con Excel.
- Conservación de identidad del equipo, roles, permisos y confianza SSL.

## Regla de datos

Cuando el modo central está activo, los módulos nuevos leen y escriben mediante
la API. No abren SQLite para completar una consulta faltante. Una planificación
programada tampoco se registra como experiencia ejecutada.

## Validación antes de uso productivo

1. Iniciar sesión con un equipo autorizado.
2. Abrir un plan creado en la PWA y revisar su distribución.
3. Crear un plan de prueba en Desktop y guardarlo.
4. Confirmar su aparición en la PWA.
5. Registrar un periodo de descanso para un colaborador de prueba.
6. Validar la habilitación desde el planificador.
7. Exportar los indicadores gerenciales.
8. Repetir el ciclo en una Mac y una laptop Windows.

El instalador debe aprobar una instalación limpia en dos laptops adicionales
antes de distribuirse a toda la organización.

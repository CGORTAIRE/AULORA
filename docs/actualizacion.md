# Preparación de la actualización del repositorio

Esta versión está destinada al repositorio existente `CGORTAIRE/AULORA`, no a crear otro repositorio. Conserva las carpetas originales (`modelos`, `servicios`, `tests`, `docs`, `.github`) y los puntos de entrada `interfaz.py` y `main.py`.

## Verificación local

- `python -m compileall -q main.py modelos servicios interfaz.py tests`
- `python -m unittest discover -s tests -v`: 114 pruebas aprobadas.
- `python main.py`: 34/34 comprobaciones aprobadas.
- Prueba gráfica en Linux con pantalla virtual: carga de demostración, confirmación de contexto, reservas, generación, tutoría, consulta de estudiante y docente, limpieza de historial y reapertura (verificación de la versión anterior); en esta revisión se comprobó adicionalmente el diálogo de vinculación de materias, la actualización de docentes, bloques y generación, y la recuperación de copias faltantes al reiniciar.

## Integración (solo cuando el responsable autorice)

1. Comprobar el estado y la última revisión del repositorio original antes de copiar los archivos. Revisar cambios nuevos de compañeros para no sobrescribirlos sin coordinación.
2. Respaldar los datos locales `data/` si existen. No incluirlos en Git.
3. Copiar el contenido del ZIP a la raíz de la copia del repositorio, reemplazando los archivos homónimos e incorporando los nuevos. Conservar `.git/`, que contiene el historial, ramas y configuración del repositorio original.
4. Revisar `git status`, `git diff` y los archivos nuevos; ejecutar las pruebas. Seguir el flujo de ramas y Pull Requests descrito en el README.
5. Publicar únicamente con autorización. No es necesario reiniciar Git, eliminar el repositorio, crear otro ni forzar un push.

Este ZIP no contiene `.git`, `data/`, archivos de caché ni entornos virtuales. No incluye cambios remotos que hayan ocurrido después de la copia original; deberán revisarse al integrar. Los horarios o reservas incompatibles de versiones antiguas deben reprogramarse manualmente. No hay migración automática de datos ni prueba en Windows en esta revisión.

## Comparación con la copia reciente de GitHub

Se revisó `AULORA-main.zip` entregado por el integrante. Se conservan los archivos originales y las seis clases asignadas. Se incorporaron las cuatro comprobaciones de regresión sobre Mecatrónica, utilizando la vinculación y generación mediante reservas de dos horas de la versión actual. La vinculación sigue siendo explícita desde Registros → Materias. La exportación a impresión/PDF de la versión remota no se incorpora, según el alcance acordado. No se publicaron cambios ni se inspeccionaron ramas remotas no incluidas en el ZIP.

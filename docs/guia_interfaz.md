# Guía de la interfaz gráfica de AULORA

## Requisitos
- Python 3.10 o superior.
- Tkinter, que viene incluido en la mayoría de instalaciones oficiales de Python.
- Pillow, para exportar horarios como imágenes PNG. Instalar con `pip install -r requirements.txt`.

## Ejecución
Desde la carpeta raíz del proyecto:

```bash
python interfaz.py
```

La ventana permite registrar, editar y eliminar carreras, materias, profesores, aulas, estudiantes y horarios. En la pestaña **Relaciones** se pueden vincular materias con carreras, asignar docentes, asignar horarios y matricular estudiantes. La asignación de horarios pasa por `SistemaAulora` y sus reglas de validación, por lo que se rechazan conflictos de profesor o aula.

## Validaciones
- Las horas se escriben como `HH:MM` (por ejemplo `08:00`) y el inicio debe ser menor que el fin.
- No se permiten identificadores repetidos. El código y la cédula no se editan.
- **Liberar seleccionado** (pestaña Horarios) deshace una asignación.
- No se puede eliminar un registro que esté en uso (materia, profesor, aula u horario asignado).

## Restricciones y consulta
- Cada materia puede exigir un tipo de aula (`Teoría`, `Laboratorio` o `Cualquiera`).
- No se asigna ni se matricula si se supera la capacidad del aula.
- Un estudiante inscrito en una carrera solo se matricula en materias de esa carrera.
- Un profesor con franjas de disponibilidad marcadas solo recibe clases dentro de ellas.
- **Consultar horario del estudiante** muestra día, hora, materia, profesor y aula en una cuadrícula semanal y una tabla detallada.
- Desde la ventana del horario se puede usar **Exportar horario como imagen PNG** para guardar una imagen semanal con los datos del estudiante, materias, horas, profesores y aulas.

## Asignación automática
- **Matricular (asigna horario)** asigna franja y aula si la materia aún no tiene clase, y muestra el horario.
- **Matricular todo el nivel automáticamente** hace lo mismo con todas las materias pendientes del nivel.

## Horas semanales y vista
- Cada materia programa tantas horas por semana como sus créditos redondeados (3,33 son 3; 2,50 son 3).
- El generador reparte las clases entre los días menos cargados.
- El horario se muestra en cuadrícula semanal y en detalle.

## Guardado de información
Los datos se guardan localmente en `data/aulora_v2.pkl`. La carpeta y el archivo se crean automáticamente al guardar el primer cambio. La información se conserva al cerrar y volver a abrir la aplicación en el mismo equipo.

## Trazabilidad para la exposición
La pestaña **Registro de cambios** muestra la acción, entidad afectada, archivo Python y rango de líneas del método responsable. Los rangos se obtienen en tiempo de ejecución con `inspect.getsourcelines()`, así que corresponden a la versión del código instalada al ejecutar el programa.

**Importante:** modificar un estudiante, aula, materia u horario desde la interfaz cambia los datos almacenados, no reescribe el archivo .py. La columna de líneas identifica el método que ejecutó el cambio; no representa líneas de código fuente editadas automáticamente. Para cambiar la lógica del programa se modifica el archivo Python correspondiente.

## Archivos principales
| Archivo | Responsabilidad |
|---|---|
| `interfaz.py` | Ventana gráfica, formularios, relaciones y registro de cambios |
| `modelos/estudiante.py` | Datos y operaciones del estudiante |
| `modelos/profesor.py` | Datos y disponibilidad del docente |
| `modelos/materia.py` | Datos de la materia y relación con profesor/horarios |
| `modelos/aula.py` | Capacidad y disponibilidad del aula |
| `modelos/carrera.py` | Datos de carrera y materias asociadas |
| `modelos/horario.py` | Franja horaria y asignación |
| `servicios/fachada.py` | Entrada simplificada al servicio de asignación |
| `servicios/asignacion_horarios.py` | Coordinación de las reglas de asignación |
| `servicios/politicas.py` | Validación de conflictos mediante Strategy |

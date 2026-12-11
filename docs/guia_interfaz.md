# Guía de la interfaz gráfica de AULORA

## Requisitos y ejecución

Python 3.10 o superior y Tkinter. Desde la raíz del proyecto ejecuta `python interfaz.py`.

## 1. Inicio y registros

El botón de entorno de demostración agrega los recursos de ejemplo y las personas ficticias sin asignar docentes, semestres ni horarios; conserva los registros existentes. Para probar desde cero usa una carpeta nueva sin copiar `data/`.

En **Registros** puedes registrar, editar o eliminar carreras, materias, docentes, estudiantes, aulas y franjas base. Los estudiantes se crean con sus datos personales y sin semestre confirmado. Desde **Materias → Vincular a carrera** se relaciona el catálogo con la malla; se incorporan las copias faltantes de los paralelos de esa carrera y semestre sin duplicarlas ni alterar sus asignaciones. Si una versión anterior dejó alguna copia sin crear, al abrir los datos guardados se recupera en memoria y se conserva en el siguiente guardado. Las materias nuevas requieren asignar docente, reservar bloques y generar el horario; no se asignan clases automáticamente al vincularlas. No se pueden eliminar materias o carreras con dependencias activas.

## 2. Asignaciones → Preparar información

- A. Carreras y materias: consulta informativa de la malla del semestre elegido.
- B. Docentes: asigna un profesor a las materias de un semestre, para un paralelo o todos. La lista muestra los responsables existentes.
- C. Disponibilidad y bloques de clase: elige paralelo y materia, ajusta las horas semanales si es necesario y reserva bloques libres. Cada materia comienza con cuatro horas; las clases siempre duran dos horas. No se muestran bloques que se cruzan con reservas, clases del grupo o agendas involucradas. Puedes quitar reservas.
- D. Confirmar semestre del estudiante: registra la carrera, semestre y paralelo. Así se determinan las materias de tutoría y las clases que corresponden al estudiante. No puedes cambiar un contexto con matrículas o tutorías activas sin liberarlas primero.

| Jornada | Clases | Tutorías |
|---|---|---|
| Matutina | 07:00–09:00 / 09:00–11:00 | 11:00–12:00 |
| Vespertina | 13:00–15:00 / 15:00–17:00 | 17:00–18:00 |
| Nocturna | 18:00–20:00 / 20:00–22:00 | 22:00–23:00 |

## 3. Generar horarios

Selecciona el paralelo, revisa las horas preparadas frente a las requeridas y genera. El sistema respeta las reservas y elige un aula compatible por tipo, capacidad y disponibilidad. Una materia incompleta queda pendiente sin inventar franjas. Si necesitas reprogramar una clase, selecciona su fila en **Horarios generados del paralelo**, usa **Borrar horario seleccionado**, reserva otro bloque y vuelve a generar.

En **Opciones manuales**, selecciona estudiante y materia del semestre confirmado. El docente responsable se obtiene automáticamente. Selecciona una hora de tutoría libre y un aula exclusiva disponible (TUT-01 a TUT-05 en la demostración). Si la disponibilidad del profesor aún no está declarada, el programa solicita confirmación. La tutoría solo se añade a las agendas del estudiante y del profesor, nunca al paralelo completo.

## 4. Consultar horario

Selecciona estudiante o docente. La vista previa y las ventanas semanales completas muestran el calendario de clases y tutorías; no modifican datos. El azul distingue las clases y el verde las tutorías. Las celdas vacías representan horas sin asignaciones en la cuadrícula mostrada.

## 5. Historial y guardado

**Historial** muestra las operaciones y permite seleccionar una para consultar su archivo, líneas y detalle. **Limpiar historial** borra únicamente el registro de operaciones tras confirmar. El historial no es un registro inmutable de auditoría ni modifica los archivos fuente: las líneas se obtienen con `inspect` en la versión instalada.

Los datos se conservan localmente en `data/aulora_v2.pkl`, excluido de Git. El guardado escribe un archivo temporal y sustituye el archivo anterior al finalizar correctamente. Haz una copia de seguridad antes de actualizar y utiliza únicamente datos pickle confiables. Si hay clases o reservas antiguas fuera de las nuevas jornadas, deben liberarse y reprogramarse manualmente; no se migran silenciosamente.

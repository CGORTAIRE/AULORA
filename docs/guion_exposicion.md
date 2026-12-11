# Guion de exposición de AULORA

## 1. Objetivo

AULORA organiza horarios académicos por carrera, semestre y paralelo. Su objetivo es prevenir cruces entre estudiantes, profesores y aulas. No es un sistema de calificaciones.

## 2. Modelo orientado a objetos

Las seis clases originales representan Carrera, Materia, Profesor, Aula, Estudiante y Horario. `Persona` reúne datos y define el contrato abstracto `registrar()`. Profesor y Estudiante heredan de Persona y lo implementan de manera distinta. `GrupoAcademico` mantiene el contexto del paralelo y sus materias independientes. `HorarioTutoria` hereda de Horario y se asocia a un único estudiante. `ReservaBloque` representa una intención de programar un bloque antes de asignar el aula.

Los atributos privados y las propiedades ejemplifican encapsulamiento; las colecciones se exponen como copias. La relación entre carrera y materia es de agregación y las asignaciones relacionan profesor, materia y aula. Python no tiene sobrecarga por firmas como Java: los parámetros opcionales de `actualizar()` permiten una forma de flexibilidad en la llamada.

## 3. SOLID y patrones

- SRP: modelos para datos y comportamiento, servicios para casos de uso y presentación en Tkinter. Los servicios de reservas, tutorías, inscripción, integridad y persistencia tienen responsabilidades separadas.
- OCP: las políticas de asignación pueden extenderse con nuevas implementaciones sin editar la clase abstracta ni el consumidor.
- LSP: las implementaciones de Persona y de PoliticaAsignacion respetan el contrato común. HorarioTutoria conserva el contrato de Horario y agrega su destinatario.
- ISP: `puertos.py` define contratos pequeños por recurso mediante Protocol.
- DIP: el asignador recibe una política por el constructor y se apoya en contratos de capacidades. No toda la aplicación está desacoplada; existen reglas de dominio específicas y Facade construye los servicios concretos.
- Factory: `FabricaHorarios` crea franjas; Facade: `SistemaAulora` reúne casos de uso; Strategy: `PoliticaAsignacion` permite incorporar políticas adicionales. Las reglas fijas de jornada, cupo y conflictos siguen siendo obligatorias.

## 4. Demostración

1. Ejecutar `python main.py` y explicar las comprobaciones de herencia, encapsulamiento, conflictos, edición y restauración, reservas y tutorías. Los escenarios históricos de arrastre se conservan como compatibilidad del modelo, no como función de la interfaz.
2. Ejecutar `python interfaz.py`. Cargar datos de demostración desde Inicio y comprobar que las personas todavía no tienen asignaciones.
3. Consultar la malla de tercero, asignar docentes y reservar dos bloques por cada materia de cuatro horas; demostrar cómo desaparece una opción ocupada.
4. Confirmar el semestre y paralelo de un estudiante, generar el horario y consultar ambos calendarios.
5. Asignar una tutoría en la última hora de la jornada con un aula exclusiva; mostrarla en ambos calendarios y demostrar que el resto del paralelo no recibe esa tutoría.
6. Mostrar el historial y relacionar la operación con el método Python responsable. Ejecutar las pruebas unitarias con `python -m unittest discover -s tests -v`.

## 5. Preguntas de práctica

**¿Por qué no se asigna una materia directamente al elegir el semestre?** Porque esa consulta solo presenta el catálogo; la preparación asigna responsables y reservas y la generación asigna aulas y clases.

**¿Cómo evita choques?** Los servicios comprueban solapamientos y agendas de docentes, aulas y estudiantes; las reservas también consideran las clases del paralelo. Una clase regular debe ocupar uno de los bloques institucionales de dos horas.

**¿Por qué separar créditos y horas semanales?** Son datos diferentes. El valor inicial de cuatro horas es configurable y no se calcula redondeando créditos.

**¿Qué pasa si una tutoría no encuentra aula?** No se ofrece la opción de asignar ese bloque cuando no queda un aula exclusiva libre.

**¿Qué ocurre si una edición falla?** El servicio de asignación restaura la agenda anterior. En la preparación, una materia que no completa sus horas permanece pendiente.

**¿Por qué no está todo en interfaz.py?** Para que las reglas de negocio se puedan probar independientemente de Tkinter y reutilizar desde la fachada y la consola.

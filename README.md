# AULORA

**Sistema de organización y asignación de horarios académicos**  
Programación Orientada a Objetos — Tercero "A", Grupo #2, ULEAM.

## Objetivo

Organizar las materias, docentes, aulas, estudiantes y franjas horarias de una carrera, evitando que un profesor o un aula tenga dos clases que se crucen.

## Responsables

| Integrante | Clase | Archivo |
|---|---|---|
| Carlos Gortaire (coordinador) | Carrera | `modelos/carrera.py` |
| Luis Arauz | Materia | `modelos/materia.py` |
| Uriel Zambrano | Profesor | `modelos/profesor.py` |
| Diana López | Aula | `modelos/aula.py` |
| Juan Ávila | Estudiante | `modelos/estudiante.py` |
| Daniel Vélez | Horario | `modelos/horario.py` |

## Restricciones que valida el sistema

- Sin cruces de profesor, aula, estudiante ni paralelo en el flujo de reservas.
- Bloques regulares fijos de dos horas y límite de horas semanales.
- Tutorías individuales de una hora, con aulas exclusivas.
- Capacidad y tipo de aula.
- Disponibilidad declarada por cada profesor.
- Estudiantes y materias relacionados por carrera.

## Aplicación de los contenidos de la rúbrica

### Unidad 1. Fundamentos de POO

- **Abstracción:** `Persona` define los datos y el comportamiento común; `Horario`, `Materia`, `Aula` y `Carrera` representan conceptos del dominio.
- **Clases y objetos:** el programa instancia las seis clases del modelo y las relaciona.
- **Relaciones:** una `Carrera` agrupa materias; una `Materia` se asocia con un profesor y contiene sus horarios; cada `Horario` referencia materia, profesor y aula; el estudiante cursa materias.
- **Encapsulamiento:** los atributos se mantienen privados con doble guion bajo y se exponen mediante propiedades. Las colecciones se devuelven como copias.
- **Constructores y métodos:** cada entidad inicializa su estado en `__init__` y ofrece operaciones propias.
- **Sobrecarga en Python:** Python no permite definir varios métodos con el mismo nombre por firma como Java o C#. AULORA simula esa flexibilidad con parámetros opcionales en métodos como `actualizar()`, que permiten modificar uno o varios atributos en una sola llamada.

### Unidad 2. Herencia, polimorfismo e inyección de dependencias

- **Herencia:** `Estudiante` y `Profesor` heredan de `Persona`; `HorarioTutoria` especializa `Horario`.
- **Clase abstracta:** `Persona` es una clase abstracta y declara `registrar()` como método abstracto.
- **Polimorfismo:** `Estudiante` y `Profesor` implementan `registrar()` de manera distinta. El programa puede invocarlo sobre una colección de tipo `Persona`.
- **Interfaces/contratos:** `servicios/puertos.py` declara Protocols pequeños para las capacidades que necesita el servicio.
- **Inyección de dependencias:** `ServicioAsignacionHorarios` recibe una política de validación en su constructor. Se puede sustituir por otra implementación sin cambiar el servicio.

### Unidad 3. SOLID y patrones de diseño

| Principio | Aplicación |
|---|---|
| **S — Responsabilidad única** | Las entidades administran sus datos; el servicio coordina asignaciones; la política valida disponibilidad. |
| **O — Abierto/cerrado** | Se agregan nuevas políticas de asignación sin modificar el servicio. |
| **L — Sustitución de Liskov** | Cualquier implementación válida de `PoliticaAsignacion` puede sustituir a la política predeterminada. |
| **I — Segregación de interfaces** | Los Protocols separan contratos pequeños por capacidad. |
| **D — Inversión de dependencias** | El servicio recibe `PoliticaAsignacion` por inyección y utiliza Protocols para los recursos. Algunas reglas específicas del dominio permanecen en el servicio. |

**Patrones implementados — uno de cada categoría:**

1. **Creacional — Factory:** `FabricaHorarios` centraliza la creación de objetos `Horario`.
2. **Estructural — Facade:** `SistemaAulora` ofrece una entrada sencilla al subsistema de asignación.
3. **Comportamiento — Strategy:** `PoliticaAsignacion` permite intercambiar las reglas de validación; `PoliticaSinConflictos` es la estrategia predeterminada.

## Diagrama de clases

El modelo original se conserva y se amplía con los grupos, reservas y tutorías.
Consulta [el UML completo de dominio y servicios](docs/uml.md).

```mermaid
classDiagram
    Persona <|-- Estudiante
    Persona <|-- Profesor
    Horario <|-- HorarioTutoria
    Carrera "0..*" o-- "0..*" Materia : catálogo
    Carrera "1" <-- "0..*" GrupoAcademico
    GrupoAcademico "0..1" o-- "0..*" Estudiante
    GrupoAcademico "1" o-- "0..*" Materia : copias por paralelo
    Estudiante "0..*" -- "0..*" Materia : cursa
    Materia "0..*" --> "0..1" Profesor : responsable
    Materia "1" o-- "0..*" Horario : clases
    Horario "0..*" --> "0..1" Aula
    Horario "0..*" --> "0..1" Profesor
    HorarioTutoria "0..*" --> "1" Estudiante
    ReservaBloque --> GrupoAcademico
    ReservaBloque --> Materia
    ReservaBloque --> Horario
```

## Estructura del proyecto

```text
AULORA/
├── .github/workflows/pruebas.yml
├── .gitignore
├── README.md
├── main.py                 # Demostración y pruebas de integración por consola
├── interfaz.py             # Presentación gráfica Tkinter
├── modelos/                # Entidades del dominio y sus relaciones
├── servicios/              # Casos de uso, políticas, contratos y persistencia
├── tests/                  # Pruebas unitarias y de regresión
└── docs/                   # Guía, UML y guion de sustentación
```

## Interfaz gráfica y flujo de trabajo

- **Inicio:** carga opcional de recursos de demostración: carrera TI, 45 materias, 24 paralelos, aulas, franjas y personas ficticias sin asignaciones. No reemplaza datos existentes.
- **Registros:** administra carreras, materias, profesores, aulas, estudiantes y franjas base. Vincula las materias a una carrera desde Materias. El servicio de integridad completa las copias faltantes en los paralelos de esa carrera y semestre, sin sustituir docentes, horas personalizadas, reservas ni clases existentes. La matrícula y la generación de horarios se realizan mediante el flujo habitual.
- **Asignaciones → Preparar información:** consulta la malla por carrera y semestre, asigna responsables, reserva bloques de dos horas y confirma el contexto académico del estudiante.
- **Asignaciones → Generar horarios:** genera las clases del paralelo a partir de las reservas, permite liberar una clase y programar tutorías individuales.
- **Asignaciones → Consultar horario:** calendario semanal para estudiantes y docentes, con clases y tutorías, sin edición de datos.
- **Historial:** consulta el registro de operaciones, archivo y líneas de código; permite limpiarlo sin eliminar los datos académicos.

| Jornada | Clases | Tutorías |
|---|---|---|
| Matutina (A) | 07:00–09:00, 09:00–11:00 | 11:00–12:00 |
| Vespertina (B) | 13:00–15:00, 15:00–17:00 | 17:00–18:00 |
| Nocturna (C) | 18:00–20:00, 20:00–22:00 | 22:00–23:00 |

Las materias nuevas tienen cuatro horas semanales por defecto, ajustables a un número par. Los créditos no se convierten automáticamente en horas. Los bloques se validan por disponibilidad, recursos y jornada; las tutorías usan exclusivamente aulas de tipo Tutoría y la última hora de la jornada. Se conservan cinco aulas de tutoría de demostración. Las reglas de notas y arrastres permanecen en el modelo por compatibilidad académica, pero no forman parte de la interfaz.

Los datos se guardan en `data/aulora_v2.pkl` mediante reemplazo atómico del archivo. No se suben al repositorio. Carga únicamente archivos pickle de confianza; no son un formato seguro para datos de terceros. Consulta [la guía de la interfaz](docs/guia_interfaz.md).

## Ejecución y pruebas

Requiere Python 3.10 o superior con Tkinter (instalación oficial de Python en Windows; en Linux puede ser necesario `python3-tk`). No se necesitan paquetes de terceros.

```bash
python interfaz.py
python -m unittest discover -s tests -v
python main.py
```

GitHub Actions ejecuta la comprobación de sintaxis, las pruebas unitarias y `main.py` en cada push y Pull Request a `main`. Las pruebas cubren el modelo, las políticas, los servicios, las reservas, el contexto académico, las tutorías, la integridad de relaciones y la persistencia.

## Guía de sustentación

Durante la demostración, ejecutar `main.py` y explicar los modelos, sus relaciones, el uso de propiedades, la herencia y el polimorfismo, las políticas inyectadas y los patrones Factory, Facade y Strategy. Después, realizar el flujo de preparación, generación y consulta en `interfaz.py`.

## Informe y sustentación

- El informe del proyecto se entrega como documento aparte.
- [Guion de exposición](docs/guion_exposicion.md): explicación del sistema y preguntas de práctica.

## Flujo Git

- Trabajar en ramas y abrir Pull Requests; no subir directamente a `main`.
- Revisar el Pull Request antes de fusionarlo.
- Ejecutar las pruebas antes de integrar cambios.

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

- Sin cruces de profesor, aula ni materias del estudiante.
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

- **Herencia:** `Estudiante` y `Profesor` heredan de `Persona`.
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
| **D — Inversión de dependencias** | El servicio depende de `PoliticaAsignacion` y de Protocols, no de implementaciones concretas. |

**Patrones implementados — uno de cada categoría:**

1. **Creacional — Factory:** `FabricaHorarios` centraliza la creación de objetos `Horario`.
2. **Estructural — Facade:** `SistemaAulora` ofrece una entrada sencilla al subsistema de asignación.
3. **Comportamiento — Strategy:** `PoliticaAsignacion` permite intercambiar las reglas de validación; `PoliticaSinConflictos` es la estrategia predeterminada.

## Diagrama de clases

```mermaid
classDiagram
    class Persona {
      <<abstract>>
      -identificador
      -cedula
      -nombre
      -apellido
      +registrar() 
    }
    class Estudiante {
      -nivel
      -materias
      +registrar()
      +asignar_materia()
      +consultar_horario()
    }
    class Profesor {
      -horarios_asignados
      +registrar()
      +consultar_disponibilidad()
    }
    class Carrera {
      -codigo
      -nombre
      -facultad
      +agregar_materia()
      +consultar_materias()
    }
    class Materia {
      -codigo
      -nombre
      -creditos
      -nivel
      +asignar_profesor()
      +agregar_horario()
    }
    class Aula {
      -codigo
      -capacidad
      -tipo
      +esta_disponible()
      +ocupar()
    }
    class Horario {
      -dia_semana
      -hora_inicio
      -hora_fin
      -estado
      +se_solapa_con()
      +asignar()
    }
    class ServicioAsignacionHorarios {
      -politica
      +asignar()
    }
    class PoliticaAsignacion {
      <<abstract>>
      +es_valida() 
    }
    class PoliticaSinConflictos {
      +es_valida()
    }
    class FabricaHorarios {
      +crear()
    }
    class SistemaAulora {
      -asignador
      +asignar_horario()
    }
    Persona <|-- Estudiante
    Persona <|-- Profesor
    Carrera "1" o-- "*" Materia
    Estudiante "*" -- "*" Materia : cursa
    Materia "*" --> "1" Profesor : impartida por
    Materia "1" o-- "*" Horario
    Horario "*" --> "1" Aula
    ServicioAsignacionHorarios --> PoliticaAsignacion
    PoliticaAsignacion <|-- PoliticaSinConflictos
    FabricaHorarios ..> Horario : crea
    SistemaAulora ..> ServicioAsignacionHorarios : fachada
```

## Estructura del proyecto

```text
AULORA/
├── main.py
├── modelos/
│   ├── persona.py
│   ├── estudiante.py
│   ├── profesor.py
│   ├── carrera.py
│   ├── materia.py
│   ├── aula.py
│   └── horario.py
├── servicios/
│   ├── puertos.py
│   ├── politicas.py
│   ├── asignacion_horarios.py
│   ├── fabrica_horarios.py
│   └── fachada.py
└── tests/
    └── test_asignacion_horarios.py
```

## Interfaz gráfica

AULORA incluye una interfaz de administración con formularios para registrar, editar y eliminar carreras, materias, profesores, aulas, estudiantes y horarios. También permite vincular materias, asignar profesores, asignar horarios con validación de conflictos y matricular estudiantes.

Ejecutar desde la raíz:

```bash
python interfaz.py
```

La pestaña **Registro de cambios** muestra el archivo y el rango de líneas del método que ejecutó cada operación. Los cambios de la interfaz modifican los datos guardados en `data/aulora.pkl`; no reescriben automáticamente el código fuente. Consulta [la guía de la interfaz](docs/guia_interfaz.md).

## Ejecución y pruebas

Requiere Python 3.10 o superior.

```bash
python main.py
python -m unittest discover -s tests -v
```

Las pruebas verifican asignación correcta, conflictos de docente, rechazo de horarios ya asignados, inyección de estrategias, herencia, polimorfismo, encapsulamiento, fábrica y fachada.

## Guía de sustentación

Durante la demostración, ejecutar `main.py` y explicar:
1. Las entidades del dominio y sus relaciones.
2. La herencia de `Estudiante` y `Profesor` desde `Persona`.
3. El intercambio de políticas de validación mediante Strategy e inyección de dependencias.
4. Los patrones Factory, Facade y Strategy.
5. El caso en que el sistema rechaza dos clases del mismo profesor que se cruzan.

## Informe y sustentación

- El informe del proyecto se entrega como documento aparte.
- [Guion de exposición](docs/guion_exposicion.md): explicación del sistema y preguntas de práctica.

## Flujo Git

- Trabajar en ramas y abrir Pull Requests; no subir directamente a `main`.
- Revisar el Pull Request antes de fusionarlo.
- Ejecutar las pruebas antes de integrar cambios.

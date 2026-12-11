# Diagramas UML de AULORA

## Modelo de dominio

El catálogo de materias de una carrera se distingue de las instancias de materia de cada paralelo. Las copias permiten horarios y responsables independientes. Una reserva no es todavía una clase asignada; la generación consume las reservas cuando completa las horas requeridas. Una tutoría es una especialización de `Horario` asociada a un estudiante; no se agrega a la agenda de todo el grupo.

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
    class Profesor {
        -especialidad
        -disponibilidad
        -horarios_asignados
        +habilitar_bloque()
        +consultar_disponibilidad()
        +registrar()
    }
    class Estudiante {
        -nivel
        -paralelo
        -jornada
        -carrera
        -materias
        -tutorias
        +asignar_materia()
        +consultar_horario()
        +registrar()
    }
    class Carrera {
        -id_carrera
        -codigo
        -nombre
        -facultad
        -materias
        +agregar_materia()
        +consultar_materias()
    }
    class Materia {
        -id_materia
        -codigo
        -nombre
        -creditos
        -nivel
        -horas_semanales
        -tipo_aula
        -profesor
        -horarios
        -estudiantes
        +asignar_profesor()
        +actualizar()
        +tiene_cupo()
    }
    class Aula {
        -id_aula
        -codigo
        -nombre
        -capacidad
        -tipo
        -horarios_ocupados
        +esta_disponible()
        +ocupar()
        +liberar()
    }
    class Horario {
        -id_horario
        -dia_semana
        -hora_inicio
        -hora_fin
        -estado
        +se_solapa_con()
        +asignar()
        +liberar()
    }
    class HorarioTutoria {
        -estudiante
    }
    class GrupoAcademico {
        -carrera
        -nivel
        -paralelo
        -jornada
        -estudiantes
        -materias
        +agregar_estudiante()
        +agregar_materia()
        +quitar_materia()
    }
    class ReservaBloque {
        +grupo
        +materia
        +horario
        +profesor
    }
    Persona <|-- Profesor
    Persona <|-- Estudiante
    Horario <|-- HorarioTutoria
    Carrera "0..*" o-- "0..*" Materia : catálogo
    Carrera "1" <-- "0..*" GrupoAcademico
    GrupoAcademico "0..1" o-- "0..*" Estudiante
    GrupoAcademico "1" o-- "0..*" Materia : copias
    Estudiante "0..*" -- "0..*" Materia : cursa
    Materia "0..*" --> "0..1" Profesor
    Materia "0..1" o-- "0..*" Horario
    Horario "0..*" --> "0..1" Profesor
    Horario "0..*" --> "0..1" Aula
    HorarioTutoria "0..*" --> "1" Estudiante
    ReservaBloque --> GrupoAcademico
    ReservaBloque --> Materia
    ReservaBloque --> Horario
```

## Servicios y patrones de diseño

```mermaid
classDiagram
    class AuloraApp
    class SistemaAulora {
        +asignar_horario()
        +confirmar_semestre()
        +reservar_bloque()
        +generar_desde_reservas()
        +asignar_tutoria()
        +borrar_clase_generada()
    }
    class PoliticaAsignacion {
        <<abstract>>
        +es_valida()
    }
    class PoliticaSinConflictos
    class FabricaHorarios {
        +crear()
    }
    class ServicioAsignacionHorarios
    class ServicioGeneracionHorarios
    class ServicioBloquesHorarios
    class ServicioAsignacionDocentes
    class ServicioInscripcionAcademica
    class ServicioTutorias
    class ServicioPersonasDemo
    class ServicioEntornoDemo
    class ServicioIntegridadAcademica
    class AlmacenLocal
    class HorarioAsignable {
        <<interface>>
    }
    class ProfesorDisponible {
        <<interface>>
    }
    class AulaDisponible {
        <<interface>>
    }
    class MateriaProgramable {
        <<interface>>
    }
    AuloraApp --> SistemaAulora
    AuloraApp ..> AlmacenLocal
    SistemaAulora *-- ServicioAsignacionHorarios
    SistemaAulora *-- ServicioGeneracionHorarios
    SistemaAulora *-- ServicioBloquesHorarios
    SistemaAulora *-- ServicioAsignacionDocentes
    SistemaAulora *-- ServicioInscripcionAcademica
    SistemaAulora *-- ServicioTutorias
    SistemaAulora *-- ServicioPersonasDemo
    SistemaAulora *-- ServicioEntornoDemo
    SistemaAulora *-- ServicioIntegridadAcademica
    ServicioAsignacionHorarios --> PoliticaAsignacion : Strategy
    PoliticaAsignacion <|-- PoliticaSinConflictos
    ServicioAsignacionHorarios ..> HorarioAsignable
    ServicioAsignacionHorarios ..> ProfesorDisponible
    ServicioAsignacionHorarios ..> AulaDisponible
    ServicioAsignacionHorarios ..> MateriaProgramable
    ServicioGeneracionHorarios --> SistemaAulora
    ServicioBloquesHorarios --> SistemaAulora
    ServicioTutorias --> SistemaAulora
    ServicioTutorias --> ServicioBloquesHorarios
    ServicioBloquesHorarios --> FabricaHorarios
    ServicioEntornoDemo --> FabricaHorarios
    FabricaHorarios ..> Horario : crea
```

Los contratos se declaran en `servicios/puertos.py` mediante `Protocol`, con tipado estructural. `SistemaAulora` actúa como Facade y construye los servicios; `FabricaHorarios` centraliza la creación de franjas. Las restricciones fijas de jornada se comparten desde `reglas_jornada.py`. `AlmacenLocal` separa la persistencia del código de presentación.

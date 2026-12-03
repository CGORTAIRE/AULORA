# AULORA

Sistema de organización y asignación de horarios académicos.
Programación Orientada a Objetos, Tercero "A", Grupo #2, ULEAM.

## Responsables

| Integrante | Clase | Archivo |
|---|---|---|
| Carlos Gortaire (coordinador) | Carrera | `modelos/carrera.py` |
| Luis Arauz | Materia | `modelos/materia.py` |
| Uriel Zambrano | Profesor | `modelos/profesor.py` |
| Diana López | Aula | `modelos/aula.py` |
| Juan Ávila | Estudiante | `modelos/estudiante.py` |
| Daniel Vélez | Horario | `modelos/horario.py` |

## SOLID

- **S:** el servicio concentra la coordinación de asignación; `Horario` administra sus datos y estado.
- **O:** el servicio trabaja con contratos estructurales, no con clases concretas.
- **L:** las implementaciones pueden sustituirse si respetan los contratos.
- **I:** cada `Protocol` expone solo los métodos necesarios para una función.
- **D:** el caso de uso depende de abstracciones y no de detalles concretos.

## Estructura

```text
AULORA/
├── main.py
├── modelos/
├── servicios/
│   ├── __init__.py
│   ├── asignacion_horarios.py
│   └── puertos.py
└── tests/
    └── test_asignacion_horarios.py
```

## Ejecutar

```bash
python main.py
python -m unittest discover -s tests -v
```

## Flujo Git
- Trabajar en ramas y abrir Pull Requests; no subir directamente a `main`.
- Otro compañero revisa el Pull Request antes del merge.
- Ejecutar `git pull` antes de empezar.
- Mantener atributos encapsulados mediante `@property`.

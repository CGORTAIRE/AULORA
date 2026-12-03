# INFORME DEL PROYECTO AULORA

## Carátula

**Universidad Laica Eloy Alfaro de Manabí — ULEAM**  
**Asignatura:** Programación Orientada a Objetos  
**Curso:** Tercero "A" — **Grupo:** 2  
**Proyecto:** AULORA — Sistema de organización y asignación de horarios académicos  
**Docente:** [Completar]  
**Fecha:** Diciembre de 2026

### Integrantes

| Integrante | Responsabilidad principal |
|---|---|
| Carlos Gortaire (coordinador) | Carrera |
| Luis Arauz | Materia |
| Uriel Zambrano | Profesor |
| Diana López | Aula |
| Juan Ávila | Estudiante |
| Daniel Vélez | Horario |

---

## 1. Enfoque y objetivo del proyecto

AULORA es un sistema orientado a objetos que permite organizar materias, profesores, aulas, estudiantes y horarios de una carrera. Su objetivo principal es facilitar la asignación de clases y evitar conflictos: un mismo profesor o una misma aula no pueden tener dos clases en franjas horarias que se crucen.

El sistema se desarrolló aplicando los fundamentos de POO y principios de diseño para que las responsabilidades estén separadas, las entidades protejan sus datos y las reglas de asignación puedan ampliarse sin modificar toda la aplicación.

## 2. Modelo orientado a objetos

Las clases principales del dominio son:

- **Carrera:** administra las materias que pertenecen a la carrera.
- **Materia:** almacena código, nombre, créditos, nivel, profesor y horarios.
- **Profesor:** representa al docente y controla sus horarios asignados.
- **Aula:** representa el espacio físico, su capacidad, tipo y disponibilidad.
- **Estudiante:** permite matricular materias y consultar los horarios correspondientes.
- **Horario:** representa el día y la franja horaria, y registra su materia, profesor, aula y estado.
- **Persona:** abstracción común de Estudiante y Profesor.

Las relaciones se muestran en el diagrama UML incluido en el README del repositorio.

## 3. Desarrollo del proyecto

### 3.1. Organización de clases

Se separó el código en dos paquetes principales:

- `modelos/`: contiene las entidades del dominio y sus atributos y métodos.
- `servicios/`: contiene los casos de uso, contratos y patrones de diseño.

El archivo `main.py` demuestra el funcionamiento del sistema y `tests/` contiene las pruebas automatizadas.

### 3.2. Encapsulamiento

Los atributos de las entidades se mantienen privados mediante doble guion bajo. El acceso se realiza mediante propiedades `@property` y setters cuando corresponde. Por ejemplo, el aula expone su capacidad mediante una propiedad y valida que el valor sea positivo.

Esto evita modificar directamente el estado interno del objeto y permite controlar los valores ingresados.

### 3.3. Abstracción, herencia y polimorfismo

Se creó la clase abstracta `Persona`, que concentra identificador, cédula, nombre y apellido. Esta clase declara el método abstracto `registrar()`.

`Estudiante` y `Profesor` heredan de `Persona` e implementan el método `registrar()` de acuerdo con su función. Así se reutiliza el código común y se demuestra el polimorfismo: una colección de objetos Persona puede contener estudiantes y profesores, y cada objeto ejecuta su propia implementación.

### 3.4. Inyección de dependencias y SOLID

El servicio `ServicioAsignacionHorarios` coordina el caso de uso, pero no contiene directamente todas las reglas de validación. Recibe una implementación de `PoliticaAsignacion` por su constructor.

Los contratos de `servicios/puertos.py` definen las operaciones mínimas que necesita el servicio. Esto aplica inversión de dependencias y segregación de interfaces.

### 3.5. Patrones de diseño

- **Factory — creacional:** `FabricaHorarios` centraliza la construcción de objetos Horario.
- **Facade — estructural:** `SistemaAulora` presenta una operación sencilla para asignar horarios y oculta la coordinación interna.
- **Strategy — comportamiento:** `PoliticaAsignacion` permite intercambiar la regla de validación. `PoliticaSinConflictos` es la estrategia predeterminada.

### 3.6. Ejemplos de código comentado

**Abstracción e implementación polimórfica:**

```python
class Persona(ABC):
    # Método obligatorio para las clases concretas.
    @abstractmethod
    def registrar(self):
        raise NotImplementedError


class Estudiante(Persona):
    # Cada subtipo implementa el registro según su función.
    def registrar(self):
        print(f"Estudiante registrado: {self.nombre} {self.apellido}")
```

**Estrategia e inyección de dependencias:**

```python
class PoliticaSinConflictos(PoliticaAsignacion):
    # Verifica que el docente y el aula estén disponibles.
    def es_valida(self, horario, profesor, aula):
        return (
            profesor.consultar_disponibilidad(horario)
            and aula.esta_disponible(horario)
        )


class ServicioAsignacionHorarios:
    # La política se recibe desde fuera y puede sustituirse.
    def __init__(self, politica=None):
        self.__politica = politica if politica is not None else PoliticaSinConflictos()
```

El código completo y actualizado se encuentra en los archivos del repositorio, principalmente en `modelos/` y `servicios/`.

## 4. Funcionamiento y pruebas

El flujo de demostración crea una carrera, materias, un profesor, aulas y un estudiante. Después intenta asignar tres horarios: una asignación válida, una que se rechaza por cruce del profesor y otra que se acepta en un día diferente.

Para ejecutar el sistema:

```bash
python main.py
```

Para ejecutar las pruebas:

```bash
python -m unittest discover -s tests -v
```

Las pruebas cubren asignaciones válidas, cruces de horarios, horarios ya asignados, inyección de estrategias, herencia, polimorfismo, encapsulamiento, Factory y Facade.

## 5. Dificultades identificadas y soluciones aplicadas

1. **Conflictos de horarios:** una asignación podía coincidir con otra clase del mismo profesor o aula. Se resolvió centralizando la validación en una política que consulta la disponibilidad antes de asignar.
2. **Responsabilidades mezcladas:** la coordinación de la asignación no debía estar repartida entre la presentación y las entidades. Se creó `ServicioAsignacionHorarios` para coordinar el proceso.
3. **Datos comunes repetidos:** Estudiante y Profesor compartían información personal. Se creó la clase abstracta `Persona` para reutilizar esos atributos y establecer un comportamiento común.
4. **Dificultad para cambiar reglas:** una regla fija dentro del servicio dificultaba ampliar el sistema. Se aplicó Strategy e inyección de dependencias para poder sustituir la política de validación.

## 6. Conclusiones

AULORA aplica los conceptos principales de programación orientada a objetos mediante clases que representan elementos reales del entorno académico, atributos encapsulados, relaciones entre entidades, herencia y polimorfismo.

La incorporación de SOLID y de los patrones Factory, Facade y Strategy mejora la organización del código y facilita su mantenimiento y ampliación. El sistema también contempla la validación de disponibilidad para evitar conflictos de docentes y aulas.

Como trabajo futuro se puede ampliar la persistencia de datos y desarrollar una interfaz visual para facilitar el uso por parte de los usuarios.

## 7. Referencias internas del proyecto

- `README.md`: descripción, principios SOLID y diagrama UML.
- `modelos/`: clases del dominio.
- `servicios/`: contratos, reglas de asignación y patrones.
- `tests/test_asignacion_horarios.py`: pruebas unitarias.
- `main.py`: demostración de funcionamiento.

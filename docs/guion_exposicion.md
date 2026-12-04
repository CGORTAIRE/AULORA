# Guion breve para la exposición de AULORA

## 1. Presentación

Buenos días. Nuestro proyecto se llama AULORA y consiste en un sistema de organización y asignación de horarios académicos. Su finalidad es organizar materias, profesores, aulas y estudiantes, evitando que existan cruces de horarios.

## 2. Explicación del modelo

El sistema está formado por seis clases principales: Carrera, Materia, Profesor, Aula, Estudiante y Horario. Cada una representa un elemento del proceso académico y tiene atributos y métodos propios.

Además, incorporamos Persona como clase abstracta porque Estudiante y Profesor comparten datos como cédula, nombre y apellido.

## 3. Demostración de POO

- **Encapsulamiento:** los atributos se protegen y se accede a ellos mediante propiedades.
- **Herencia:** Estudiante y Profesor heredan de Persona.
- **Polimorfismo:** ambos implementan registrar(), pero muestran un registro diferente.
- **Abstracción:** Persona y los contratos definen comportamientos que deben cumplir las implementaciones.

## 4. SOLID y patrones

Aplicamos SOLID separando las responsabilidades y haciendo que el servicio dependa de contratos. También implementamos tres patrones: Factory crea horarios, Facade simplifica el acceso al sistema y Strategy permite cambiar las reglas de validación.

## 5. Demostración del sistema

En la interfaz (`python interfaz.py`) cargamos los datos de prueba desde la pestaña Relaciones, matriculamos a un estudiante y el horario se asigna solo y liberamos un horario. En la consola (`python main.py`) mostramos una asignación correcta, una asignación rechazada porque el profesor ya tiene una clase en ese horario y otra asignación válida en un día diferente.

## 6. Cierre

Con AULORA demostramos cómo la programación orientada a objetos permite representar un problema real y organizar el código para que sea más claro, mantenible y ampliable. Gracias.

## Preguntas que debemos poder responder

**¿Qué es SOLID?**  
Es un conjunto de cinco principios que ayudan a diseñar software más organizado, flexible y fácil de mantener.

**¿Por qué Persona es abstracta?**  
Porque reúne datos y un comportamiento común, pero el registro concreto depende de si se trata de un estudiante o un profesor.

**¿Dónde está el polimorfismo?**  
En el método registrar(), que se implementa de forma diferente en Estudiante y Profesor.

**¿Qué patrón creacional usamos?**  
Factory, mediante FabricaHorarios, que centraliza la creación de horarios.

**¿Qué patrón estructural usamos?**  
Facade, mediante SistemaAulora, que simplifica el acceso al servicio de asignación.

**¿Qué patrón de comportamiento usamos?**  
Strategy, mediante PoliticaAsignacion y PoliticaSinConflictos, para poder cambiar las reglas de validación.

**¿Cómo evita el sistema los cruces?**  
Antes de asignar, comprueba la disponibilidad del profesor y del aula. Si alguno está ocupado en una franja que se solapa, rechaza la asignación.

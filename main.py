from modelos import Carrera, Materia, Profesor, Aula, Estudiante, Horario, Persona
from servicios import FabricaHorarios, SistemaAulora


def main():
    carrera = Carrera(1, "TI", "Tecnologías de la Información", "Ciencias de la Vida y Tecnologías")
    poo = Materia(1, "POO", "Programación Orientada a Objetos", 4, 3)
    bd = Materia(2, "BD", "Base de Datos", 4, 3)
    carrera.agregar_materia(poo)
    carrera.agregar_materia(bd)

    profesor = Profesor(1, "1300000001", "Jharol", "Ormaza")
    # La disponibilidad debe registrarse antes de asignar clases.
    # El lunes permite demostrar el conflicto h2 y el martes permite asignar BD.
    profesor.agregar_disponibilidad("Lunes", "08:00", "11:00")
    profesor.agregar_disponibilidad("Martes", "08:00", "10:00")
    poo.asignar_profesor(profesor)
    bd.asignar_profesor(profesor)

    aula1 = Aula(1, "A-101", "Aula 101", 35, "Teoría")
    aula2 = Aula(2, "A-102", "Aula 102", 35, "Teoría")
    estudiante = Estudiante(1, "1300000002", "Carlos", "Gortaire", 3)

    # Polimorfismo: ambos objetos responden a registrar() desde Persona.
    personas: list[Persona] = [profesor, estudiante]
    for persona in personas:
        persona.registrar()

    sistema = SistemaAulora()
    fabrica = FabricaHorarios()
    h1 = fabrica.crear(1, "Lunes", "08:00", "10:00")
    h2 = fabrica.crear(2, "Lunes", "09:00", "11:00")
    h3 = fabrica.crear(3, "Martes", "08:00", "10:00")

    print("\n--- Asignación de horarios ---")
    print("h1:", sistema.asignar_horario(h1, poo, profesor, aula1))
    print("h2:", sistema.asignar_horario(h2, bd, profesor, aula2), "<- conflicto de profesor")
    print("h3:", sistema.asignar_horario(h3, bd, profesor, aula1))

    estudiante.asignar_carrera(carrera)

    print("\n--- Matrícula del estudiante ---")
    print("Asignar POO:", estudiante.asignar_materia(poo))
    print("Asignar BD:", estudiante.asignar_materia(bd))

    print("\n--- Horario del estudiante ---")
    for horario in estudiante.consultar_horario():
        print(horario)

    print("\nCapacidad del aula:", aula1.capacidad)


if __name__ == "__main__":
    main()

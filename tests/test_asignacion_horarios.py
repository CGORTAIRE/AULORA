import unittest

from modelos import Aula, Estudiante, Horario, Materia, Persona, Profesor
from servicios import (
    FabricaHorarios,
    PoliticaAsignacion,
    ServicioAsignacionHorarios,
    ServicioGeneracionHorarios,
    SistemaAulora,
)


class PoliticaQueRechazaTodo(PoliticaAsignacion):
    """Estrategia alternativa usada para comprobar la inyección."""

    def es_valida(self, horario, profesor, aula):
        return False


class ServicioAsignacionHorariosTest(unittest.TestCase):
    def setUp(self):
        self.servicio = ServicioAsignacionHorarios()
        self.profesor = Profesor(1, "0001", "Ana", "Pérez")
        self.aula = Aula(1, "A-1", "Aula 1", 30, "Teoría")
        self.materia = Materia(1, "POO", "Programación", 4, 3)

    def test_asigna_si_no_existen_conflictos(self):
        horario = Horario(1, "Lunes", "08:00", "10:00")
        self.assertTrue(self.servicio.asignar(horario, self.materia, self.profesor, self.aula))
        self.assertEqual(horario.estado, "Asignado")
        self.assertIn(horario, self.profesor.horarios_asignados)
        self.assertIn(horario, self.aula.horarios_ocupados)
        self.assertIn(horario, self.materia.horarios)

    def test_rechaza_cruce_de_profesor(self):
        primero = Horario(1, "Lunes", "08:00", "10:00")
        segundo = Horario(2, "Lunes", "09:00", "11:00")
        self.assertTrue(self.servicio.asignar(primero, self.materia, self.profesor, self.aula))
        self.assertFalse(self.servicio.asignar(segundo, self.materia, self.profesor, self.aula))
        self.assertEqual(segundo.estado, "Libre")

    def test_rechaza_horario_ya_asignado(self):
        horario = Horario(1, "Lunes", "08:00", "10:00")
        self.assertTrue(self.servicio.asignar(horario, self.materia, self.profesor, self.aula))
        self.assertFalse(self.servicio.asignar(horario, self.materia, self.profesor, self.aula))

    def test_inyeccion_de_estrategia_alternativa(self):
        servicio = ServicioAsignacionHorarios(PoliticaQueRechazaTodo())
        horario = Horario(2, "Martes", "08:00", "10:00")
        self.assertFalse(servicio.asignar(horario, self.materia, self.profesor, self.aula))
        self.assertEqual(horario.estado, "Libre")

    def test_herencia_y_polimorfismo(self):
        estudiante = Estudiante(2, "0002", "Luis", "Mora", 2)
        personas: list[Persona] = [self.profesor, estudiante]
        self.assertTrue(all(isinstance(persona, Persona) for persona in personas))
        self.assertIsNone(self.profesor.registrar())
        self.assertIsNone(estudiante.registrar())

    def test_encapsulamiento_de_aula(self):
        with self.assertRaises(AttributeError):
            _ = self.aula.__capacidad
        self.assertEqual(self.aula.capacidad, 30)

    def test_actualizar_acepta_uno_o_varios_atributos(self):
        estudiante = Estudiante(3, "0003", "Luis", "Mora", 2)
        estudiante.actualizar(nombre="Luis Alberto")
        self.assertEqual(estudiante.nombre, "Luis Alberto")
        estudiante.actualizar(apellido="Vera", nivel=4)
        self.assertEqual(estudiante.apellido, "Vera")
        self.assertEqual(estudiante.nivel, 4)

    def test_fabrica_crea_horarios(self):
        horario = FabricaHorarios().crear(3, "Miércoles", "10:00", "12:00")
        self.assertIsInstance(horario, Horario)
        self.assertEqual(horario.estado, "Libre")

    def test_fachada_asigna_horario(self):
        sistema = SistemaAulora()
        horario = Horario(4, "Jueves", "10:00", "12:00")
        self.assertTrue(sistema.asignar_horario(horario, self.materia, self.profesor, self.aula))

    def test_generacion_automatica_asigna_horario_al_estudiante(self):
        sistema = SistemaAulora()
        estudiante = Estudiante(5, "0005", "Luis", "Mora", 3)
        materia = Materia(5, "POO", "Programación", 4, 3)
        materia.asignar_profesor(self.profesor)
        horarios = [
            Horario(5, "Lunes", "08:00", "10:00"),
            Horario(6, "Martes", "08:00", "10:00"),
        ]

        resultado = sistema.generar_horario_estudiante(
            estudiante, [materia], horarios, [self.aula]
        )

        self.assertEqual(len(resultado["asignados"]), 1)
        self.assertEqual(len(resultado["pendientes"]), 0)
        self.assertIn(materia, estudiante.materias)
        self.assertEqual(horarios[0].estado, "Asignado")


if __name__ == "__main__":
    unittest.main()

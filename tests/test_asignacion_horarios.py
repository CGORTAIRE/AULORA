import unittest

from modelos import Aula, Horario, Materia, Profesor
from servicios import ServicioAsignacionHorarios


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


if __name__ == "__main__":
    unittest.main()

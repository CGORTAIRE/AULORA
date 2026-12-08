import unittest

from modelos import Aula, Carrera, Estudiante, Horario, Materia, Profesor
from servicios import SistemaAulora


class TestHistorialArrastres(unittest.TestCase):
    def setUp(self):
        self.carrera = Carrera(1, "TI", "Tecnologías", "Facultad")
        self.materia = Materia(1, "POO", "Programación", 3, 1, horas_semanales=1)
        self.carrera.agregar_materia(self.materia)
        self.alumno = Estudiante(2, "002", "Mateo", "Ponce", 2)
        self.alumno.asignar_carrera(self.carrera)
        self.profesor = Profesor(1, "001", "Ana", "Vera")
        self.profesor.agregar_disponibilidad("Lunes", "07:00", "12:00")
        self.aula = Aula(1, "A1", "Aula 1", 30, "Teoría")
        self.horario = Horario(1, "Lunes", "08:00", "09:00")
        self.assertTrue(SistemaAulora().asignar_horario(
            self.horario, self.materia, self.profesor, self.aula
        ))

    def test_no_permite_arrastre_sin_historial(self):
        with self.assertRaisesRegex(ValueError, "No existe historial"):
            self.alumno.asignar_materia_arrastre(self.materia)

    def test_no_permite_arrastrar_materia_aprobada(self):
        self.alumno.registrar_resultado_academico(self.materia, "Aprobada", 8.5)
        with self.assertRaisesRegex(ValueError, "reprobadas"):
            self.alumno.asignar_materia_arrastre(self.materia)

    def test_permite_arrastrar_materia_reprobada(self):
        self.alumno.registrar_resultado_academico(self.materia, "Reprobada", 5.2)
        self.assertTrue(self.alumno.asignar_materia_arrastre(self.materia))
        self.assertIn(self.materia, self.alumno.materias_arrastre)

    def test_rechaza_resultado_de_semestre_actual(self):
        alumno = Estudiante(3, "003", "Ana", "Loor", 1)
        alumno.asignar_carrera(self.carrera)
        with self.assertRaisesRegex(ValueError, "semestres anteriores"):
            alumno.registrar_resultado_academico(self.materia, "Reprobada")

    def test_rechaza_calificacion_fuera_de_rango(self):
        with self.assertRaisesRegex(ValueError, "entre 0 y 10"):
            self.alumno.registrar_resultado_academico(self.materia, "Reprobada", 12)


if __name__ == "__main__":
    unittest.main()

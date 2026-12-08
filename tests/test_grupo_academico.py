import unittest

from modelos import Carrera, Estudiante, GrupoAcademico, Materia


class GrupoAcademicoTest(unittest.TestCase):
    def setUp(self):
        self.carrera = Carrera(1, "TI", "Tecnologías", "Facultad")
        self.materia = Materia(1, "POO", "Programación Orientada a Objetos", 3, 2)
        self.carrera.agregar_materia(self.materia)

    def test_grupo_asigna_paralelo_y_jornada_a_sus_estudiantes(self):
        estudiante = Estudiante(1, "001", "Ana", "Vera", 2)
        estudiante.asignar_carrera(self.carrera)
        grupo = GrupoAcademico(self.carrera, 2, "B", [estudiante], [self.materia])
        self.assertEqual(estudiante.paralelo, "B")
        self.assertEqual(estudiante.jornada, "Vespertina")
        self.assertEqual(grupo.estudiantes, [estudiante])

    def test_rechaza_semestre_invalido(self):
        with self.assertRaises(ValueError):
            GrupoAcademico(self.carrera, 0, "A")

    def test_rechaza_paralelo_invalido(self):
        with self.assertRaises(ValueError):
            GrupoAcademico(self.carrera, 2, "D")

    def test_rechaza_estudiante_de_otro_semestre(self):
        estudiante = Estudiante(1, "001", "Ana", "Vera", 1)
        estudiante.asignar_carrera(self.carrera)
        with self.assertRaises(ValueError):
            GrupoAcademico(self.carrera, 2, "A", [estudiante], [self.materia])

    def test_rechaza_materia_de_otro_semestre(self):
        materia = Materia(2, "BD", "Bases de Datos", 3, 1)
        with self.assertRaises(ValueError):
            GrupoAcademico(self.carrera, 2, "A", materias=[materia])

    def test_rechaza_materia_que_no_pertenece_a_la_carrera(self):
        otra = Materia(3, "EXT", "Materia externa", 2, 2)
        with self.assertRaises(ValueError):
            GrupoAcademico(self.carrera, 2, "A", materias=[otra])

    def test_rechaza_materia_duplicada_por_codigo(self):
        copia = Materia(2, "POO", "POO copia", 3, 2)
        with self.assertRaises(ValueError):
            GrupoAcademico(self.carrera, 2, "A", materias=[self.materia, copia])


if __name__ == "__main__":
    unittest.main()

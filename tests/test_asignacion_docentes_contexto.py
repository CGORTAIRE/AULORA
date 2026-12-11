import unittest

from modelos import Carrera, GrupoAcademico, Materia, Profesor, Horario
from servicios import SistemaAulora


class AsignacionDocentesContextoTest(unittest.TestCase):
    def setUp(self):
        self.sistema = SistemaAulora()
        self.carrera = Carrera(1, 'TI', 'Tecnologías', 'Facultad')
        self.otra = Carrera(2, 'OT', 'Otra carrera', 'Facultad')
        self.base = Materia(1, 'POO', 'Programación', 3, 2)
        self.base_a = Materia(2, 'POO', 'Programación', 3, 2)
        self.base_b = Materia(3, 'POO', 'Programación', 3, 2)
        self.otro_nivel = Materia(4, 'BD', 'Base de datos', 3, 3)
        self.otra_materia = Materia(5, 'POO', 'Otra', 3, 2)
        self.carrera.agregar_materia(self.base)
        self.carrera.agregar_materia(self.otro_nivel)
        self.otra.agregar_materia(self.otra_materia)
        self.grupos = [GrupoAcademico(self.carrera, 2, 'A', materias=[self.base_a]),
                       GrupoAcademico(self.carrera, 2, 'B', materias=[self.base_b]),
                       GrupoAcademico(self.otra, 2, 'A', materias=[self.otra_materia])]
        self.profesor = Profesor(1, '1', 'Ana', 'Vera')
        self.otro_profesor = Profesor(2, '2', 'Luis', 'Mora')

    def test_consulta_carrera_y_semestre(self):
        resultado = self.sistema.consultar_materias_docentes(self.carrera, 2, self.grupos, 'Todos los paralelos')
        self.assertEqual(resultado, [(self.base, 'Sin docente')])

    def test_asignacion_todos_actualiza_catalogo_y_copias(self):
        total = self.sistema.asignar_docente(self.carrera, 2, self.grupos, 'Todos los paralelos', ['POO'], self.profesor)
        self.assertEqual(total, 3)
        for materia in (self.base, self.base_a, self.base_b):
            self.assertIs(materia.profesor, self.profesor)
        self.assertIsNone(self.otra_materia.profesor)
        self.assertIsNone(self.otro_nivel.profesor)

    def test_asignacion_paralelo_no_modifica_otros(self):
        self.sistema.asignar_docente(self.carrera, 2, self.grupos, 'B', ['POO'], self.profesor)
        self.assertIs(self.base_b.profesor, self.profesor)
        self.assertIsNone(self.base_a.profesor)
        self.assertIsNone(self.base.profesor)

    def test_rechaza_materia_ajena_sin_cambios(self):
        with self.assertRaises(ValueError):
            self.sistema.asignar_docente(self.carrera, 2, self.grupos, 'Todos los paralelos', ['POO', 'BD'], self.profesor)
        self.assertIsNone(self.base.profesor)

    def test_rechaza_cambio_con_horario_sin_modificar_otros(self):
        self.base_b.asignar_profesor(self.otro_profesor)
        self.base_b.agregar_horario(Horario(1, 'Lunes', '07:00', '09:00'))
        with self.assertRaises(ValueError):
            self.sistema.asignar_docente(self.carrera, 2, self.grupos, 'Todos los paralelos', ['POO'], self.profesor)
        self.assertIsNone(self.base.profesor)
        self.assertIsNone(self.base_a.profesor)
        self.assertIs(self.base_b.profesor, self.otro_profesor)


if __name__ == '__main__':
    unittest.main()

import unittest
import pickle
from modelos import Carrera, Materia, Profesor, Estudiante
from servicios import SistemaAulora


class TestPersonasDemo(unittest.TestCase):
    def setUp(self):
        self.sistema = SistemaAulora()

    def test_solo_personas_sin_asignaciones(self):
        profesores, estudiantes = self.sistema.generar_personas_demo([], [])
        self.assertEqual((len(profesores), len(estudiantes)), (30, 30))
        for profesor in profesores:
            self.assertTrue(profesor.especialidad)
            self.assertEqual(profesor.disponibilidad, [])
            self.assertEqual(profesor.horarios_asignados, [])
        for estudiante in estudiantes:
            self.assertIsNone(estudiante.nivel)
            self.assertIsNone(estudiante.carrera)
            self.assertIsNone(estudiante.paralelo)
            self.assertIsNone(estudiante.jornada)
            self.assertEqual(estudiante.materias, [])
            self.assertEqual(estudiante.tutorias, [])
            self.assertEqual(self.sistema.materias_tutoria(estudiante, []), [])

    def test_no_duplica_al_repetir(self):
        profesores, estudiantes = self.sistema.generar_personas_demo([], [])
        self.assertEqual(self.sistema.generar_personas_demo(profesores, estudiantes), ([], []))

    def test_conserva_personas_y_evitar_colisiones(self):
        p = Profesor(900, '1300000001', 'Docente', 'Existente', 'Matemáticas')
        e = Estudiante(800, '0990000001', 'Alumno', 'Existente', 2)
        c = Carrera(1, 'TI', 'TI', 'Facultad')
        e.asignar_carrera(c)
        p.agregar_disponibilidad('Lunes', '07:00', '09:00')
        actuales_p, actuales_e = [p], [e]
        nuevos_p, nuevos_e = self.sistema.generar_personas_demo(actuales_p, actuales_e)
        self.assertEqual((len(nuevos_p), len(nuevos_e)), (29, 29))
        self.assertEqual(actuales_p, [p])
        self.assertEqual(actuales_e, [e])
        self.assertEqual(e.nivel, 2)
        self.assertIs(e.carrera, c)
        self.assertEqual(p.disponibilidad, [('Lunes', '07:00', '09:00')])
        self.assertTrue(all(n.id_profesor > 900 for n in nuevos_p))
        self.assertTrue(all(n.id_estudiante > 800 for n in nuevos_e))

    def test_confirmacion_posterior_y_tutorias(self):
        profesores, estudiantes = self.sistema.generar_personas_demo([], [])
        e = estudiantes[0]
        c = Carrera(1, 'TI', 'TI', 'Facultad')
        m = Materia(1, 'POO', 'Programación', 2, 3, horas_semanales=2)
        c.agregar_materia(m)
        m.asignar_profesor(profesores[0])
        grupos = []
        self.assertFalse(e.asignar_materia(m))
        g = self.sistema.confirmar_semestre(e, c, 3, 'B', grupos, [])
        self.assertIs(e.carrera, c)
        self.assertEqual((e.nivel, e.paralelo, e.jornada), (3, 'B', 'Vespertina'))
        self.assertEqual(self.sistema.materias_tutoria(e, grupos), g.materias)
        self.assertEqual(self.sistema.docentes_tutoria(e, g.materias[0], grupos), [profesores[0]])

    def test_persistencia_sin_semestre_y_validacion(self):
        e = Estudiante(1, '123', 'Ana', 'Vera')
        e = pickle.loads(pickle.dumps(e))
        self.assertIsNone(e.nivel)
        self.assertIsNone(e.carrera)
        with self.assertRaises(ValueError):
            e.nivel = 0
        with self.assertRaises(ValueError):
            e.nivel = -1


if __name__ == '__main__':
    unittest.main()

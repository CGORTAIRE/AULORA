import unittest
from modelos import Aula, Carrera, Materia
from servicios import SistemaAulora
from servicios.bloques_horarios import ServicioBloquesHorarios


class TestEntornoDemo(unittest.TestCase):
    def setUp(self):
        self.sistema = SistemaAulora()
        self.carreras, self.materias, self.aulas, self.horarios, self.grupos = [], [], [], [], []

    def cargar(self):
        return self.sistema.cargar_recursos_demo(self.carreras, self.materias,
                                                self.aulas, self.horarios, self.grupos)

    def test_catalogo_original_y_personas_sin_asignar(self):
        self.assertEqual(self.cargar(), dict(carreras=1, materias=45, aulas=23,
                                            franjas=90, paralelos=24))
        docentes, estudiantes = self.sistema.generar_personas_demo([], [])
        self.assertTrue(all(not p.disponibilidad and not p.horarios_asignados for p in docentes))
        self.assertTrue(all(e.nivel is None and e.carrera is None and e.paralelo is None
                            and e.jornada is None and not e.materias for e in estudiantes))
        self.assertTrue(all(not g.estudiantes and not g.horarios for g in self.grupos))
        self.assertTrue(all(m.profesor is None for m in self.materias))
        self.assertTrue(all(m.profesor is None for g in self.grupos for m in g.materias))
        self.assertEqual(len(ServicioBloquesHorarios(self.sistema).bloques(self.horarios, 'Matutina')), 12)
        self.assertTrue(all(h.estado == 'Libre' for h in self.horarios))

    def test_horas_semanales_por_defecto_en_catalogo_y_paralelos(self):
        self.cargar()
        self.assertTrue(all(m.horas_semanales == 4 for m in self.materias))
        self.assertTrue(all(m.horas_semanales == 4 for g in self.grupos for m in g.materias))
        materia = next(m for g in self.grupos for m in g.materias if m.codigo == "TDI-406")
        materia.actualizar(horas_semanales=6)
        self.cargar()
        self.assertEqual(materia.horas_semanales, 6)

    def test_repetir_no_duplica_recursos(self):
        self.cargar()
        originales = [list(x) for x in (self.carreras, self.materias, self.aulas, self.horarios, self.grupos)]
        self.assertFalse(any(self.cargar().values()))
        self.assertEqual(originales, [self.carreras, self.materias, self.aulas, self.horarios, self.grupos])

    def test_conserva_registros_y_asignaciones_existentes(self):
        self.cargar()
        aula = self.aulas[0]
        aula.actualizar(nombre='Personalizada', capacidad=60)
        grupo = self.grupos[0]
        docente = self.sistema.generar_personas_demo([], [])[0][0]
        grupo.materias[0].asignar_profesor(docente)
        estudiante = self.sistema.generar_personas_demo([], [])[1][0]
        self.sistema.confirmar_semestre(estudiante, grupo.carrera, grupo.nivel,
                                        grupo.paralelo, self.grupos, [])
        self.assertFalse(any(self.cargar().values()))
        self.assertEqual((aula.nombre, aula.capacidad), ('Personalizada', 60))
        self.assertIs(grupo.materias[0].profesor, docente)
        self.assertIn(estudiante, grupo.estudiantes)

    def test_respeta_malla_personalizada(self):
        carrera = Carrera(7, 'TI-ULEAM', 'TI personalizada', 'Facultad')
        materia = Materia(8, 'PERSONAL', 'Materia propia', 2, 3, horas_semanales=4)
        carrera.agregar_materia(materia)
        self.carreras.append(carrera)
        self.materias.append(materia)
        self.aulas.append(Aula(50, 'A-101', 'Aula propia', 25, 'Teoría'))
        self.cargar()
        self.assertEqual(carrera.consultar_materias(), [materia])
        self.assertEqual(len(self.grupos), 3)
        self.assertEqual(self.aulas[0].nombre, 'Aula propia')
        self.assertEqual(len(self.aulas), 23)
        self.assertEqual(len({a.id_aula for a in self.aulas}), len(self.aulas))


if __name__ == '__main__':
    unittest.main()

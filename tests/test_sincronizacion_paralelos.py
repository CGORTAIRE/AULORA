"""Regresiones de la actualización de mallas en paralelos existentes."""
import unittest

from modelos import Aula, Carrera, Estudiante, GrupoAcademico, Horario, Materia, Profesor
from servicios import SistemaAulora


class TestSincronizacionParalelos(unittest.TestCase):
    def setUp(self):
        self.s = SistemaAulora()
        self.c = Carrera(1, 'TI', 'Tecnología', 'Facultad')
        self.base = Materia(1, 'POO', 'Programación', 3, 3)
        self.c.agregar_materia(self.base)
        self.alumno = Estudiante(1, '001', 'Ana', 'Paz')
        self.grupos, self.reservas = [], []
        self.a = self.s.confirmar_semestre(self.alumno, self.c, 3, 'A', self.grupos, self.reservas)
        self.b = GrupoAcademico(self.c, 3, 'B')
        self.otro_nivel = GrupoAcademico(self.c, 2, 'A')
        self.otra_carrera = Carrera(2, 'OT', 'Otra carrera', 'Facultad')
        self.otro_grupo = GrupoAcademico(self.otra_carrera, 3, 'A')
        self.grupos.extend([self.b, self.otro_nivel, self.otro_grupo])
        self.nueva = Materia(2000, 'MEC', 'Mecatrónica', 3, 3)
        self.catalogo = [self.base, self.nueva]
        self.profesor = Profesor(1, '002', 'Luis', 'Vera')
        self.franja = Horario(1, 'Lunes', '07:00', '09:00')
        self.copia = self.a.materias[0]

    def test_solo_completa_paralelos_correctos_y_no_duplica(self):
        self.s.vincular_materias(self.c, [self.nueva], self.grupos, self.catalogo)
        self.assertEqual([m.codigo for m in self.a.materias], ['POO', 'MEC'])
        self.assertEqual([m.codigo for m in self.b.materias], ['POO', 'MEC'])
        self.assertFalse(self.otro_nivel.materias or self.otro_grupo.materias)
        self.assertIsNot(self.a.materias[-1], self.b.materias[-1])
        ids = [m.id_materia for m in self.catalogo + [m for g in self.grupos for m in g.materias]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(self.s.sincronizar_materias_paralelos([self.c, self.otra_carrera], self.grupos, self.catalogo), 0)
        self.assertEqual(len(self.grupos), 4)

    def test_repara_malla_previamente_vinculada_sin_perder_reserva(self):
        self.copia.actualizar(horas_semanales=6)
        self.copia.asignar_profesor(self.profesor)
        reserva = self.s.reservar_bloque(self.a, self.copia, self.franja, [self.franja], self.reservas)
        self.c.agregar_materia(self.nueva)
        self.nueva.asignar_profesor(self.profesor)
        self.assertEqual(self.s.sincronizar_materias_paralelos([self.c], self.grupos, self.catalogo), 3)
        self.assertIs(self.a.materias[0], self.copia)
        self.assertEqual(self.copia.horas_semanales, 6)
        self.assertIs(self.copia.profesor, self.profesor)
        self.assertEqual(self.reservas, [reserva])
        self.assertIs(reserva.materia, self.copia)
        self.assertIs(self.a.materias[-1].profesor, self.profesor)
        self.assertEqual(self.a.materias[-1].horas_semanales, 4)
        self.assertFalse(self.alumno.materias or self.a.horarios)
        self.assertEqual(self.s.sincronizar_materias_paralelos([self.c], self.grupos, self.catalogo), 0)

    def test_vincular_conserva_clases_matriculas_y_docente(self):
        self.copia.actualizar(horas_semanales=2)
        self.copia.asignar_profesor(self.profesor)
        franjas = [self.franja]
        aula = Aula(1, 'A1', 'Aula 1', 30, 'Teoría')
        self.s.reservar_bloque(self.a, self.copia, self.franja, franjas, self.reservas)
        resultado = self.s.generar_desde_reservas(self.a, self.reservas, franjas, [aula])
        self.assertFalse(resultado['pendientes'])
        clases = self.alumno.consultar_horario()
        self.s.vincular_materias(self.c, [self.nueva], self.grupos, self.catalogo)
        self.assertEqual(self.alumno.consultar_horario(), clases)
        self.assertEqual(self.copia.horas_programadas, 2)
        self.assertIs(self.copia.profesor, self.profesor)
        self.assertNotIn(self.a.materias[-1], self.alumno.materias)
        self.assertEqual(self.a.materias[-1].horas_programadas, 0)

    def test_lote_duplicado_no_modifica_malla_ni_paralelos(self):
        repetida = Materia(2001, 'MEC', 'Duplicada', 3, 3)
        with self.assertRaises(ValueError):
            self.s.vincular_materias(self.c, [self.nueva, repetida], self.grupos, self.catalogo + [repetida])
        self.assertEqual(self.c.consultar_materias(), [self.base])
        self.assertEqual(self.a.materias, [self.copia])
        self.assertFalse(self.b.materias)

    def test_sincronizar_rechaza_catalogo_ambiguo_sin_modificar(self):
        repetida = Materia(3, 'POO', 'Duplicada', 3, 3)
        self.c.agregar_materia(repetida)
        with self.assertRaises(ValueError):
            self.s.sincronizar_materias_paralelos([self.c], self.grupos, self.catalogo + [repetida])
        self.assertEqual(self.a.materias, [self.copia])
        self.assertFalse(self.b.materias)


if __name__ == '__main__':
    unittest.main()

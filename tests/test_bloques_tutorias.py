import unittest
from modelos import Carrera, Materia, Profesor, Estudiante, Aula, Horario, GrupoAcademico
from servicios import SistemaAulora
from modelos.tutoria import HorarioTutoria


class TestBloquesTutorias(unittest.TestCase):
    def setUp(self):
        self.s = SistemaAulora()
        self.c = Carrera(1, 'TI', 'Tecnologia', 'Facultad')
        self.p = Profesor(1, '1000000001', 'Ana', 'Vera')
        self.p2 = Profesor(2, '1000000002', 'Luis', 'Mora')
        self.m = Materia(1, 'M1', 'Uno', 2, 1, horas_semanales=2)
        self.m2 = Materia(2, 'M2', 'Dos', 2, 1, horas_semanales=2)
        for m, p in ((self.m, self.p), (self.m2, self.p2)):
            self.c.agregar_materia(m)
            m.asignar_profesor(p)
        self.e = Estudiante(1, '1000000003', 'Eva', 'Paz', 1)
        self.e2 = Estudiante(2, '1000000004', 'Sol', 'Paz', 1)
        for e in (self.e, self.e2): e.asignar_carrera(self.c)
        self.g = GrupoAcademico(self.c, 1, 'A', [self.e, self.e2], [self.m, self.m2])
        self.aula = Aula(1, 'A1', 'Aula', 30, 'Teoría')
        self.aula_t = Aula(2, "TUT-01", "Tutorías", 10, "Tutoría")
        self.aulas = [self.aula, self.aula_t]
        self.h = [Horario(i+1, 'Lunes', f'{7+i:02d}:00', f'{8+i:02d}:00') for i in range(5)]
        self.res = []

    def disponibles(self, m):
        return self.s.bloques_disponibles(self.g, m, self.h, self.res)

    def reservar(self, m, inicio):
        h = next(h for h in self.disponibles(m) if h.hora_inicio == inicio)
        return self.s.reservar_bloque(self.g, m, h, self.h, self.res)

    def test_bloques_duran_dos_horas(self):
        self.assertEqual([(h.hora_inicio, h.hora_fin) for h in self.disponibles(self.m)],
                         [('07:00','09:00'),('09:00','11:00')])
        self.assertTrue(all(h.duracion_horas == 2 for h in self.disponibles(self.m)))

    def test_bloquea_solapes_y_restaura_al_quitar(self):
        r = self.reservar(self.m, '07:00')
        self.assertEqual([h.hora_inicio for h in self.disponibles(self.m2)], ['09:00'])
        self.assertFalse(self.disponibles(self.m))
        self.res.remove(r)
        self.assertEqual(len(self.disponibles(self.m2)), 2)

    def test_otro_paralelo_con_docente_distinto_puede_coincidir(self):
        self.reservar(self.m, '07:00')
        otro = GrupoAcademico(self.c, 1, 'A', [], [self.m2])
        self.assertIn('07:00', [h.hora_inicio for h in self.s.bloques_disponibles(otro,self.m2,self.h,self.res)])
        self.m2.asignar_profesor(self.p)
        self.assertNotIn('07:00', [h.hora_inicio for h in self.s.bloques_disponibles(otro,self.m2,self.h,self.res)])

    def test_no_inventa_bloques_al_generar(self):
        self.reservar(self.m, '07:00')
        r = self.s.generar_desde_reservas(self.g,self.res,self.h,self.aulas)
        self.assertEqual(len(r['asignados']),1)
        self.assertEqual(len(r['pendientes']),1)
        self.assertEqual(self.e.consultar_horario()[0].hora_fin,'09:00')
        self.assertEqual(self.e2.consultar_horario(),self.e.consultar_horario())
        self.assertEqual(self.res,[])
        self.assertEqual(len(self.s.generar_desde_reservas(self.g,self.res,self.h,self.aulas)['asignados']),0)

    def test_borrar_clase_libera_recursos_y_permite_reprogramar(self):
        self.reservar(self.m, '07:00')
        self.s.generar_desde_reservas(self.g, self.res, self.h, self.aulas)
        clase = self.g.horarios[0]
        self.s.borrar_clase_generada(self.g, clase)
        self.assertEqual(clase.estado, 'Libre')
        self.assertNotIn(clase, self.p.horarios_asignados)
        self.assertTrue(self.aula.esta_disponible(clase))
        self.assertNotIn(clase, self.e.consultar_horario())
        self.assertIn(self.m, self.e.materias)
        self.assertEqual(self.m.horas_programadas, 0)
        self.assertIn('07:00', [h.hora_inicio for h in self.disponibles(self.m)])
        self.reservar(self.m, '09:00')
        resultado = self.s.generar_desde_reservas(self.g, self.res, self.h, self.aulas)
        self.assertEqual(len(resultado['asignados']), 1)
        self.assertEqual(self.e.consultar_horario()[0].hora_inicio, '09:00')

    def test_borrar_clase_no_afecta_otras_clases(self):
        self.reservar(self.m, '07:00')
        self.reservar(self.m2, '09:00')
        self.s.generar_desde_reservas(self.g, self.res, self.h, self.aulas)
        clase, otra = self.g.horarios
        self.s.borrar_clase_generada(self.g, clase)
        self.assertEqual(self.g.horarios, [otra])
        self.assertIn(otra, self.e.consultar_horario())
        self.assertEqual(otra.estado, 'Asignado')

    def test_borrar_rechaza_clase_de_otro_grupo_o_ya_liberada(self):
        self.reservar(self.m, '07:00')
        self.s.generar_desde_reservas(self.g, self.res, self.h, self.aulas)
        clase = self.g.horarios[0]
        otro = GrupoAcademico(self.c, 1, 'B', [], [self.m2])
        with self.assertRaises(ValueError):
            self.s.borrar_clase_generada(otro, clase)
        self.assertEqual(clase.estado, 'Asignado')
        self.s.borrar_clase_generada(self.g, clase)
        with self.assertRaises(ValueError):
            self.s.borrar_clase_generada(self.g, clase)

    def test_horas_impares_no_se_redondean(self):
        self.m.horas_semanales = 3
        self.assertEqual(self.disponibles(self.m),[])
        self.assertEqual(self.m.horas_semanales,3)

    def test_falta_aula_revierte_reserva(self):
        self.reservar(self.m,'07:00')
        r = self.s.generar_desde_reservas(self.g,self.res,self.h,[])
        self.assertFalse(r['asignados'])
        self.assertEqual(len(self.res),1)
        self.assertFalse(self.m.horarios)

    def test_tutoria_es_individual_y_bloquea_recursos(self):
        self.reservar(self.m,'07:00')
        self.s.generar_desde_reservas(self.g,self.res,self.h,self.aulas)
        self.p2.agregar_disponibilidad('Lunes','07:00','12:00')
        opciones = self.s.horarios_tutoria(self.e,self.m2,self.p2,self.h,self.aulas,self.res)
        self.assertNotIn('07:00',[h.hora_inicio for h in opciones])
        franja = next(h for h in opciones if h.dia_semana == 'Lunes' and h.hora_inicio == '11:00')
        t = self.s.asignar_tutoria(self.e,self.m2,self.p2,franja,self.aula_t,self.h,self.aulas,self.res)
        self.assertIsInstance(t,HorarioTutoria)
        self.assertIn(t,self.e.consultar_horario())
        self.assertNotIn(t,self.e2.consultar_horario())
        self.assertFalse(self.m2.horarios)
        self.assertIn(t,self.p2.horarios_asignados)
        self.assertIn('09:00',[h.hora_inicio for h in self.disponibles(self.m2)])
        self.assertFalse(self.aula_t.esta_disponible(franja))
        self.assertNotIn('Lunes', [h.dia_semana for h in self.s.horarios_tutoria(self.e,self.m2,self.p2,self.h,self.aulas,self.res,[self.g])])
        self.s.liberar_horario(t)
        self.assertNotIn(t,self.e.consultar_horario())
        self.assertTrue(self.aula_t.esta_disponible(franja))

    def test_tutoria_respeta_reserva_no_generada(self):
        self.reservar(self.m,'07:00')
        self.p2.agregar_disponibilidad('Lunes','07:00','12:00')
        opciones = self.s.horarios_tutoria(self.e,self.m2,self.p2,self.h,self.aulas,self.res)
        self.assertEqual([h.hora_inicio for h in opciones if h.dia_semana == 'Lunes'], ['11:00'])

    def test_disponibilidad_contigua_no_exige_reintroducir_horas(self):
        self.p.agregar_disponibilidad('Lunes','07:00','08:00')
        self.p.agregar_disponibilidad('Lunes','08:00','09:00')
        self.assertTrue(self.p.consultar_disponibilidad(Horario(99,'Lunes','07:00','09:00')))
        self.assertFalse(self.p.consultar_disponibilidad(Horario(99,'Lunes','08:00','10:00')))

import unittest
from modelos import Carrera, Materia, Profesor, Estudiante, Aula, Horario, GrupoAcademico
from servicios import SistemaAulora


class TestContextoTutorias(unittest.TestCase):
    def setUp(self):
        self.s = SistemaAulora()
        self.c = Carrera(1, 'TI', 'Tecnologia', 'Facultad')
        self.p = Profesor(1, '1000000001', 'Ana', 'Vera')
        self.p2 = Profesor(2, '1000000002', 'Luis', 'Mora')
        self.base = Materia(1, 'M1', 'Uno', 2, 1, horas_semanales=2)
        self.otra = Materia(2, 'M2', 'Dos', 2, 3, horas_semanales=2)
        for m in (self.base, self.otra):
            self.c.agregar_materia(m)
            m.asignar_profesor(self.p)
        self.e = Estudiante(1, '1000000003', 'Eva', 'Paz', 1)
        self.grupos = []
        self.res = []
        self.h = [Horario(i+1, 'Lunes', f'{7+i:02d}:00', f'{8+i:02d}:00') for i in range(5)]
        self.a = Aula(1,'A1','Aula',30,'Teoría')
        self.a2 = Aula(2,'TUT-01','Tutoría 1',10,'Tutoría')
        self.a3 = Aula(3,'TUT-02','Tutoría 2',10,'Tutoría')
        for p in (self.p, self.p2):
            p.agregar_disponibilidad('Lunes','07:00','12:00')

    def confirmar(self, nivel=3, paralelo='A'):
        return self.s.confirmar_semestre(self.e,self.c,nivel,paralelo,self.grupos,self.res)

    def test_no_confirmado_no_muestra_materias(self):
        self.e.asignar_carrera(self.c)
        self.assertEqual(self.s.materias_tutoria(self.e,self.grupos),[])

    def test_confirma_y_filtra_semestre_docente_del_paralelo(self):
        g = self.confirmar()
        m = g.materias[0]
        m.asignar_profesor(self.p2)
        self.assertEqual(self.e.nivel,3)
        self.assertEqual(self.s.materias_tutoria(self.e,self.grupos),[m])
        self.assertEqual(self.s.docentes_tutoria(self.e,m,self.grupos),[self.p2])
        self.assertEqual(self.s.docentes_tutoria(self.e,self.base,self.grupos),[])
        self.assertIs(self.confirmar(),g)
        self.assertEqual(len(g.estudiantes),1)

    def test_cambio_sin_clases_no_duplica_estudiante(self):
        g = self.confirmar()
        nuevo = self.confirmar(1,'B')
        self.assertNotIn(self.e,g.estudiantes)
        self.assertIn(self.e,nuevo.estudiantes)
        self.assertEqual(self.e.nivel,1)
        self.assertEqual(self.e.jornada,'Vespertina')

    def test_reserva_y_clase_bloquean_tutoria(self):
        g = self.confirmar()
        m = g.materias[0]
        bloque = self.s.bloques_disponibles(g,m,self.h,self.res)[0]
        self.s.reservar_bloque(g,m,bloque,self.h,self.res)
        opciones = self.s.horarios_tutoria(self.e,m,self.p,self.h,[self.a,self.a2],self.res,self.grupos)
        self.assertEqual([h.hora_inicio for h in opciones], ['11:00'] * 6)
        self.s.generar_desde_reservas(g,self.res,self.h,[self.a])
        self.assertEqual([h.hora_inicio for h in self.s.horarios_tutoria(self.e,m,self.p,self.h,[self.a,self.a2],self.res,self.grupos)],['11:00'] * 6)
        with self.assertRaises(ValueError):
            self.confirmar(1)

    def test_aulas_ocupadas_y_docente_incorrecto(self):
        g = self.confirmar()
        m = g.materias[0]
        h = Horario(99,'Lunes','11:00','12:00')
        self.a2.ocupar(h)
        self.assertEqual(self.s.aulas_tutoria(self.e,m,self.p,h,[self.a,self.a2,self.a3],self.res,self.grupos),[self.a3])
        self.assertEqual(self.s.aulas_tutoria(self.e,m,self.p2,h,[self.a,self.a2,self.a3],self.res,self.grupos),[])
        with self.assertRaises(ValueError):
            self.s.asignar_tutoria(self.e,m,self.p,h,self.a,self.h,[self.a,self.a2,self.a3],self.res,self.grupos)
        self.assertTrue(self.a2.esta_disponible(Horario(100,'Martes','11:00','12:00')))

    def test_confirma_en_grupo_con_clases(self):
        g = self.confirmar()
        m = g.materias[0]
        self.s.reservar_bloque(g,m,self.s.bloques_disponibles(g,m,self.h,self.res)[0],self.h,self.res)
        self.s.generar_desde_reservas(g,self.res,self.h,[self.a])
        e2 = Estudiante(2,'1000000004','Sol','Paz',1)
        self.s.confirmar_semestre(e2,self.c,3,'A',self.grupos,self.res)
        self.assertEqual(e2.consultar_horario(),self.e.consultar_horario())

    def test_confirmar_disponibilidad_de_docente_nuevo(self):
        g = self.confirmar()
        m = g.materias[0]
        nuevo = Profesor(3,'1000000005','Luz','Paz')
        m.asignar_profesor(nuevo)
        opciones = self.s.horarios_tutoria(self.e,m,nuevo,self.h,[self.a2],self.res,self.grupos)
        self.assertEqual(len(opciones),6)
        self.assertTrue(all(h.hora_inicio == '11:00' for h in opciones))
        self.assertFalse(nuevo.disponibilidad)
        t = self.s.asignar_tutoria(self.e,m,nuevo,opciones[0],self.a2,self.h,[self.a2],self.res,self.grupos)
        self.assertIn(t, nuevo.horarios_asignados)
        self.assertTrue(nuevo.disponibilidad)
        self.assertEqual(len(self.s.horarios_tutoria(self.e,m,nuevo,self.h,[self.a2],self.res,self.grupos)),5)

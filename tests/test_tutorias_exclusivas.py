import unittest
from modelos import Aula, Carrera, Materia, Estudiante, Profesor, Horario
from modelos.horario import DIAS
from servicios import SistemaAulora

class TestTutoriasExclusivas(unittest.TestCase):
    def setUp(self):
        self.s = SistemaAulora()
        self.c = Carrera(1, 'TI', 'TI', 'Facultad')
        self.c.agregar_materia(Materia(1, 'M', 'Materia', 3, 3, 'Laboratorio'))
        self.aulas = [Aula(1, 'LAB-1', 'Laboratorio', 30, 'Laboratorio')]
        self.s.preparar_aulas_tutoria(self.aulas)
        self.grupos, self.horarios, self.reservas = [], [], []

    def contexto(self, i, paralelo):
        e = Estudiante(i, str(1000000000+i), 'Alumno', str(i))
        p = Profesor(i, str(2000000000+i), 'Docente', str(i))
        g = self.s.confirmar_semestre(e, self.c, 3, paralelo, self.grupos, self.reservas)
        m = g.materias[0]
        m.asignar_profesor(p)
        return e, m, p

    def horas(self, e, m, p):
        return self.s.horarios_tutoria(e,m,p,self.horarios,self.aulas,self.reservas,self.grupos)

    def test_ultima_hora_por_jornada_sin_catalogo_ni_disponibilidad_previa(self):
        for i,(paralelo,inicio,fin) in enumerate([('A','11:00','12:00'),('B','17:00','18:00'),('C','22:00','23:00')],1):
            e,m,p = self.contexto(i,paralelo)
            self.assertEqual([(h.dia_semana,h.hora_inicio,h.hora_fin) for h in self.horas(e,m,p)], [(d,inicio,fin) for d in DIAS])
            self.assertFalse(p.disponibilidad)

    def test_aulas_exclusivas_y_no_duplicadas(self):
        self.assertEqual(self.s.preparar_aulas_tutoria(self.aulas),0)
        e,m,p = self.contexto(1,'A')
        h = self.horas(e,m,p)[0]
        aulas = self.s.aulas_tutoria(e,m,p,h,self.aulas,self.reservas,self.grupos)
        self.assertEqual([a.codigo for a in aulas], [f'TUT-{i:02d}' for i in range(1,6)])
        p.habilitar_bloque('Lunes','07:00','09:00')
        self.assertFalse(self.s.asignar_horario(Horario(30,'Lunes','07:00','09:00'),m,p,aulas[0]))

    def test_aula_se_bloquea_solo_en_la_hora_ocupada(self):
        e,m,p = self.contexto(1,'A')
        h = self.horas(e,m,p)[0]
        aula = self.aulas[1]
        t = self.s.asignar_tutoria(e,m,p,h,aula,self.horarios,self.aulas,self.reservas,self.grupos)
        self.assertNotIn(h.dia_semana,[f.dia_semana for f in self.horas(e,m,p)])
        # Otro semestre, misma jornada y otro docente: solo se excluye el aula ocupada.
        self.c.agregar_materia(Materia(2, 'M2', 'Otra materia', 3, 2))
        e2 = Estudiante(2,'1000000002','Otro','Alumno')
        g = self.s.confirmar_semestre(e2,self.c,2,'A',self.grupos,self.reservas)
        p2 = Profesor(2,'2000000002','Otro','Docente')
        m2 = g.materias[0]
        m2.asignar_profesor(p2)
        self.assertIn(h.dia_semana, [f.dia_semana for f in self.horas(e2,m2,p2)])
        disponibles = self.s.aulas_tutoria(e2,m2,p2,h,self.aulas,self.reservas,self.grupos)
        self.assertEqual(len(disponibles),4)
        self.assertNotIn(aula,disponibles)
        with self.assertRaises(ValueError):
            self.s.asignar_tutoria(e2,m2,p2,h,aula,self.horarios,self.aulas,self.reservas,self.grupos)
        self.assertFalse(aula.esta_disponible(h))
        self.assertTrue(aula.esta_disponible(Horario(99,'Martes','11:00','12:00')))
        self.s.liberar_horario(t)
        self.assertTrue(aula.esta_disponible(h))

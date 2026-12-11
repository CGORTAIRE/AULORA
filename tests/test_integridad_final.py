import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from modelos import Aula, Carrera, Estudiante, GrupoAcademico, Horario, Materia, Profesor
from servicios import SistemaAulora
from servicios.persistencia import AlmacenLocal


class TestIntegridadFinal(unittest.TestCase):
    def setUp(self):
        self.s = SistemaAulora()
        self.c = Carrera(1, 'TI', 'Tecnología', 'Facultad')
        self.m = Materia(1, 'M', 'Materia', 3, 1)
        self.c.agregar_materia(self.m)
        self.p = Profesor(1, '001', 'Ana', 'Vera')
        self.p.agregar_disponibilidad('Lunes', '07:00', '23:00')
        self.p.agregar_disponibilidad('Martes', '07:00', '23:00')
        self.a = Aula(1, 'A1', 'Aula', 30, 'Teoría')
        self.e = Estudiante(1, '002', 'Luis', 'Paz')
        self.grupos, self.reservas = [], []
        self.g = self.s.confirmar_semestre(self.e, self.c, 1, 'A', self.grupos, self.reservas)
        self.copia = self.g.materias[0]
        self.copia.asignar_profesor(self.p)

    def test_ruta_antigua_rechaza_bloques_desplazados_y_horas_tutoria(self):
        for inicio, fin in [('08:00', '10:00'), ('11:00','12:00'), ('18:00','19:00')]:
            h = Horario(1,'Lunes',inicio,fin)
            self.assertFalse(self.s.asignar_horario(h,self.copia,self.p,self.a))
            self.assertEqual(h.estado, 'Libre')

    def test_no_excede_horas_semanales(self):
        self.copia.horas_semanales = 2
        h = Horario(1,'Lunes','07:00','09:00')
        self.assertTrue(self.s.asignar_horario(h,self.copia,self.p,self.a))
        self.assertFalse(self.s.asignar_horario(Horario(2,'Martes','07:00','09:00'),self.copia,self.p,self.a))
        self.assertEqual(self.copia.horas_programadas,2)

    def test_edicion_rechaza_otras_jornadas_y_reservas(self):
        h = Horario(1,'Lunes','07:00','09:00')
        self.assertTrue(self.s.asignar_horario(h,self.copia,self.p,self.a))
        for inicio,fin in [('13:00','15:00'),('11:00','12:00'),('08:00','10:00')]:
            self.assertFalse(self.s.editar_horario(h,'Martes',inicio,fin,self.p,self.a,grupo=self.g))
            self.assertEqual((h.dia_semana,h.hora_inicio),('Lunes','07:00'))
        otra = Materia(2,'N','Nueva',2,1)
        self.s.vincular_materias(self.c,[otra],self.grupos,[self.m,otra])
        copia = self.g.materias[-1]
        copia.asignar_profesor(self.p)
        nueva = Horario(3,'Martes','07:00','09:00')
        self.s.reservar_bloque(self.g,copia,nueva,[nueva],self.reservas)
        self.assertFalse(self.s.editar_horario(h,'Martes','07:00','09:00',self.p,self.a,grupo=self.g,reservas=self.reservas))
        self.assertEqual(h.estado,'Asignado')

    def test_materia_en_uso_no_se_elimina_del_catalogo(self):
        h = Horario(1,'Lunes','07:00','09:00')
        self.s.reservar_bloque(self.g,self.copia,h,[h],self.reservas)
        with self.assertRaises(ValueError):
            self.s.desvincular_registro_academico(self.m,[self.c],self.grupos,self.reservas,[self.e])
        self.assertIn(self.m,self.c.consultar_materias())
        self.assertIn(self.copia,self.g.materias)

    def test_desvincular_materia_libre_retirando_copias(self):
        self.s.desvincular_registro_academico(self.m,[self.c],self.grupos,self.reservas,[self.e])
        self.assertEqual(self.c.consultar_materias(),[])
        self.assertEqual(self.g.materias,[])

    def test_carrera_con_estudiantes_no_se_elimina(self):
        with self.assertRaises(ValueError):
            self.s.desvincular_registro_academico(self.c,[self.c],self.grupos,self.reservas,[self.e])
        self.assertIn(self.g,self.grupos)

    def test_carrera_vacia_retirando_paralelos(self):
        carrera = Carrera(2,'C2','Otra','Facultad')
        grupo = GrupoAcademico(carrera,1,'A')
        self.grupos.append(grupo)
        self.s.desvincular_registro_academico(carrera,[self.c,carrera],self.grupos,[],[self.e])
        self.assertNotIn(grupo,self.grupos)
        self.assertIn(self.g,self.grupos)

    def test_vincular_actualiza_copias_sin_compartir_objetos(self):
        nueva = Materia(2,'N','Nueva',3,1)
        self.s.vincular_materias(self.c,[nueva],self.grupos,[self.m,nueva])
        self.assertIn(nueva,self.c.consultar_materias())
        copia = self.g.materias[-1]
        self.assertEqual(copia.codigo,nueva.codigo)
        self.assertIsNot(copia,nueva)

    def test_guardado_atomico_conserva_version_anterior_si_falla(self):
        with tempfile.TemporaryDirectory() as directorio:
            ruta = Path(directorio)/'aulora.pkl'
            AlmacenLocal.guardar(ruta,{'materias':[self.m]})
            original = ruta.read_bytes()
            with patch('servicios.persistencia.pickle.dump',side_effect=OSError('fallo simulado')):
                with self.assertRaises(OSError):
                    AlmacenLocal.guardar(ruta,{'materias':[]})
            self.assertEqual(ruta.read_bytes(),original)
            self.assertEqual(len(list(ruta.parent.iterdir())),1)
            self.assertEqual(AlmacenLocal.cargar(ruta)['materias'][0].codigo,'M')

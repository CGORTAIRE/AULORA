import unittest

from modelos import Horario
from modelos.horario import DIAS
from servicios import SistemaAulora
from servicios.bloques_horarios import ServicioBloquesHorarios
from servicios.entorno_demo import ServicioEntornoDemo


class TestJornadasFijas(unittest.TestCase):
    def setUp(self):
        self.servicio = ServicioBloquesHorarios(SistemaAulora())
        self.horarios = [Horario(i, dia, inicio, fin)
                         for i, (dia, (inicio, fin)) in enumerate(
                             (d, f) for d in DIAS for f in ServicioEntornoDemo.FRANJAS)]

    def test_dos_bloques_fijos_diarios_en_cada_jornada(self):
        esperados = {'Matutina': [('07:00', '09:00'), ('09:00', '11:00')],
                     'Vespertina': [('13:00', '15:00'), ('15:00', '17:00')],
                     'Nocturna': [('18:00', '20:00'), ('20:00', '22:00')]}
        for jornada, pares in esperados.items():
            bloques = self.servicio.bloques(self.horarios, jornada)
            for dia in DIAS:
                self.assertEqual([(h.hora_inicio, h.hora_fin) for h in bloques
                                  if h.dia_semana == dia], pares)

    def test_horas_para_tutorias_fuera_de_clases(self):
        for jornada, inicio, fin in [('Matutina','11:00','12:00'),
                                     ('Vespertina','17:00','18:00'),
                                     ('Nocturna','22:00','23:00')]:
            clases = self.servicio.bloques(self.horarios, jornada)
            tutorias = self.servicio.franjas_tutoria(self.horarios, jornada)
            for dia in DIAS:
                h = next(h for h in tutorias if (h.dia_semana,h.hora_inicio,h.hora_fin)
                         == (dia,inicio,fin))
                self.assertFalse(any(h.se_solapa_con(c) for c in clases))
                self.assertEqual(h.duracion_horas, 1)

    def test_catalogo_incompleto_no_desplaza_el_inicio_de_bloque(self):
        catalogo = [Horario(1,'Lunes','08:00','12:00')]
        self.assertEqual([(h.hora_inicio,h.hora_fin)
                          for h in self.servicio.bloques(catalogo,'Matutina')], [('09:00','11:00')])

    def test_no_se_unen_franjas_separadas_por_huecos(self):
        catalogo = [Horario(1,'Lunes','07:00','07:30'), Horario(2,'Lunes','08:00','09:00')]
        self.assertEqual(self.servicio.bloques(catalogo,'Matutina'), [])

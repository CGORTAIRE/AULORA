import unittest

from modelos.horario import Horario
from modelos.profesor import Profesor


class TestDisponibilidadProfesor(unittest.TestCase):
    def setUp(self):
        self.profesor = Profesor(1, "1300000001", "Ana", "Vera", "Programación")

    def test_registra_disponibilidad_valida(self):
        self.profesor.agregar_disponibilidad("Lunes", "08:00", "12:00")
        self.assertEqual(self.profesor.disponibilidad, [("Lunes", "08:00", "12:00")])

    def test_rechaza_dia_invalido(self):
        with self.assertRaises(ValueError):
            self.profesor.agregar_disponibilidad("Domingo", "08:00", "12:00")

    def test_rechaza_hora_mal_formada(self):
        with self.assertRaises(ValueError):
            self.profesor.agregar_disponibilidad("Lunes", "8:00", "12:00")

    def test_rechaza_intervalo_invertido(self):
        with self.assertRaises(ValueError):
            self.profesor.agregar_disponibilidad("Lunes", "12:00", "08:00")

    def test_rechaza_disponibilidades_que_se_cruzan(self):
        self.profesor.agregar_disponibilidad("Lunes", "08:00", "12:00")
        with self.assertRaises(ValueError):
            self.profesor.agregar_disponibilidad("Lunes", "11:00", "14:00")

    def test_acepta_intervalos_contiguos(self):
        self.profesor.agregar_disponibilidad("Lunes", "08:00", "12:00")
        self.profesor.agregar_disponibilidad("Lunes", "12:00", "14:00")
        self.assertEqual(len(self.profesor.disponibilidad), 2)

    def test_sin_disponibilidad_registrada_no_esta_disponible(self):
        horario = Horario(3, "Lunes", "09:00", "10:00")
        self.assertFalse(self.profesor.consultar_disponibilidad(horario))

    def test_consulta_respetando_disponibilidad(self):
        self.profesor.agregar_disponibilidad("Lunes", "08:00", "12:00")
        dentro = Horario(1, "Lunes", "09:00", "10:00")
        fuera = Horario(2, "Lunes", "13:00", "14:00")
        self.assertTrue(self.profesor.consultar_disponibilidad(dentro))
        self.assertFalse(self.profesor.consultar_disponibilidad(fuera))


if __name__ == "__main__":
    unittest.main()

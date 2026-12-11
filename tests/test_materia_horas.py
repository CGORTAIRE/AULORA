import unittest

from modelos import Materia


class TestHorasSemanalesMateria(unittest.TestCase):
    def test_creditos_no_se_convierten_automaticamente_en_horas(self):
        for creditos in (2, 2.5, 3, 4):
            materia = Materia(1, "POO", "Programación", creditos, 2)
            self.assertEqual(materia.horas_semanales, 4)

    def test_horas_por_defecto_se_pueden_ajustar(self):
        materia = Materia(1, "POO", "Programación", 3, 2)
        materia.actualizar(horas_semanales=6)
        self.assertEqual(materia.horas_semanales, 6)

    def test_acepta_horas_semanales_enteras(self):
        materia = Materia(1, "POO", "Programación", 3, 2, horas_semanales=4)
        self.assertEqual(materia.horas_semanales, 4)

    def test_rechaza_horas_semanales_fraccionarias(self):
        with self.assertRaises(ValueError):
            Materia(1, "POO", "Programación", 3, 2, horas_semanales=2.5)

    def test_rechaza_horas_semanales_fuera_de_rango(self):
        for valor in (0, 41, -1):
            with self.assertRaises(ValueError):
                Materia(1, "POO", "Programación", 3, 2, horas_semanales=valor)


if __name__ == "__main__":
    unittest.main()

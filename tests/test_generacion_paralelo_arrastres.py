import unittest

from modelos import Aula, Carrera, Estudiante, GrupoAcademico, Horario, Materia, Profesor
from servicios import SistemaAulora


def disponibilidad_completa(profesor):
    for dia in ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"):
        profesor.agregar_disponibilidad(dia, "07:00", "22:00")


class TestGeneracionParaleloConArrastres(unittest.TestCase):
    def test_un_arrastre_no_bloquea_a_todo_el_paralelo(self):
        sistema = SistemaAulora()
        carrera = Carrera(1, "TI", "Tecnologías", "Facultad")

        docente_grupo = Profesor(1, "001", "Ana", "Grupo")
        docente_arrastre_1 = Profesor(2, "002", "Luis", "Arrastre")
        docente_arrastre_2 = Profesor(3, "003", "Eva", "Arrastre")
        for docente in (docente_grupo, docente_arrastre_1, docente_arrastre_2):
            disponibilidad_completa(docente)

        arrastre_lunes = Materia(1, "A1", "Arrastre lunes", 2, 1)
        arrastre_martes = Materia(2, "A2", "Arrastre martes", 2, 1)
        materia_actual = Materia(3, "ACT", "Materia actual", 3, 2, horas_semanales=1)
        for materia in (arrastre_lunes, arrastre_martes, materia_actual):
            carrera.agregar_materia(materia)
        arrastre_lunes.asignar_profesor(docente_arrastre_1)
        arrastre_martes.asignar_profesor(docente_arrastre_2)
        materia_actual.asignar_profesor(docente_grupo)

        aula_arrastre = Aula(1, "A1", "Aula de arrastres", 30, "Teoría")
        aula_grupo = Aula(2, "A2", "Aula del paralelo", 30, "Teoría")
        lunes = Horario(1, "Lunes", "08:00", "09:00")
        martes = Horario(2, "Martes", "08:00", "09:00")
        self.assertTrue(sistema.asignar_horario(lunes, arrastre_lunes, docente_arrastre_1, aula_arrastre))
        self.assertTrue(sistema.asignar_horario(martes, arrastre_martes, docente_arrastre_2, aula_arrastre))

        estudiante_con_arrastre = Estudiante(1, "100", "Alumno", "Uno", 2)
        estudiante_libre = Estudiante(2, "200", "Alumno", "Dos", 2)
        for estudiante in (estudiante_con_arrastre, estudiante_libre):
            estudiante.asignar_carrera(carrera)
        # El arrastre exige historial: las dos materias figuran como reprobadas.
        estudiante_con_arrastre.registrar_resultado_academico(arrastre_lunes, "Reprobada", 5)
        estudiante_con_arrastre.registrar_resultado_academico(arrastre_martes, "Reprobada", 5)
        estudiante_con_arrastre.asignar_materia_arrastre(arrastre_lunes)
        estudiante_con_arrastre.asignar_materia_arrastre(arrastre_martes)

        grupo = GrupoAcademico(
            carrera, 2, "A", [estudiante_con_arrastre, estudiante_libre],
            [materia_actual]
        )
        resultado = sistema.generar_horario_grupo(grupo, [
            Horario(3, "Lunes", "08:00", "09:00"),
            Horario(4, "Martes", "08:00", "09:00"),
        ], [aula_grupo])

        self.assertEqual(len(resultado["asignados"]), 1)
        self.assertIn(materia_actual, estudiante_libre.materias)
        self.assertNotIn(materia_actual, estudiante_con_arrastre.materias)
        self.assertTrue(any("Alumno Uno" in motivo for _, motivo in resultado["pendientes"]))


if __name__ == "__main__":
    unittest.main()

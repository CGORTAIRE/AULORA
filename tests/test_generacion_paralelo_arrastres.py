import unittest

from modelos import Aula, Carrera, Estudiante, GrupoAcademico, Horario, Materia, Profesor
from servicios import SistemaAulora


def disponibilidad_completa(profesor):
    for dia in ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"):
        profesor.agregar_disponibilidad(dia, "07:00", "22:00")


class TestGeneracionParaleloConArrastres(unittest.TestCase):
    def test_programa_todas_las_materias_regulares_sin_cruzar_arrastre(self):
        sistema = SistemaAulora()
        carrera = Carrera(10, "TI2", "Tecnologías", "Facultad")
        docente_arrastre = Profesor(10, "010", "Docente", "Arrastre")
        docente_a = Profesor(11, "011", "Docente", "A")
        docente_b = Profesor(12, "012", "Docente", "B")
        for docente in (docente_arrastre, docente_a, docente_b):
            disponibilidad_completa(docente)

        arrastre = Materia(10, "PREV", "Materia pendiente", 2, 1, horas_semanales=2)
        regular_a = Materia(11, "ACT-A", "Materia regular A", 3, 2, horas_semanales=2)
        regular_b = Materia(12, "ACT-B", "Materia regular B", 3, 2, horas_semanales=2)
        for materia in (arrastre, regular_a, regular_b):
            carrera.agregar_materia(materia)
        arrastre.asignar_profesor(docente_arrastre)
        regular_a.asignar_profesor(docente_a)
        regular_b.asignar_profesor(docente_b)

        aula = Aula(10, "A-10", "Aula", 35, "Teoría")
        clase_arrastre = Horario(10, "Lunes", "07:00", "09:00")
        self.assertTrue(sistema.asignar_horario(
            clase_arrastre, arrastre, docente_arrastre, aula
        ))

        alumno = Estudiante(10, "0100", "Paul", "Zambrano", 2)
        alumno.asignar_carrera(carrera)
        alumno.registrar_resultado_academico(arrastre, "Reprobada", 5.0)
        alumno.asignar_materia_arrastre(arrastre)
        grupo = GrupoAcademico(carrera, 2, "A", [alumno], [regular_a, regular_b])

        franjas = [
            Horario(i, dia, inicio, fin)
            for i, (dia, inicio, fin) in enumerate([
                ("Lunes", "07:00", "09:00"), ("Lunes", "09:00", "11:00"),
                ("Martes", "07:00", "09:00"), ("Martes", "09:00", "11:00"),
                ("Miércoles", "07:00", "09:00"), ("Miércoles", "09:00", "11:00"),
                ("Jueves", "07:00", "09:00"), ("Jueves", "09:00", "11:00"),
            ], start=20)
        ]
        resultado = sistema.generar_horario_grupo(grupo, franjas, [aula])

        self.assertEqual(len(resultado["pendientes"]), 0, resultado["pendientes"])
        self.assertEqual({m.codigo for m, _, _ in resultado["asignados"]}, {"ACT-A", "ACT-B"})
        self.assertIn(regular_a, alumno.materias)
        self.assertIn(regular_b, alumno.materias)
        self.assertTrue(all(
            not h.se_solapa_con(clase_arrastre)
            for materia in (regular_a, regular_b) for h in materia.horarios
        ))

    def test_matricula_materias_regulares_ya_programadas_en_horario_individual(self):
        sistema = SistemaAulora()
        carrera = Carrera(20, "TI3", "Tecnologías", "Facultad")
        docente_arrastre = Profesor(20, "020", "Docente", "Arrastre")
        docente_regular = Profesor(21, "021", "Docente", "Regular")
        disponibilidad_completa(docente_arrastre)
        disponibilidad_completa(docente_regular)

        arrastre = Materia(20, "PREV-2", "Programación previa", 2, 1, horas_semanales=2)
        regular_libre = Materia(21, "REG-201", "Matemáticas Discretas", 3, 2, horas_semanales=2)
        regular_choque = Materia(22, "REG-202", "Sistemas Operativos", 3, 2, horas_semanales=2)
        for materia in (arrastre, regular_libre, regular_choque):
            carrera.agregar_materia(materia)
        arrastre.asignar_profesor(docente_arrastre)
        regular_libre.asignar_profesor(docente_regular)
        regular_choque.asignar_profesor(docente_regular)

        aula = Aula(20, "LAB-20", "Laboratorio", 40, "Teoría")
        aula_choque = Aula(21, "LAB-21", "Laboratorio", 40, "Teoría")
        clase_arrastre = Horario(20, "Miércoles", "07:00", "09:00")
        clase_regular_libre = Horario(21, "Lunes", "09:00", "11:00")
        clase_regular_choque = Horario(22, "Miércoles", "07:00", "09:00")
        self.assertTrue(sistema.asignar_horario(
            clase_arrastre, arrastre, docente_arrastre, aula
        ))
        self.assertTrue(sistema.asignar_horario(
            clase_regular_libre, regular_libre, docente_regular, aula
        ))
        # La segunda clase se preconfigura en otra franja libre de docente/aula,
        # pero coincide con el arrastre del estudiante.
        docente_choque = Profesor(22, "022", "Docente", "Choque")
        disponibilidad_completa(docente_choque)
        regular_choque.asignar_profesor(docente_choque)
        # Usa otra aula: el test debe aislar el cruce del estudiante,
        # no provocar una doble reserva física del mismo laboratorio.
        self.assertTrue(sistema.asignar_horario(
            clase_regular_choque, regular_choque, docente_choque, aula_choque
        ))

        alumno = Estudiante(20, "0200", "Paul", "Zambrano", 2)
        alumno.asignar_carrera(carrera)
        alumno.registrar_resultado_academico(arrastre, "Reprobada", 5.0)
        alumno.asignar_materia_arrastre(arrastre)
        grupo = GrupoAcademico(carrera, 2, "A", [alumno], [regular_libre, regular_choque])

        resultado = sistema.generar_horario_grupo(grupo, [], [aula])

        self.assertIn(regular_libre, alumno.materias)
        self.assertNotIn(regular_choque, alumno.materias)
        self.assertTrue(any(m is regular_choque for m, _ in resultado["pendientes"]))
        self.assertEqual(len(alumno.consultar_horario()), 2)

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
        materia_actual = Materia(3, "ACT", "Materia actual", 3, 2, horas_semanales=2)
        for materia in (arrastre_lunes, arrastre_martes, materia_actual):
            carrera.agregar_materia(materia)
        arrastre_lunes.asignar_profesor(docente_arrastre_1)
        arrastre_martes.asignar_profesor(docente_arrastre_2)
        materia_actual.asignar_profesor(docente_grupo)

        aula_arrastre = Aula(1, "A1", "Aula de arrastres", 30, "Teoría")
        aula_grupo = Aula(2, "A2", "Aula del paralelo", 30, "Teoría")
        lunes = Horario(1, "Lunes", "07:00", "09:00")
        martes = Horario(2, "Martes", "07:00", "09:00")
        self.assertTrue(sistema.asignar_horario(lunes, arrastre_lunes, docente_arrastre_1, aula_arrastre))
        self.assertTrue(sistema.asignar_horario(martes, arrastre_martes, docente_arrastre_2, aula_arrastre))

        estudiante_con_arrastre = Estudiante(1, "100", "Alumno", "Uno", 2)
        estudiante_libre = Estudiante(2, "200", "Alumno", "Dos", 2)
        for estudiante in (estudiante_con_arrastre, estudiante_libre):
            estudiante.asignar_carrera(carrera)
        estudiante_con_arrastre.registrar_resultado_academico(arrastre_lunes, "Reprobada", 5.0)
        estudiante_con_arrastre.registrar_resultado_academico(arrastre_martes, "Reprobada", 4.5)
        estudiante_con_arrastre.asignar_materia_arrastre(arrastre_lunes)
        estudiante_con_arrastre.asignar_materia_arrastre(arrastre_martes)

        grupo = GrupoAcademico(
            carrera, 2, "A", [estudiante_con_arrastre, estudiante_libre],
            [materia_actual]
        )
        resultado = sistema.generar_horario_grupo(grupo, [
            Horario(3, "Lunes", "07:00", "09:00"),
            Horario(4, "Martes", "07:00", "09:00"),
        ], [aula_grupo])

        self.assertEqual(len(resultado["asignados"]), 1)
        self.assertIn(materia_actual, estudiante_libre.materias)
        self.assertNotIn(materia_actual, estudiante_con_arrastre.materias)
        self.assertTrue(any("Alumno Uno" in motivo for _, motivo in resultado["pendientes"]))


if __name__ == "__main__":
    unittest.main()

import unittest

from modelos import GrupoAcademico, Aula, Carrera, Estudiante, Horario, Materia, Persona, Profesor
from servicios import (
    FabricaHorarios,
    PoliticaAsignacion,
    ServicioAsignacionHorarios,
    ServicioGeneracionHorarios,
    SistemaAulora,
)


class PoliticaQueRechazaTodo(PoliticaAsignacion):
    """Estrategia alternativa usada para comprobar la inyección."""

    def es_valida(self, horario, profesor, aula):
        return False


class ServicioAsignacionHorariosTest(unittest.TestCase):
    def setUp(self):
        self.servicio = ServicioAsignacionHorarios()
        self.profesor = Profesor(1, "0001", "Ana", "Pérez")
        for dia in ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"):
            self.profesor.agregar_disponibilidad(dia, "07:00", "22:00")
        self.aula = Aula(1, "A-1", "Aula 1", 30, "Teoría")
        self.materia = Materia(1, "POO", "Programación", 4, 3, horas_semanales=4)

    def test_asigna_si_no_existen_conflictos(self):
        horario = Horario(1, "Lunes", "08:00", "10:00")
        self.assertTrue(self.servicio.asignar(horario, self.materia, self.profesor, self.aula))
        self.assertEqual(horario.estado, "Asignado")
        self.assertIn(horario, self.profesor.horarios_asignados)
        self.assertIn(horario, self.aula.horarios_ocupados)
        self.assertIn(horario, self.materia.horarios)

    def test_rechaza_cruce_de_profesor(self):
        primero = Horario(1, "Lunes", "08:00", "10:00")
        segundo = Horario(2, "Lunes", "09:00", "11:00")
        self.assertTrue(self.servicio.asignar(primero, self.materia, self.profesor, self.aula))
        self.assertFalse(self.servicio.asignar(segundo, self.materia, self.profesor, self.aula))
        self.assertEqual(segundo.estado, "Libre")

    def test_rechaza_horario_ya_asignado(self):
        horario = Horario(1, "Lunes", "08:00", "10:00")
        self.assertTrue(self.servicio.asignar(horario, self.materia, self.profesor, self.aula))
        self.assertFalse(self.servicio.asignar(horario, self.materia, self.profesor, self.aula))

    def test_inyeccion_de_estrategia_alternativa(self):
        servicio = ServicioAsignacionHorarios(PoliticaQueRechazaTodo())
        horario = Horario(2, "Martes", "08:00", "10:00")
        self.assertFalse(servicio.asignar(horario, self.materia, self.profesor, self.aula))
        self.assertEqual(horario.estado, "Libre")

    def test_herencia_y_polimorfismo(self):
        estudiante = Estudiante(2, "0002", "Luis", "Mora", 2)
        personas: list[Persona] = [self.profesor, estudiante]
        self.assertTrue(all(isinstance(persona, Persona) for persona in personas))
        self.assertIsNone(self.profesor.registrar())
        self.assertIsNone(estudiante.registrar())

    def test_encapsulamiento_de_aula(self):
        with self.assertRaises(AttributeError):
            _ = self.aula.__capacidad
        self.assertEqual(self.aula.capacidad, 30)

    def test_actualizar_acepta_uno_o_varios_atributos(self):
        estudiante = Estudiante(3, "0003", "Luis", "Mora", 2)
        estudiante.actualizar(nombre="Luis Alberto")
        self.assertEqual(estudiante.nombre, "Luis Alberto")
        estudiante.actualizar(apellido="Vera", nivel=4)
        self.assertEqual(estudiante.apellido, "Vera")
        self.assertEqual(estudiante.nivel, 4)

    def test_fabrica_crea_horarios(self):
        horario = FabricaHorarios().crear(3, "Miércoles", "10:00", "12:00")
        self.assertIsInstance(horario, Horario)
        self.assertEqual(horario.estado, "Libre")

    def test_fachada_asigna_horario(self):
        sistema = SistemaAulora()
        horario = Horario(4, "Jueves", "10:00", "12:00")
        self.assertTrue(sistema.asignar_horario(horario, self.materia, self.profesor, self.aula))

    def test_generacion_rechaza_materia_sin_horas_configuradas(self):
        sistema = SistemaAulora()
        materia = Materia(90, "SIN-HORAS", "Materia sin horas", 3, 3)
        materia.asignar_profesor(self.profesor)
        estudiante = Estudiante(90, "0090", "Luis", "Mora", 3)
        resultado = sistema.generar_horario_estudiante(
            estudiante, [materia],
            [Horario(90, "Lunes", "08:00", "09:00")], [self.aula]
        )
        self.assertEqual(len(resultado["pendientes"]), 1)
        self.assertEqual(estudiante.materias, [])

    def test_generacion_no_crea_cruces_entre_horas_de_la_misma_materia(self):
        sistema = SistemaAulora()
        materia = Materia(91, "DOS-HORAS", "Materia dos horas", 2, 3,
                          horas_semanales=2)
        materia.asignar_profesor(self.profesor)
        estudiante = Estudiante(91, "0091", "Ana", "Vera", 3)
        franjas = [
            Horario(91, "Lunes", "08:00", "09:00"),
            Horario(92, "Lunes", "08:30", "09:30"),
        ]
        resultado = sistema.generar_horario_estudiante(
            estudiante, [materia], franjas, [self.aula]
        )
        self.assertEqual(len(resultado["pendientes"]), 1)
        self.assertEqual(materia.horarios, [])
        self.assertTrue(all(h.estado == "Libre" for h in franjas))

    def test_generacion_automatica_asigna_horario_al_estudiante(self):
        sistema = SistemaAulora()
        estudiante = Estudiante(5, "0005", "Luis", "Mora", 3)
        materia = Materia(5, "POO", "Programación", 2, 3, horas_semanales=2)
        materia.asignar_profesor(self.profesor)
        horarios = [
            Horario(5, "Lunes", "08:00", "10:00"),
            Horario(6, "Martes", "08:00", "10:00"),
        ]

        resultado = sistema.generar_horario_estudiante(
            estudiante, [materia], horarios, [self.aula]
        )

        self.assertEqual(len(resultado["asignados"]), 1)
        self.assertEqual(len(resultado["pendientes"]), 0)
        self.assertIn(materia, estudiante.materias)
        self.assertEqual(horarios[0].estado, "Asignado")


    def test_rechaza_horas_invalidas(self):
        for inicio, fin in (("8:00", "10:00"), ("10:00", "08:00"), ("25:00", "26:00")):
            with self.assertRaises(ValueError):
                Horario(1, "Lunes", inicio, fin)

    def test_liberar_deja_todo_disponible(self):
        sistema = SistemaAulora()
        horario = Horario(7, "Viernes", "08:00", "10:00")
        sistema.asignar_horario(horario, self.materia, self.profesor, self.aula)
        self.assertTrue(sistema.liberar_horario(horario))
        self.assertEqual(horario.estado, "Libre")
        self.assertEqual(self.profesor.horarios_asignados, [])
        self.assertEqual(self.aula.horarios_ocupados, [])
        self.assertEqual(self.materia.horarios, [])

    def test_primera_asignacion_fija_docente_responsable(self):
        horario = Horario(20, "Lunes", "08:00", "10:00")
        otro = Profesor(20, "0020", "Eva", "Ruiz")
        self.assertIsNone(self.materia.profesor)
        self.assertTrue(self.servicio.asignar(horario, self.materia, self.profesor, self.aula))
        self.assertIs(self.materia.profesor, self.profesor)
        segunda = Horario(21, "Martes", "08:00", "10:00")
        self.assertFalse(self.servicio.asignar(segunda, self.materia, otro, self.aula))
        self.assertEqual(segunda.estado, "Libre")

    def test_rechaza_profesor_distinto_al_de_la_materia(self):
        self.materia.asignar_profesor(self.profesor)
        otro = Profesor(9, "0009", "Eva", "Ruiz")
        horario = Horario(8, "Lunes", "08:00", "10:00")
        self.assertFalse(self.servicio.asignar(horario, self.materia, otro, self.aula))

    def test_generacion_no_duplica_franjas_entre_estudiantes(self):
        self.materia.creditos = 2
        self.materia.horas_semanales = 2
        sistema = SistemaAulora()
        self.materia.asignar_profesor(self.profesor)
        franjas = [Horario(1, "Lunes", "08:00", "10:00"), Horario(2, "Martes", "08:00", "10:00")]
        for i in (1, 2):
            alumno = Estudiante(i, f"000{i}", "Luis", "Mora", 3)
            sistema.generar_horario_estudiante(alumno, [self.materia], franjas, [self.aula])
            self.assertIn(self.materia, alumno.materias)
        self.assertEqual(len(self.materia.horarios), 1)

    def test_aula_rechaza_capacidad_invalida(self):
        with self.assertRaises(ValueError):
            Aula(2, "A-2", "Aula 2", 0, "Teoría")


    def test_respeta_capacidad_del_aula(self):
        pequena = Aula(3, "A-3", "Aula 3", 1, "Teoría")
        self.servicio.asignar(Horario(1, "Lunes", "08:00", "10:00"), self.materia, self.profesor, pequena)
        uno, dos = (Estudiante(i, f"00{i}", "Luis", "Mora", 3) for i in (1, 2))
        self.assertTrue(uno.asignar_materia(self.materia))
        self.assertFalse(dos.asignar_materia(self.materia))
        uno.retirar_materia(self.materia)
        self.assertTrue(dos.asignar_materia(self.materia))

    def test_respeta_tipo_de_aula(self):
        practica = Materia(8, "LAB", "Redes", 3, 3, "Laboratorio", horas_semanales=2)
        horario = Horario(1, "Lunes", "08:00", "10:00")
        self.assertFalse(self.servicio.asignar(horario, practica, self.profesor, self.aula))

    def test_respeta_disponibilidad_del_profesor(self):
        # Un docente nuevo, solo disponible los martes por la mañana.
        profesor = Profesor(2, "0002", "Eva", "Ruiz")
        profesor.agregar_disponibilidad("Martes", "07:00", "12:00")
        self.assertFalse(self.servicio.asignar(
            Horario(1, "Lunes", "08:00", "10:00"), self.materia, profesor, self.aula))
        self.assertTrue(self.servicio.asignar(
            Horario(2, "Martes", "08:00", "10:00"), self.materia, profesor, self.aula))

    def test_solo_matricula_materias_de_su_carrera(self):
        carrera = Carrera(1, "TI", "Tecnologías", "Ciencias")
        alumno = Estudiante(1, "001", "Luis", "Mora", 3)
        alumno.asignar_carrera(carrera)
        self.assertFalse(alumno.asignar_materia(self.materia))
        carrera.agregar_materia(self.materia)
        self.assertTrue(alumno.asignar_materia(self.materia))

    def test_no_programa_una_clase_que_cruza_a_un_matriculado(self):
        otro = Profesor(2, "0009", "Eva", "Ruiz")
        for dia in ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"):
            otro.agregar_disponibilidad(dia, "07:00", "22:00")
        otra_aula = Aula(2, "A-2", "Aula 2", 30, "Teoría")
        segunda = Materia(2, "BD", "Datos", 4, 3, horas_semanales=2)
        alumno = Estudiante(1, "001", "Luis", "Mora", 3)
        self.servicio.asignar(Horario(1, "Lunes", "08:00", "10:00"), self.materia, self.profesor, self.aula)
        alumno.asignar_materia(self.materia)
        alumno.asignar_materia(segunda)
        self.assertFalse(self.servicio.asignar(
            Horario(2, "Lunes", "09:00", "11:00"), segunda, otro, otra_aula))


    def test_matricula_asigna_horario_automaticamente(self):
        self.materia.horas_semanales = 2
        sistema = SistemaAulora()
        self.materia.asignar_profesor(self.profesor)
        alumno = Estudiante(1, "001", "Luis", "Mora", 3)
        franjas = [Horario(1, "Lunes", "08:00", "10:00")]
        resultado = sistema.matricular(alumno, self.materia, franjas, [self.aula])
        self.assertEqual(resultado["pendientes"], [])
        self.assertEqual(alumno.consultar_horario(), franjas)

    def test_matricula_sin_franja_disponible_se_rechaza(self):
        self.materia.asignar_profesor(self.profesor)
        alumno = Estudiante(1, "001", "Luis", "Mora", 3)
        resultado = SistemaAulora().matricular(alumno, self.materia, [], [self.aula])
        self.assertEqual(len(resultado["pendientes"]), 1)
        self.assertEqual(alumno.materias, [])


    def test_programa_horas_semanales_en_dias_distintos(self):
        self.materia.creditos = 3.33
        self.materia.horas_semanales = 3
        self.materia.asignar_profesor(self.profesor)
        alumno = Estudiante(1, "001", "Luis", "Mora", 3)
        franjas = [Horario(i, dia, inicio, fin)
                   for i, (dia, inicio, fin) in enumerate(
                       (d, a, b) for d in ("Lunes", "Martes", "Miércoles")
                       for a, b in (("07:00", "08:00"), ("08:00", "09:00")))]
        SistemaAulora().matricular(alumno, self.materia, franjas, [self.aula])
        self.assertEqual(self.materia.horas_programadas, 3)
        self.assertEqual({h.dia_semana for h in alumno.consultar_horario()},
                         {"Lunes", "Martes", "Miércoles"})

    def test_si_no_alcanzan_las_franjas_no_deja_horario_a_medias(self):
        self.materia.asignar_profesor(self.profesor)
        alumno = Estudiante(1, "001", "Luis", "Mora", 3)
        franjas = [Horario(1, "Lunes", "07:00", "08:00")]
        resultado = SistemaAulora().matricular(alumno, self.materia, franjas, [self.aula])
        self.assertEqual(len(resultado["pendientes"]), 1)
        self.assertEqual(franjas[0].estado, "Libre")
        self.assertEqual(alumno.materias, [])



    def test_generacion_automatica_para_toda_la_carrera_y_nivel(self):
        sistema = SistemaAulora()
        carrera = Carrera(10, "TI", "Tecnologías", "Facultad")
        materia = Materia(10, "POO", "Programación Orientada a Objetos", 2, 1, horas_semanales=2)
        materia.asignar_profesor(self.profesor)
        carrera.agregar_materia(materia)
        estudiantes = [
            Estudiante(i, f"00{i}", "Estudiante", str(i), 1)
            for i in (1, 2, 3)
        ]
        for estudiante in estudiantes:
            estudiante.asignar_carrera(carrera)
        franjas = [
            Horario(10, "Lunes", "08:00", "09:00"),
            Horario(11, "Martes", "08:00", "09:00"),
        ]
        aula = Aula(10, "A-10", "Aula grupo", 3, "Teoría")

        resultado = sistema.generar_horario_nivel(
            carrera, 1, estudiantes, [materia], franjas, [aula]
        )

        self.assertEqual(len(resultado["estudiantes"]), 3)
        self.assertEqual(len(resultado["asignados"]), 2)
        self.assertEqual(resultado["pendientes"], [])
        for estudiante in estudiantes:
            self.assertIn(materia, estudiante.materias)
            self.assertEqual(len(estudiante.consultar_horario()), 2)

    def test_generacion_de_nivel_completa_matriculas_parciales(self):
        sistema = SistemaAulora()
        carrera = Carrera(12, "TI", "Tecnologías", "Facultad")
        materia = Materia(12, "POO", "Programación", 1, 1, horas_semanales=1)
        materia.asignar_profesor(self.profesor)
        carrera.agregar_materia(materia)
        estudiantes = [
            Estudiante(i, f"20{i}", "Estudiante", str(i), 1)
            for i in (1, 2, 3)
        ]
        for estudiante in estudiantes:
            estudiante.asignar_carrera(carrera)
        franja = Horario(13, "Jueves", "08:00", "09:00")
        self.assertTrue(sistema.asignar_horario(franja, materia, self.profesor, self.aula))
        self.assertTrue(estudiantes[0].asignar_materia(materia))

        resultado = sistema.generar_horario_nivel(
            carrera, 1, estudiantes, [materia], [franja], [self.aula]
        )

        self.assertEqual(resultado["pendientes"], [])
        self.assertTrue(all(materia in e.materias for e in estudiantes))
        self.assertEqual(len(resultado["asignados"]), 1)

    def test_generacion_de_nivel_respeta_capacidad_del_aula(self):
        sistema = SistemaAulora()
        carrera = Carrera(11, "TI", "Tecnologías", "Facultad")
        materia = Materia(11, "BD", "Bases de Datos", 1, 1, horas_semanales=1)
        materia.asignar_profesor(self.profesor)
        carrera.agregar_materia(materia)
        estudiantes = [
            Estudiante(i, f"10{i}", "Estudiante", str(i), 1)
            for i in (1, 2, 3)
        ]
        for estudiante in estudiantes:
            estudiante.asignar_carrera(carrera)
        franjas = [Horario(12, "Miércoles", "08:00", "09:00")]
        aula = Aula(11, "A-11", "Aula pequeña", 2, "Teoría")

        resultado = sistema.generar_horario_nivel(
            carrera, 1, estudiantes, [materia], franjas, [aula]
        )

        self.assertEqual(resultado["asignados"], [])
        self.assertEqual(len(resultado["pendientes"]), 1)
        self.assertEqual(franjas[0].estado, "Libre")
        self.assertTrue(all(materia not in e.materias for e in estudiantes))

    def _materia_con_dos_clases(self):
        sistema = SistemaAulora()
        self.materia.asignar_profesor(self.profesor)
        clases = [Horario(1, "Lunes", "08:00", "09:00"), Horario(2, "Martes", "08:00", "09:00")]
        for clase in clases:
            sistema.asignar_horario(clase, self.materia, self.profesor, self.aula)
        return sistema, clases

    def test_cambiar_docente_se_aplica_a_toda_la_materia(self):
        sistema, clases = self._materia_con_dos_clases()
        nuevo = Profesor(9, "0009", "Eva", "Ruiz")
        for dia in ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"):
            nuevo.agregar_disponibilidad(dia, "07:00", "22:00")
        self.assertTrue(sistema.editar_horario(clases[0], "Lunes", "08:00", "09:00", nuevo, self.aula))
        self.assertTrue(all(c.profesor is nuevo for c in clases))
        self.assertEqual(self.profesor.horarios_asignados, [])

    def test_cambio_de_docente_rechazado_restaura_todo(self):
        sistema, clases = self._materia_con_dos_clases()
        ocupado = Profesor(9, "0009", "Eva", "Ruiz")
        ocupado.agregar_disponibilidad("Lunes", "07:00", "12:00")   # no puede el martes
        self.assertFalse(sistema.editar_horario(clases[0], "Lunes", "08:00", "09:00", ocupado, self.aula))
        self.assertTrue(all(c.profesor is self.profesor for c in clases))
        self.assertIs(self.materia.profesor, self.profesor)
        self.assertEqual(len(self.aula.horarios_ocupados), 2)
        self.assertEqual(ocupado.horarios_asignados, [])

    def test_regenerar_no_vacia_el_horario_del_paralelo(self):
        sistema = SistemaAulora()
        carrera = Carrera(1, "TI", "Tecnologías", "Ciencias")
        self.materia.asignar_profesor(self.profesor)
        carrera.agregar_materia(self.materia)
        alumno = Estudiante(1, "001", "Luis", "Mora", 3)
        alumno.asignar_carrera(carrera)
        grupo = GrupoAcademico(carrera, 3, "A", [alumno], [self.materia])
        franjas = [Horario(i, d, "08:00", "10:00") for i, d in enumerate(("Lunes", "Martes", "Jueves"), 1)]
        sistema.generar_horario_grupo(grupo, franjas, [self.aula])
        antes = grupo.horarios
        sistema.generar_horario_grupo(grupo, franjas, [self.aula])
        self.assertTrue(antes)
        self.assertEqual(grupo.horarios, antes)


if __name__ == "__main__":
    unittest.main()

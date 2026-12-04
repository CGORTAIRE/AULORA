"""Genera horarios para un estudiante usando las reglas de AULORA."""


class ServicioGeneracionHorarios:
    """Busca automáticamente una franja y un aula para cada materia."""

    def __init__(self, sistema):
        self.__sistema = sistema

    def generar(self, estudiante, materias, horarios, aulas):
        asignados = []
        pendientes = []

        for materia in materias:
            if materia in estudiante.materias:
                pendientes.append((materia, "Ya está matriculado en la materia"))
                continue

            # Si la materia ya tiene clase programada, solo se matricula:
            # crear otra franja duplicaría las horas de los demás estudiantes.
            if materia.horarios:
                if estudiante.asignar_materia(materia):
                    existente = materia.horarios[0]
                    asignados.append((materia, existente, existente.aula))
                else:
                    pendientes.append((materia, estudiante.motivo_rechazo(materia)))
                continue

            motivo = estudiante.motivo_rechazo(materia)
            if motivo:
                pendientes.append((materia, motivo))
                continue

            profesor = materia.profesor
            if profesor is None:
                pendientes.append((materia, "No tiene profesor asignado"))
                continue

            encontrado = False
            for horario in horarios:
                if horario.estado != "Libre":
                    continue

                # Evita cruces con las materias que ya cursa el estudiante.
                horarios_del_estudiante = estudiante.consultar_horario()
                if any(
                    horario.se_solapa_con(actual)
                    for actual in horarios_del_estudiante
                ):
                    continue

                for aula in aulas:
                    # El aula debe estar libre y admitir al nuevo estudiante.
                    if not (aula.esta_disponible(horario)
                            and aula.tiene_capacidad_para(len(materia.estudiantes) + 1)):
                        continue

                    if self.__sistema.asignar_horario(
                        horario, materia, profesor, aula
                    ):
                        estudiante.asignar_materia(materia)
                        asignados.append((materia, horario, aula))
                        encontrado = True
                        break

                if encontrado:
                    break

            if not encontrado:
                pendientes.append((materia, "No hay horario o aula disponible"))

        return {"asignados": asignados, "pendientes": pendientes}

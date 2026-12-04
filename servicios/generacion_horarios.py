"""Genera horarios para un estudiante usando las reglas de AULORA."""
from modelos.horario import DIAS


class ServicioGeneracionHorarios:
    """Busca automáticamente una franja y un aula para cada materia."""

    def __init__(self, sistema):
        self.__sistema = sistema

    def generar(self, estudiante, materias, horarios, aulas):
        asignados = []
        pendientes = []

        for materia in materias:
            motivo = estudiante.motivo_rechazo(materia)
            if motivo is None:
                motivo = self.__completar_horas(estudiante, materia, horarios, aulas)
            if motivo:
                pendientes.append((materia, motivo))
                continue

            estudiante.asignar_materia(materia)
            asignados.extend(
                (materia, horario, horario.aula) for horario in materia.horarios
            )

        return {"asignados": asignados, "pendientes": pendientes}

    def __completar_horas(self, estudiante, materia, horarios, aulas):
        """Programa las horas semanales que faltan; devuelve el motivo si no puede.

        Si no se completan todas, deshace las franjas creadas en este intento.
        """
        nuevos = []
        while materia.horas_programadas < materia.horas_semanales:
            if materia.profesor is None:
                return "No tiene profesor asignado"
            horario = self.__asignar_una_franja(estudiante, materia, horarios, aulas)
            if horario is None:
                for creado in nuevos:
                    self.__sistema.liberar_horario(creado)
                return "No hay franjas o aulas suficientes para sus horas semanales"
            nuevos.append(horario)
        return None

    def __asignar_una_franja(self, estudiante, materia, horarios, aulas):
        """Prueba las franjas libres, primero las de los días menos cargados."""
        agenda = estudiante.consultar_horario()

        def prioridad(horario):
            dia = horario.dia_semana
            return (
                sum(h.dia_semana == dia for h in materia.horarios),  # otro día
                sum(h.dia_semana == dia for h in agenda),            # día libre
                horario.hora_inicio,
                DIAS.index(dia),
            )

        for horario in sorted(horarios, key=prioridad):
            if horario.estado != "Libre":
                continue
            # Evita cruces con las materias que ya cursa el estudiante.
            if any(horario.se_solapa_con(actual) for actual in agenda):
                continue
            for aula in aulas:
                # El aula debe estar libre y admitir al nuevo estudiante.
                if (aula.esta_disponible(horario)
                        and aula.tiene_capacidad_para(len(materia.estudiantes) + 1)
                        and self.__sistema.asignar_horario(
                            horario, materia, materia.profesor, aula)):
                    return horario
        return None

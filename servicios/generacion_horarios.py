"""Genera horarios para un estudiante usando las reglas de AULORA."""
from modelos.horario import DIAS


class ServicioGeneracionHorarios:
    """Busca automáticamente una franja y un aula para cada materia."""

    def __init__(self, sistema):
        self.__sistema = sistema

    def generar(self, estudiante, materias, horarios, aulas, capacidad_requerida=1):
        asignados = []
        pendientes = []

        for materia in materias:
            motivo = estudiante.motivo_rechazo(materia)
            if motivo is None:
                motivo = self.__completar_horas(
                    estudiante, materia, horarios, aulas, capacidad_requerida
                )
            if motivo:
                pendientes.append((materia, motivo))
                continue

            estudiante.asignar_materia(materia)
            asignados.extend(
                (materia, horario, horario.aula) for horario in materia.horarios
            )

        return {"asignados": asignados, "pendientes": pendientes}


    def generar_nivel(self, carrera, nivel, estudiantes, materias, horarios, aulas):
        """Genera una agenda común para todos los estudiantes de una carrera y nivel.

        Cada materia se programa una sola vez para el grupo completo. Si no existe
        una combinación válida, se informa como pendiente sin dejar franjas parciales.
        """
        grupo = [
            estudiante for estudiante in estudiantes
            if estudiante.nivel == nivel and estudiante.carrera is carrera
        ]
        materias_nivel = [
            materia for materia in materias
            if materia.nivel == nivel and materia in carrera.consultar_materias()
        ]
        if not grupo:
            return {"estudiantes": [], "asignados": [], "pendientes": [
                (None, "No hay estudiantes inscritos en esa carrera y nivel")
            ]}

        asignados, pendientes = [], []
        representante = grupo[0]
        for materia in materias_nivel:
            if all(materia in estudiante.materias for estudiante in grupo):
                continue
            if any(materia in estudiante.materias for estudiante in grupo):
                pendientes.append((materia, "La matrícula del grupo no está completa; revisa los registros"))
                continue
            motivo_previo = next(
                (estudiante.motivo_rechazo(materia) for estudiante in grupo
                 if estudiante.motivo_rechazo(materia)),
                None
            )
            if motivo_previo:
                pendientes.append((materia, motivo_previo))
                continue

            resultado = self.generar(
                representante, [materia], horarios, aulas,
                capacidad_requerida=len(grupo)
            )
            if resultado["pendientes"]:
                pendientes.extend(resultado["pendientes"])
                continue

            conflicto = next(
                (estudiante.motivo_rechazo(materia) for estudiante in grupo[1:]
                 if estudiante.motivo_rechazo(materia)),
                None
            )
            if conflicto:
                for franja in materia.horarios:
                    self.__sistema.liberar_horario(franja)
                representante.retirar_materia(materia)
                pendientes.append((materia, conflicto))
                continue

            matriculados = [representante]
            for estudiante in grupo[1:]:
                if estudiante.asignar_materia(materia):
                    matriculados.append(estudiante)
            if len(matriculados) != len(grupo):
                for estudiante in matriculados:
                    estudiante.retirar_materia(materia)
                for franja in materia.horarios:
                    self.__sistema.liberar_horario(franja)
                pendientes.append((materia, "No se pudo completar la matrícula de todo el grupo"))
                continue
            asignados.extend(
                (materia, franja, franja.aula) for franja in materia.horarios
            )

        return {"estudiantes": grupo, "asignados": asignados, "pendientes": pendientes}

    def __completar_horas(self, estudiante, materia, horarios, aulas, capacidad_requerida):
        """Programa las horas semanales que faltan; devuelve el motivo si no puede.

        Si no se completan todas, deshace las franjas creadas en este intento.
        """
        nuevos = []
        while materia.horas_programadas < materia.horas_semanales:
            if materia.profesor is None:
                return "No tiene profesor asignado"
            horario = self.__asignar_una_franja(
                estudiante, materia, horarios, aulas, capacidad_requerida
            )
            if horario is None:
                for creado in nuevos:
                    self.__sistema.liberar_horario(creado)
                return "No hay franjas o aulas suficientes para sus horas semanales"
            nuevos.append(horario)
        return None

    def __asignar_una_franja(self, estudiante, materia, horarios, aulas, capacidad_requerida):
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
                        and aula.tiene_capacidad_para(
                            max(len(materia.estudiantes) + 1, capacidad_requerida)
                        )
                        and self.__sistema.asignar_horario(
                            horario, materia, materia.profesor, aula)):
                    return horario
        return None

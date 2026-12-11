"""Genera horarios para un estudiante usando las reglas de AULORA."""
from modelos.horario import DIAS
from .reglas_jornada import franja_valida


class ServicioGeneracionHorarios:
    """Busca automáticamente una franja y un aula para cada materia."""

    def __init__(self, sistema):
        self.__sistema = sistema

    def generar(self, estudiante, materias, horarios, aulas, capacidad_requerida=1):
        asignados = []
        pendientes = []

        for materia in materias:
            motivo = estudiante.motivo_rechazo(materia)
            if motivo is None and (materia.nivel != estudiante.nivel or any(
                    not franja_valida(h, estudiante.jornada) for h in materia.horarios)):
                motivo = "La materia o sus clases no corresponden al semestre y jornada del estudiante"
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


    def generar_nivel(self, carrera, nivel, estudiantes, materias, horarios, aulas, materias_grupo=None):
        """Genera las clases comunes del paralelo y matricula individualmente a quienes no tienen cruces."""
        grupo = [
            estudiante for estudiante in estudiantes
            if estudiante.nivel == nivel and estudiante.carrera is carrera
        ]
        materias_validas = (
            materias_grupo if materias_grupo is not None
            else carrera.consultar_materias()
        )
        materias_nivel = [
            materia for materia in materias
            if materia.nivel == nivel and materia in materias_validas
        ]
        if not grupo:
            return {
                "estudiantes": [], "asignados": [],
                "pendientes": [(None, "No hay estudiantes inscritos en esa carrera y nivel")]
            }

        asignados, pendientes = [], []
        for materia in materias_nivel:
            faltantes = [e for e in grupo if materia not in e.materias]
            if not faltantes:
                continue
            if materia.horas_semanales is None:
                pendientes.append((materia, "No se han configurado las horas semanales de esta materia"))
                continue

            if materia.horas_semanales % 2 or materia.horas_programadas > materia.horas_semanales:
                pendientes.append((materia, "Revisa las horas semanales de la materia"))
                continue

            # El aula debe admitir el paralelo completo, no solo al primer alumno.
            cantidad_grupo = len(materia.estudiantes) + len(faltantes)
            if materia.horarios and any(
                franja.aula is None
                or not franja.aula.tiene_capacidad_para(cantidad_grupo)
                for franja in materia.horarios
            ):
                pendientes.append((materia, "El aula no tiene capacidad para todo el paralelo"))
                continue

            compatibles = []
            for estudiante in faltantes:
                motivo = estudiante.motivo_rechazo(materia, validar_cupo=False)
                if motivo is None and any(not franja_valida(h, estudiante.jornada) for h in materia.horarios):
                    motivo = "Las clases existentes no corresponden a su jornada"
                if motivo:
                    pendientes.append((
                        materia,
                        f"{estudiante.nombre} {estudiante.apellido}: {motivo}"
                    ))
                else:
                    compatibles.append(estudiante)

            if not compatibles:
                continue

            # Se programa una sola agenda común para el paralelo, usando
            # un estudiante compatible como referencia para evitar cruces.
            nuevos = []
            primer_matriculado = None
            if materia.horas_programadas < materia.horas_semanales:
                ultimo_motivo = "No se encontró una franja compatible"
                for candidato in compatibles:
                    resultado = self.generar(
                        candidato, [materia], horarios, aulas,
                        capacidad_requerida=len(grupo)
                    )
                    if not resultado["pendientes"]:
                        nuevos = resultado["asignados"]
                        primer_matriculado = candidato
                        break
                    ultimo_motivo = resultado["pendientes"][0][1]
                if primer_matriculado is None:
                    pendientes.append((materia, ultimo_motivo))
                    continue

            # El alumno usado como referencia ya quedó matriculado al generar.
            por_matricular = [
                estudiante for estudiante in compatibles
                if estudiante is not primer_matriculado
            ]
            for estudiante in por_matricular:
                if any(not franja_valida(h, estudiante.jornada) for h in materia.horarios) or not estudiante.asignar_materia(materia, validar_cupo=False):
                    pendientes.append((
                        materia,
                        f"{estudiante.nombre} {estudiante.apellido}: no se pudo completar la matrícula"
                    ))

            asignados.extend(
                (materia, franja, franja.aula)
                for franja in materia.horarios
            )

        return {
            "estudiantes": grupo,
            "asignados": asignados,
            "pendientes": pendientes
        }


    def generar_grupo(self, grupo, horarios, aulas):
        """Genera el horario común y sincroniza la matrícula individual compatible.

        Una clase puede existir en el horario del paralelo sin que todos sus
        integrantes puedan cursarla: prerrequisitos y arrastres se validan por
        estudiante, nunca eliminando la clase común que necesitan los demás.
        """
        resultado = self.generar_nivel(
            grupo.carrera, grupo.nivel, grupo.estudiantes,
            grupo.materias, horarios, aulas,
            materias_grupo=grupo.materias
        )

        # Segunda pasada: una vez que TODAS las franjas comunes están definidas,
        # matricula cada materia ya programada a cada estudiante compatible.
        # Esto evita que el orden de generación deje alumnos sin su carga regular.
        pendientes_vistos = {
            (getattr(materia, "codigo", None), motivo)
            for materia, motivo in resultado["pendientes"]
        }
        for materia in grupo.materias:
            if not materia.horarios:
                continue
            for estudiante in grupo.estudiantes:
                if materia in estudiante.materias:
                    continue
                motivo = estudiante.motivo_rechazo(materia, validar_cupo=False)
                if motivo is None and any(
                    not franja_valida(h, estudiante.jornada)
                    for h in materia.horarios
                ):
                    motivo = (
                        f"Las clases de {materia.nombre} no corresponden "
                        f"a la jornada {estudiante.jornada}"
                    )
                if motivo is None and not estudiante.asignar_materia(materia, validar_cupo=False):
                    motivo = estudiante.motivo_rechazo(materia) or (
                        "No se pudo completar la matrícula individual"
                    )
                if motivo:
                    clave = (materia.codigo, f"{estudiante.nombre} {estudiante.apellido}: {motivo}")
                    if clave not in pendientes_vistos:
                        resultado["pendientes"].append((materia, clave[1]))
                        pendientes_vistos.add(clave)

        return resultado

    def __completar_horas(self, estudiante, materia, horarios, aulas, capacidad_requerida):
        """Programa las horas semanales configuradas y revierte intentos incompletos."""
        if materia.horas_semanales is None:
            return "No se han configurado las horas semanales de esta materia"
        if materia.horas_semanales % 2 or materia.horas_programadas > materia.horas_semanales:
            return "Las horas regulares deben ser pares y no superar las horas semanales"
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
        def prioridad(horario):
            agenda_actual = estudiante.consultar_horario() + list(materia.horarios)
            dia = horario.dia_semana
            return (
                sum(h.dia_semana == dia for h in materia.horarios),  # otro día
                sum(h.dia_semana == dia for h in agenda_actual),     # día menos cargado
                horario.hora_inicio,
                DIAS.index(dia),
            )

        for horario in sorted(horarios, key=prioridad):
            if horario.estado != "Libre" or not franja_valida(horario, estudiante.jornada):
                continue
            # Evita cruces con las materias que ya cursa el estudiante.
            agenda_actual = estudiante.consultar_horario() + list(materia.horarios)
            if any(horario.se_solapa_con(actual) for actual in agenda_actual):
                continue
            # Selecciona automáticamente el aula más pequeña que cumpla
            # capacidad y tipo; así reserva las aulas grandes para grupos mayores.
            cantidad = max(len(materia.estudiantes) + 1, capacidad_requerida)
            aulas_compatibles = sorted(
                (
                    aula for aula in aulas
                    if aula.tipo != "Tutoría" and aula.tiene_capacidad_para(cantidad)
                    and (not materia.tipo_aula or
                         materia.tipo_aula.lower() == aula.tipo.lower())
                    and aula.esta_disponible(horario)
                ),
                key=lambda aula: (aula.capacidad, aula.codigo)
            )
            for aula in aulas_compatibles:
                if self.__sistema.asignar_horario(
                    horario, materia, materia.profesor, aula
                ):
                    return horario
        return None

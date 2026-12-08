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


    def generar_nivel(self, carrera, nivel, estudiantes, materias, horarios, aulas, materias_grupo=None):
        """Genera un horario común y completa matrículas parciales del grupo."""
        grupo = [
            estudiante for estudiante in estudiantes
            if estudiante.nivel == nivel and estudiante.carrera is carrera
        ]
        materias_validas = materias_grupo if materias_grupo is not None else carrera.consultar_materias()
        materias_nivel = [
            materia for materia in materias
            if materia.nivel == nivel and materia in materias_validas
        ]
        if not grupo:
            return {"estudiantes": [], "asignados": [], "pendientes": [
                (None, "No hay estudiantes inscritos en esa carrera y nivel")
            ]}

        asignados, pendientes = [], []
        for materia in materias_nivel:
            faltantes = [e for e in grupo if materia not in e.materias]
            if faltantes and materia.horas_semanales is None:
                pendientes.append((materia, "No se han configurado las horas semanales de esta materia"))
                continue
            if not faltantes:
                continue

            # La capacidad debe alcanzar para el grupo completo, incluso
            # cuando las franjas de esa materia ya estaban creadas.
            if materia.horarios and any(
                franja.aula is None
                or not franja.aula.tiene_capacidad_para(len(materia.estudiantes) + len(faltantes))
                for franja in materia.horarios
            ):
                pendientes.append((materia, "El aula no tiene capacidad para todo el grupo"))
                continue

            # Primero valida a todos los estudiantes que todavía no están inscritos.
            conflicto = next(
                (motivo for estudiante in faltantes
                 if (motivo := estudiante.motivo_rechazo(materia)) is not None),
                None
            )
            if conflicto:
                pendientes.append((materia, conflicto))
                continue

            # Si la materia aún no tiene todas sus horas, programa usando
            # un estudiante que todavía no esté matriculado.
            if materia.horas_programadas < materia.horas_semanales:
                resultado = self.generar(
                    faltantes[0], [materia], horarios, aulas,
                    capacidad_requerida=len(grupo)
                )
                if resultado["pendientes"]:
                    pendientes.extend(resultado["pendientes"])
                    continue
                nuevos = resultado["asignados"]
            else:
                nuevos = []

            # Completa las matrículas que faltan en las franjas ya creadas.
            matriculados = []
            for estudiante in faltantes[1:] if nuevos else faltantes:
                if estudiante.asignar_materia(materia):
                    matriculados.append(estudiante)

            if nuevos:
                # El primer faltante ya fue matriculado por generar().
                matriculados.insert(0, faltantes[0])

            if len(matriculados) != len(faltantes):
                for estudiante in matriculados:
                    estudiante.retirar_materia(materia)
                for _, franja, _ in nuevos:
                    self.__sistema.liberar_horario(franja)
                pendientes.append((materia, "No se pudo completar la matrícula de todo el grupo"))
                continue

            asignados.extend(
                (materia, franja, franja.aula)
                for franja in materia.horarios
            )

        return {"estudiantes": grupo, "asignados": asignados, "pendientes": pendientes}


    def generar_grupo(self, grupo, horarios, aulas):
        """Genera un horario para un paralelo con materias independientes."""
        return self.generar_nivel(
            grupo.carrera, grupo.nivel, grupo.estudiantes,
            grupo.materias, horarios, aulas,
            materias_grupo=grupo.materias
        )

    def __completar_horas(self, estudiante, materia, horarios, aulas, capacidad_requerida):
        """Programa las horas semanales configuradas y revierte intentos incompletos."""
        if materia.horas_semanales is None:
            return "No se han configurado las horas semanales de esta materia"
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
            if horario.estado != "Libre":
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
                    if aula.tiene_capacidad_para(cantidad)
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

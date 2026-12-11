"""Confirmación del contexto académico; no gestiona notas ni calificaciones."""
from modelos import GrupoAcademico, Materia


class ServicioInscripcionAcademica:
    @staticmethod
    def grupo_estudiante(estudiante, grupos):
        if estudiante is None:
            return None
        coincidencias = [g for g in grupos if estudiante in g.estudiantes]
        if len(coincidencias) != 1:
            return None
        g = coincidencias[0]
        return g if (g.carrera is estudiante.carrera and g.nivel == estudiante.nivel
                     and g.paralelo == estudiante.paralelo) else None

    def confirmar(self, estudiante, carrera, nivel, paralelo, grupos, reservas, *, diferir_matricula=False):
        if estudiante is None or carrera is None or paralelo not in GrupoAcademico.JORNADAS:
            raise ValueError('Selecciona estudiante, carrera, semestre y paralelo.')
        bases = [m for m in carrera.consultar_materias() if m.nivel == nivel]
        if not bases:
            raise ValueError('No hay materias vinculadas a ese semestre.')
        anteriores = [g for g in grupos if estudiante in g.estudiantes]
        candidatos = [g for g in grupos if g.carrera is carrera and g.nivel == nivel and g.paralelo == paralelo]
        if len(candidatos) > 1:
            raise ValueError('Hay paralelos duplicados. Revisa los registros.')
        destino = candidatos[0] if candidatos else None
        if destino is not None and anteriores == [destino] and self.grupo_estudiante(estudiante, grupos) is destino:
            return destino
        if estudiante.materias or estudiante.tutorias:
            raise ValueError('Retira primero las matrículas y tutorías activas antes de cambiar de semestre o paralelo.')
        if destino is None:
            siguiente = max((m.id_materia for g in grupos for m in g.materias), default=1000)
            copias = []
            for base in bases:
                siguiente += 1
                copia = Materia(siguiente, base.codigo, base.nombre, base.creditos, nivel,
                                base.tipo_aula, base.horas_semanales)
                if base.profesor is not None:
                    copia.asignar_profesor(base.profesor)
                copias.append(copia)
            destino = GrupoAcademico(carrera, nivel, paralelo, materias=copias)
        # Validar cupo y cruces antes de modificar la pertenencia.
        clases = destino.horarios
        if any(not h.aula.tiene_capacidad_para(len(destino.estudiantes) + 1) for h in clases):
            raise ValueError('El paralelo no tiene cupo en las aulas asignadas.')
        if any(a.se_solapa_con(b) for i, a in enumerate(clases) for b in clases[i+1:]):
            raise ValueError('El paralelo tiene clases superpuestas.')
        for g in anteriores:
            g.retirar_estudiante(estudiante)
        estudiante.asignar_carrera(carrera)
        estudiante.nivel = nivel
        estudiante.paralelo = paralelo
        destino.agregar_estudiante(estudiante)
        # El flujo tradicional conserva su comportamiento. La interfaz puede
        # diferir la matrícula regular cuando primero debe registrar arrastres.
        if not diferir_matricula:
            for materia in destino.materias:
                if materia.horarios and not estudiante.asignar_materia(materia):
                    destino.retirar_estudiante(estudiante)
                    raise ValueError(
                        f"No se pudo matricular {materia.nombre}: existe un cruce "
                        "o no cumple sus prerrequisitos."
                    )
        if destino not in grupos:
            grupos.append(destino)
        return destino

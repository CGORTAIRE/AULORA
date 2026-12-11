"""Caso de uso para asignar clases sin acoplar reglas a la presentación."""
from typing import Optional
from modelos.tutoria import HorarioTutoria

from .reglas_jornada import franja_valida
from .politicas import PoliticaAsignacion, PoliticaSinConflictos
from .puertos import (
    AulaDisponible,
    HorarioAsignable,
    MateriaProgramable,
    ProfesorDisponible,
)


class ServicioAsignacionHorarios:
    """Coordina asignaciones y delega las reglas a una estrategia."""

    def __init__(self, politica: Optional[PoliticaAsignacion] = None):
        self.__politica = politica if politica is not None else PoliticaSinConflictos()

    def asignar(
        self,
        horario: HorarioAsignable,
        materia: MateriaProgramable,
        profesor: ProfesorDisponible,
        aula: AulaDisponible,
    ) -> bool:
        if horario.estado == "Asignado":
            return False

        es_tutoria = isinstance(horario, HorarioTutoria)
        jornada = horario.estudiante.jornada if es_tutoria else None
        if es_tutoria and jornada is None:
            return False
        if not franja_valida(horario, jornada, tutoria=es_tutoria):
            return False
        if (materia.horas_semanales is None
                or materia.horas_programadas + horario.duracion_horas > materia.horas_semanales
                or (not es_tutoria and materia.horas_semanales % 2)):
            return False
        if not es_tutoria and any(
                estudiante.nivel == materia.nivel and estudiante.jornada is not None
                and not franja_valida(horario, estudiante.jornada)
                for estudiante in materia.estudiantes):
            return False
        if any(horario.se_solapa_con(h) for h in materia.horarios):
            return False
        if es_tutoria and any(horario.se_solapa_con(h) for h in horario.estudiante.consultar_horario()):
            return False
        # La clase solo puede dictarla el docente responsable de la materia.
        if materia.profesor is not None and materia.profesor is not profesor:
            return False

        # Las aulas de tutoría no se utilizan para clases ordinarias.
        if (aula.tipo == "Tutoría") != isinstance(horario, HorarioTutoria):
            return False

        # Restricciones de la materia: tipo de aula y capacidad.
        if materia.tipo_aula and materia.tipo_aula.lower() != aula.tipo.lower():
            return False
        if not aula.tiene_capacidad_para(max(1, len(materia.estudiantes))):
            return False

        # La nueva franja no puede cruzarse con la agenda de los matriculados.
        if any(horario.se_solapa_con(otro)
               for estudiante in materia.estudiantes
               for otro in estudiante.consultar_horario()):
            return False

        if (not profesor.consultar_disponibilidad(horario)
                or not aula.esta_disponible(horario)
                or not self.__politica.es_valida(horario, profesor, aula)):
            return False

        # La primera asignación fija al docente responsable de la materia.
        # Así se impide que otras franjas de la misma materia queden con
        # docentes distintos cuando la materia aún no tenía responsable.
        if materia.profesor is None:
            materia.asignar_profesor(profesor)

        self.__registrar(horario, materia, profesor, aula)
        return True

    def editar(self, horario, dia_semana, hora_inicio, hora_fin, profesor, aula) -> bool:
        """Edita una clase; si falla una regla, restaura todo como estaba.

        Una materia tiene un solo docente responsable, por eso un cambio de
        docente se aplica a todas las clases semanales de esa materia.
        """
        if horario.estado != "Asignado" or isinstance(horario, HorarioTutoria):
            return False
        materia = horario.materia
        profesor_anterior = materia.profesor
        franja_anterior = (horario.dia_semana, horario.hora_inicio, horario.hora_fin)
        # Con el mismo docente solo se toca la clase elegida.
        afectadas = materia.horarios if profesor is not profesor_anterior else [horario]
        originales = [(h, h.profesor, h.aula) for h in afectadas]

        # 1. Se liberan las clases para volver a validarlas desde cero.
        for clase, _, _ in originales:
            self.liberar(clase)

        # 2. Se aplica el cambio y se valida cada clase con las mismas reglas.
        try:
            horario.actualizar(dia_semana, hora_inicio, hora_fin)
            materia.asignar_profesor(profesor)
            if all(
                self.asignar(clase, materia, profesor,
                             aula if clase is horario else aula_original)
                for clase, _, aula_original in originales
            ):
                return True
        except ValueError:
            pass

        # 3. Algo falló: se deshace y se recupera el estado original.
        for clase, _, _ in originales:
            self.liberar(clase)
        horario.actualizar(*franja_anterior)
        materia.asignar_profesor(profesor_anterior)
        for clase, docente, aula_original in originales:
            self.__registrar(clase, materia, docente, aula_original)
        return False

    @staticmethod
    def __registrar(horario, materia, profesor, aula):
        """Vincula la clase con la materia, el docente y el aula."""
        horario.asignar(materia, profesor, aula)
        profesor.agregar_horario(horario)
        aula.ocupar(horario)
        materia.agregar_horario(horario)

    def liberar(self, horario: HorarioAsignable) -> bool:
        """Deshace una asignación en la franja, el docente, el aula y la materia."""
        if horario.estado != "Asignado":
            return False
        horario.profesor.quitar_horario(horario)
        horario.aula.liberar(horario)
        horario.materia.quitar_horario(horario)
        horario.liberar()
        return True

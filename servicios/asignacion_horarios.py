"""Caso de uso para asignar clases sin acoplar reglas a la presentación."""
from typing import Optional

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

        # La clase solo puede dictarla el docente responsable de la materia.
        if materia.profesor is not None and materia.profesor is not profesor:
            return False

        # Restricciones de la materia: tipo de aula y capacidad.
        if materia.tipo_aula and materia.tipo_aula.lower() != aula.tipo.lower():
            return False
        if not aula.tiene_capacidad_para(len(materia.estudiantes)):
            return False

        # La nueva franja no puede cruzarse con la agenda de los matriculados.
        if any(horario.se_solapa_con(otro)
               for estudiante in materia.estudiantes
               for otro in estudiante.consultar_horario()):
            return False

        if not self.__politica.es_valida(horario, profesor, aula):
            return False

        horario.asignar(materia, profesor, aula)
        profesor.agregar_horario(horario)
        aula.ocupar(horario)
        materia.agregar_horario(horario)
        return True

    def liberar(self, horario: HorarioAsignable) -> bool:
        """Deshace una asignación en la franja, el docente, el aula y la materia."""
        if horario.estado != "Asignado":
            return False
        horario.profesor.quitar_horario(horario)
        horario.aula.liberar(horario)
        horario.materia.quitar_horario(horario)
        horario.liberar()
        return True

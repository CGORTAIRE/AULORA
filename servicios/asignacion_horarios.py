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

        if not self.__politica.es_valida(horario, profesor, aula):
            return False

        horario.asignar(materia, profesor, aula)
        profesor.agregar_horario(horario)
        aula.ocupar(horario)
        materia.agregar_horario(horario)
        return True

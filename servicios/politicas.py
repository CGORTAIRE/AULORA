"""Estrategias intercambiables para validar una asignación."""
from abc import ABC, abstractmethod


class PoliticaAsignacion(ABC):
    """Interfaz abstracta del patrón Strategy."""

    @abstractmethod
    def es_valida(self, horario, profesor, aula) -> bool:
        raise NotImplementedError


class PoliticaSinConflictos(PoliticaAsignacion):
    """Acepta la asignación solo si docente y aula están disponibles."""

    def es_valida(self, horario, profesor, aula) -> bool:
        return (
            profesor.consultar_disponibilidad(horario)
            and aula.esta_disponible(horario)
        )

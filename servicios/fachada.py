"""Fachada que ofrece una entrada sencilla a los casos de uso."""
from typing import Optional

from .asignacion_horarios import ServicioAsignacionHorarios
from .politicas import PoliticaAsignacion


class SistemaAulora:
    """Patrón estructural Facade: simplifica el uso del subsistema."""

    def __init__(self, politica: Optional[PoliticaAsignacion] = None):
        self.__asignador = ServicioAsignacionHorarios(politica)

    def asignar_horario(self, horario, materia, profesor, aula) -> bool:
        return self.__asignador.asignar(horario, materia, profesor, aula)

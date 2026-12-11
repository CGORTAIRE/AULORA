"""Asociación individual de tutoría con una asignación de horario."""
from .horario import Horario


class HorarioTutoria(Horario):
    """Una tutoría comparte el contrato de Horario, pero solo tiene un alumno."""
    def __init__(self, id_horario, dia, inicio, fin, estudiante):
        super().__init__(id_horario, dia, inicio, fin)
        self.__estudiante = estudiante

    @property
    def estudiante(self):
        return self.__estudiante

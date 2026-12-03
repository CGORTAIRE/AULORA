"""Contratos que necesita el servicio de asignación (DIP)."""
from typing import Protocol


class HorarioAsignable(Protocol):
    estado: str
    def asignar(self, materia, profesor, aula) -> None: ...


class ProfesorDisponible(Protocol):
    def consultar_disponibilidad(self, horario) -> bool: ...
    def agregar_horario(self, horario) -> None: ...


class AulaDisponible(Protocol):
    def esta_disponible(self, horario) -> bool: ...
    def ocupar(self, horario) -> None: ...


class MateriaProgramable(Protocol):
    def agregar_horario(self, horario) -> None: ...

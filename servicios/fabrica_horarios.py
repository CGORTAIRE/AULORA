"""Fábrica para crear objetos Horario de forma uniforme."""
from modelos import Horario


class FabricaHorarios:
    """Patrón creacional Factory: centraliza la construcción de horarios."""

    def crear(self, id_horario, dia, inicio, fin, estado="Libre"):
        return Horario(id_horario, dia, inicio, fin, estado)

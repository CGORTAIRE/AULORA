"""Caso de uso para asignar clases sin acoplar reglas a la presentación."""
from .puertos import (
    AulaDisponible,
    HorarioAsignable,
    MateriaProgramable,
    ProfesorDisponible,
)


class ServicioAsignacionHorarios:
    """Coordina la validación y asignación de un horario (SRP y DIP)."""

    def asignar(
        self,
        horario: HorarioAsignable,
        materia: MateriaProgramable,
        profesor: ProfesorDisponible,
        aula: AulaDisponible,
    ) -> bool:
        if horario.estado == "Asignado":
            return False

        if not profesor.consultar_disponibilidad(horario):
            return False
        if not aula.esta_disponible(horario):
            return False

        horario.asignar(materia, profesor, aula)
        profesor.agregar_horario(horario)
        aula.ocupar(horario)
        materia.agregar_horario(horario)
        return True

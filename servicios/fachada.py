"""Fachada que ofrece una entrada sencilla a los casos de uso."""
from typing import Optional

from .asignacion_horarios import ServicioAsignacionHorarios
from .generacion_horarios import ServicioGeneracionHorarios
from .politicas import PoliticaAsignacion


class SistemaAulora:
    """Patrón estructural Facade: simplifica el uso del subsistema."""

    def __init__(self, politica: Optional[PoliticaAsignacion] = None):
        self.__asignador = ServicioAsignacionHorarios(politica)
        self.__generador = ServicioGeneracionHorarios(self)

    def asignar_horario(self, horario, materia, profesor, aula) -> bool:
        return self.__asignador.asignar(horario, materia, profesor, aula)

    def editar_horario(self, horario, dia_semana, hora_inicio, hora_fin, profesor, aula) -> bool:
        """Edita una asignación a través del servicio de dominio."""
        return self.__asignador.editar(
            horario, dia_semana, hora_inicio, hora_fin, profesor, aula
        )

    def liberar_horario(self, horario) -> bool:
        return self.__asignador.liberar(horario)

    def matricular(self, estudiante, materia, horarios, aulas):
        """Matricula y, si la materia no tiene clase, le asigna una automáticamente."""
        return self.generar_horario_estudiante(estudiante, [materia], horarios, aulas)

    def generar_horario_estudiante(self, estudiante, materias, horarios, aulas):
        """Delega la generación automática al servicio especializado."""
        return self.__generador.generar(estudiante, materias, horarios, aulas)

    def generar_horario_nivel(self, carrera, nivel, estudiantes, materias, horarios, aulas):
        """Genera un horario compartido para todos los estudiantes del nivel."""
        return self.__generador.generar_nivel(
            carrera, nivel, estudiantes, materias, horarios, aulas
        )

    def generar_horario_grupo(self, grupo, horarios, aulas):
        """Facade para generar el horario de un paralelo completo."""
        return self.__generador.generar_grupo(grupo, horarios, aulas)

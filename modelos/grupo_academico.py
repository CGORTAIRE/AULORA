"""Grupo académico de una carrera, semestre, paralelo y jornada."""


class GrupoAcademico:
    """Representa un paralelo y mantiene sus materias y horarios independientes."""

    JORNADAS = {"A": "Matutina", "B": "Vespertina", "C": "Nocturna"}

    def __init__(self, carrera, nivel, paralelo, estudiantes=None, materias=None):
        if paralelo not in self.JORNADAS:
            raise ValueError("El paralelo debe ser A, B o C")
        self.__carrera = carrera
        self.__nivel = nivel
        self.__paralelo = paralelo
        self.__jornada = self.JORNADAS[paralelo]
        self.__estudiantes = list(estudiantes or [])
        self.__materias = list(materias or [])

    @property
    def carrera(self):
        return self.__carrera

    @property
    def nivel(self):
        return self.__nivel

    @property
    def paralelo(self):
        return self.__paralelo

    @property
    def jornada(self):
        return self.__jornada

    @property
    def estudiantes(self):
        return list(self.__estudiantes)

    @property
    def materias(self):
        return list(self.__materias)

    @property
    def horarios(self):
        """Clases vigentes del paralelo, tomadas de sus materias."""
        return [horario for materia in self.__materias for horario in materia.horarios]

    @property
    def nombre(self):
        return f"{self.carrera.nombre} · {self.nivel}° {self.paralelo} · {self.jornada}"

    def agregar_estudiante(self, estudiante):
        if estudiante.nivel != self.nivel:
            raise ValueError("El estudiante no pertenece a este semestre")
        if estudiante.carrera is not self.carrera:
            raise ValueError("El estudiante no pertenece a esta carrera")
        if estudiante not in self.__estudiantes:
            self.__estudiantes.append(estudiante)
        estudiante.paralelo = self.paralelo
        estudiante.jornada = self.jornada

    def agregar_materia(self, materia):
        if materia.nivel != self.nivel:
            raise ValueError("La materia no pertenece a este semestre")
        if materia not in self.__materias:
            self.__materias.append(materia)

    def __str__(self):
        return self.nombre

"""Grupo académico de una carrera, semestre, paralelo y jornada."""


class GrupoAcademico:
    """Representa un paralelo y mantiene sus materias y horarios independientes."""

    JORNADAS = {"A": "Matutina", "B": "Vespertina", "C": "Nocturna"}

    def __init__(self, carrera, nivel, paralelo, estudiantes=None, materias=None):
        if carrera is None or not hasattr(carrera, "consultar_materias"):
            raise ValueError("El grupo debe estar asociado a una carrera válida")
        if not isinstance(nivel, int) or isinstance(nivel, bool) or nivel < 1:
            raise ValueError("El semestre debe ser un entero mayor que cero")
        if paralelo not in self.JORNADAS:
            raise ValueError("El paralelo debe ser A, B o C")

        self.__carrera = carrera
        self.__nivel = nivel
        self.__paralelo = paralelo
        self.__jornada = self.JORNADAS[paralelo]
        self.__estudiantes = []
        self.__materias = []

        for materia in materias or []:
            self.agregar_materia(materia)
        for estudiante in estudiantes or []:
            self.agregar_estudiante(estudiante)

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
        if estudiante.paralelo not in (self.paralelo, "A") and estudiante not in self.__estudiantes:
            raise ValueError("El estudiante ya pertenece a otro paralelo")
        if estudiante not in self.__estudiantes:
            self.__estudiantes.append(estudiante)
        estudiante.paralelo = self.paralelo
        estudiante.jornada = self.jornada

    def retirar_estudiante(self, estudiante):
        if estudiante in self.__estudiantes:
            self.__estudiantes.remove(estudiante)

    def agregar_materia(self, materia):
        if materia.nivel != self.nivel:
            raise ValueError("La materia no pertenece a este semestre")
        codigos_carrera = {m.codigo for m in self.carrera.consultar_materias()}
        if materia.codigo not in codigos_carrera:
            raise ValueError("La materia no pertenece a la malla de esta carrera")
        if any(m.codigo == materia.codigo for m in self.__materias):
            raise ValueError("La materia ya está registrada en este paralelo")
        self.__materias.append(materia)

    def quitar_materia(self, materia):
        """Retira una copia del paralelo solo cuando no tiene asignaciones."""
        if materia.horarios or materia.estudiantes:
            raise ValueError("La materia del paralelo está en uso.")
        if materia in self.__materias:
            self.__materias.remove(materia)

    def __str__(self):
        return self.nombre

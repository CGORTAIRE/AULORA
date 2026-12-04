from .persona import Persona


class Estudiante(Persona):
    """Estudiante que cursa materias y consulta su horario."""

    def __init__(self, id_estudiante, cedula, nombre, apellido, nivel):
        super().__init__(id_estudiante, cedula, nombre, apellido)
        self.__nivel = nivel
        self.__materias = []

    @property
    def id_estudiante(self):
        return self.identificador

    @property
    def nivel(self):
        return self.__nivel

    @nivel.setter
    def nivel(self, valor):
        if valor <= 0:
            raise ValueError("El nivel debe ser mayor que 0")
        self.__nivel = valor

    @property
    def materias(self):
        return list(self.__materias)

    def registrar(self):
        """Implementación concreta del método abstracto Persona.registrar."""
        print(f"Estudiante registrado: {self.nombre} {self.apellido}")

    def actualizar(self, nombre=None, apellido=None, nivel=None):
        # Parámetros opcionales: forma de sobre carga admitida por Python.
        if nombre is not None:
            self.nombre = nombre
        if apellido is not None:
            self.apellido = apellido
        if nivel is not None:
            self.nivel = nivel

    def asignar_materia(self, materia):
        """Matricula al estudiante si no repite materia ni tiene cruces."""
        if materia in self.__materias:
            return False
        for h_nuevo in materia.horarios:
            for otra in self.__materias:
                for h_otro in otra.horarios:
                    if h_nuevo.se_solapa_con(h_otro):
                        return False
        self.__materias.append(materia)
        return True

    def consultar_horario(self):
        """Devuelve una copia de los horarios de sus materias."""
        horarios = []
        for materia in self.__materias:
            horarios.extend(materia.horarios)
        return horarios

    def __str__(self):
        return f"Estudiante({self.nombre} {self.apellido}, nivel {self.nivel})"

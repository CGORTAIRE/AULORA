from .persona import Persona


class Profesor(Persona):
    """Docente encargado de impartir las materias."""

    def __init__(self, id_profesor, cedula, nombre, apellido):
        super().__init__(id_profesor, cedula, nombre, apellido)
        self.__horarios_asignados = []

    @property
    def id_profesor(self):
        return self.identificador

    @property
    def horarios_asignados(self):
        return list(self.__horarios_asignados)

    def registrar(self):
        """Implementación concreta del método abstracto Persona.registrar."""
        print(f"Profesor registrado: {self.nombre} {self.apellido}")

    def actualizar(self, nombre=None, apellido=None):
        # Parámetros opcionales para actualizar uno o ambos datos.
        if nombre is not None:
            self.nombre = nombre
        if apellido is not None:
            self.apellido = apellido

    def consultar_disponibilidad(self, horario):
        """Comprueba que no exista otro horario que se solape."""
        return all(
            asignado is horario or not asignado.se_solapa_con(horario)
            for asignado in self.__horarios_asignados
        )

    def agregar_horario(self, horario):
        if horario not in self.__horarios_asignados:
            self.__horarios_asignados.append(horario)

    def quitar_horario(self, horario):
        """Libera una franja del docente."""
        if horario in self.__horarios_asignados:
            self.__horarios_asignados.remove(horario)

    def __str__(self):
        return f"Profesor({self.nombre} {self.apellido})"

from .persona import Persona
from .horario import DIAS, FORMATO_HORA


class Profesor(Persona):
    """Docente encargado de impartir las materias."""

    def __init__(self, id_profesor, cedula, nombre, apellido, especialidad='General'):
        super().__init__(id_profesor, cedula, nombre, apellido)
        self.__especialidad = especialidad
        self.__horarios_asignados = []
        self.__disponibilidad = []   # (día, hora_inicio, hora_fin)

    @property
    def id_profesor(self):
        return self.identificador

    @property
    def especialidad(self):
        # Compatibilidad con profesores guardados en archivos pickle antiguos.
        return getattr(self, "_Profesor__especialidad", "General")

    @especialidad.setter
    def especialidad(self, valor):
        if not valor:
            raise ValueError("La especialidad no puede estar vacía")
        self.__especialidad = valor

    @property
    def horarios_asignados(self):
        return list(self.__horarios_asignados)

    @property
    def disponibilidad(self):
        return list(self.__disponibilidad)

    def agregar_disponibilidad(self, dia, inicio, fin):
        """Declara una franja válida en la que el docente puede dictar clases."""
        if dia not in DIAS:
            raise ValueError("Día no válido. Use: " + ", ".join(DIAS))
        if not (
            isinstance(inicio, str) and isinstance(fin, str)
            and FORMATO_HORA.fullmatch(inicio)
            and FORMATO_HORA.fullmatch(fin)
        ):
            raise ValueError("Las horas deben tener formato HH:MM.")
        if inicio >= fin:
            raise ValueError("La hora de inicio debe ser menor que la hora de fin")

        if (dia, inicio, fin) in self.__disponibilidad:
            return
        for dia_existente, inicio_existente, fin_existente in self.__disponibilidad:
            if dia_existente == dia and inicio < fin_existente and inicio_existente < fin:
                raise ValueError("La franja se cruza con otra disponibilidad registrada.")
        self.__disponibilidad.append((dia, inicio, fin))

    def habilitar_bloque(self, dia, inicio, fin):
        """Declara disponibilidad elegida y une intervalos contiguos o solapados."""
        from .horario import Horario
        Horario(0, dia, inicio, fin)
        otras = [(d, i, f) for d, i, f in self.__disponibilidad if d != dia]
        intervalos = sorted([(i, f) for d, i, f in self.__disponibilidad if d == dia] + [(inicio, fin)])
        unidos = []
        for i, f in intervalos:
            if unidos and i <= unidos[-1][1]:
                unidos[-1][1] = max(f, unidos[-1][1])
            else:
                unidos.append([i, f])
        self.__disponibilidad = otras + [(dia, i, f) for i, f in unidos]

    def registrar(self):
        """Implementación concreta del método abstracto Persona.registrar."""
        print(f"Profesor registrado: {self.nombre} {self.apellido}")

    def actualizar(self, nombre=None, apellido=None, especialidad=None):
        """Actualiza datos personales y especialidad del docente."""
        if nombre is not None:
            self.nombre = nombre
        if apellido is not None:
            self.apellido = apellido
        if especialidad is not None:
            self.especialidad = especialidad

    def consultar_disponibilidad(self, horario):
        """True si la franja está dentro de su disponibilidad y sin cruces.

        Un docente sin franjas declaradas no puede recibir asignaciones.
        """
        if not self.__disponibilidad:
            return False
        # Dos franjas contiguas registradas antes de la actualización también
        # pueden cubrir un bloque de dos horas; nunca se atraviesa un hueco.
        cobertura = horario.hora_inicio
        for inicio, fin in sorted((i, f) for d, i, f in self.__disponibilidad
                                  if d == horario.dia_semana):
            if inicio <= cobertura < fin:
                cobertura = fin
            if cobertura >= horario.hora_fin:
                break
        if cobertura < horario.hora_fin:
            return False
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

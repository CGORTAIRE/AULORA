"""Franja horaria del sistema AULORA."""
import re

DIAS = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado")
# Formato de 24 horas con dos dígitos: permite comparar las horas como texto.
FORMATO_HORA = re.compile(r"([01]\d|2[0-3]):[0-5]\d")


class Horario:
    """Representa una franja horaria y su asignación académica."""

    def __init__(self, id_horario, dia_semana, hora_inicio, hora_fin, estado="Libre"):
        self.__validar(dia_semana, hora_inicio, hora_fin)
        self.__id_horario = id_horario
        self.__dia_semana = dia_semana
        self.__hora_inicio = hora_inicio
        self.__hora_fin = hora_fin
        self.__estado = estado
        self.__materia = None
        self.__profesor = None
        self.__aula = None

    @staticmethod
    def __validar(dia, inicio, fin):
        """Rechaza días desconocidos, horas mal escritas y rangos invertidos."""
        if dia not in DIAS:
            raise ValueError("Día no válido. Use: " + ", ".join(DIAS))
        if not (FORMATO_HORA.fullmatch(inicio) and FORMATO_HORA.fullmatch(fin)):
            raise ValueError("Las horas deben tener el formato HH:MM, por ejemplo 08:00")
        if inicio >= fin:
            raise ValueError("La hora de inicio debe ser menor que la hora de fin")

    # ---------- Propiedades de solo lectura (encapsulamiento) ----------
    @property
    def id_horario(self):
        return self.__id_horario

    @property
    def dia_semana(self):
        return self.__dia_semana

    @property
    def hora_inicio(self):
        return self.__hora_inicio

    @property
    def hora_fin(self):
        return self.__hora_fin

    @property
    def estado(self):
        return self.__estado

    @property
    def materia(self):
        return self.__materia

    @property
    def profesor(self):
        return self.__profesor

    @property
    def aula(self):
        return self.__aula

    @property
    def duracion_horas(self):
        """Duración de la franja expresada en horas."""
        def minutos(hora):
            horas, mins = hora.split(":")
            return int(horas) * 60 + int(mins)
        return (minutos(self.__hora_fin) - minutos(self.__hora_inicio)) / 60

    # ---------- Comportamiento ----------
    def actualizar(self, dia_semana=None, hora_inicio=None, hora_fin=None):
        """Cambia uno o varios datos de una franja todavía libre."""
        if self.__estado == "Asignado":
            raise ValueError("No se puede modificar un horario ya asignado")
        dia = self.__dia_semana if dia_semana is None else dia_semana
        inicio = self.__hora_inicio if hora_inicio is None else hora_inicio
        fin = self.__hora_fin if hora_fin is None else hora_fin
        self.__validar(dia, inicio, fin)
        self.__dia_semana, self.__hora_inicio, self.__hora_fin = dia, inicio, fin

    def se_solapa_con(self, otro):
        """True si ambas franjas son del mismo día y comparten tiempo."""
        return (
            self.__dia_semana == otro.dia_semana
            and self.__hora_inicio < otro.hora_fin
            and otro.hora_inicio < self.__hora_fin
        )

    def asignar(self, materia, profesor, aula):
        """Vincula materia, docente y aula con la franja."""
        if self.__estado == "Asignado":
            raise ValueError("El horario ya está asignado")
        self.__materia, self.__profesor, self.__aula = materia, profesor, aula
        self.__estado = "Asignado"

    def liberar(self):
        """Quita la asignación y deja la franja disponible."""
        self.__materia = self.__profesor = self.__aula = None
        self.__estado = "Libre"

    def __str__(self):
        base = f"{self.__dia_semana} {self.__hora_inicio}-{self.__hora_fin}"
        if self.__materia is None:
            return f"{base} ({self.__estado})"
        return (f"{base} | {self.__materia.nombre} | {self.__profesor.nombre} "
                f"{self.__profesor.apellido} | {self.__aula.nombre}")

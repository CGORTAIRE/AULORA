class Horario:
    """Representa una franja horaria y su asignación académica."""
    def __init__(self, id_horario, dia_semana, hora_inicio, hora_fin, estado="Libre"):
        self.__id_horario=id_horario; self.__dia_semana=dia_semana
        self.__hora_inicio=hora_inicio; self.__hora_fin=hora_fin; self.__estado=estado
        self.__materia=None; self.__profesor=None; self.__aula=None
    @property
    def id_horario(self): return self.__id_horario
    @property
    def dia_semana(self): return self.__dia_semana
    @property
    def hora_inicio(self): return self.__hora_inicio
    @property
    def hora_fin(self): return self.__hora_fin
    @property
    def estado(self): return self.__estado
    @property
    def materia(self): return self.__materia
    @property
    def profesor(self): return self.__profesor
    @property
    def aula(self): return self.__aula
    def actualizar(self, dia_semana=None, hora_inicio=None, hora_fin=None):
        if self.__estado == "Asignado": raise ValueError("No se puede modificar un horario ya asignado")
        if dia_semana is not None: self.__dia_semana=dia_semana
        if hora_inicio is not None: self.__hora_inicio=hora_inicio
        if hora_fin is not None: self.__hora_fin=hora_fin
    def se_solapa_con(self, otro):
        return self.__dia_semana == otro.dia_semana and self.__hora_inicio < otro.hora_fin and otro.hora_inicio < self.__hora_fin
    def asignar(self, materia, profesor, aula):
        if self.__estado == "Asignado": raise ValueError("El horario ya está asignado")
        self.__materia=materia; self.__profesor=profesor; self.__aula=aula; self.__estado="Asignado"
    def __str__(self):
        base=f"{self.__dia_semana} {self.__hora_inicio}-{self.__hora_fin}"
        if self.__materia is None: return f"{base} ({self.__estado})"
        return f"{base} | {self.__materia.nombre} | {self.__profesor.nombre} {self.__profesor.apellido} | {self.__aula.nombre}"

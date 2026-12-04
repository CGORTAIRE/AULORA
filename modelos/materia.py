class Materia:
    """Asignatura de una carrera y un nivel académico."""

    def __init__(self, id_materia, codigo, nombre, creditos, nivel, tipo_aula=None):
        self.__id_materia = id_materia
        self.__codigo = codigo
        self.nombre = nombre
        self.creditos = creditos
        self.__nivel = nivel
        self.__profesor = None  
        self.__horarios = []
        self.__estudiantes = []
        self.tipo_aula = tipo_aula

    @property
    def id_materia(self):
        return self.__id_materia

    @property
    def codigo(self):
        return self.__codigo

    @property
    def nombre(self):
        return self.__nombre

    @nombre.setter
    def nombre(self, valor):
        if not valor:
            raise ValueError("El nombre de la materia no puede estar vacío")
        self.__nombre = valor

    @property
    def creditos(self):
        return self.__creditos

    @creditos.setter
    def creditos(self, valor):
        if valor <= 0:
            raise ValueError("Los créditos deben ser mayores que 0")
        self.__creditos = valor

    @property
    def horas_semanales(self):
        """Horas de clase por semana: los créditos redondeados (mínimo 1)."""
        return max(1, int(self.__creditos + 0.5))

    @property
    def horas_programadas(self):
        return sum(h.duracion_horas for h in self.__horarios)

    @property
    def nivel(self):
        return self.__nivel

    @nivel.setter
    def nivel(self, valor):
        self.__nivel = valor

    @property
    def tipo_aula(self):
        """Tipo de aula requerido; None significa que sirve cualquiera."""
        return self.__tipo_aula

    @tipo_aula.setter
    def tipo_aula(self, valor):
        self.__tipo_aula = None if valor in (None, "", "Cualquiera") else valor

    @property
    def estudiantes(self):
        return list(self.__estudiantes)

    @property
    def profesor(self):
        return self.__profesor

    @property
    def horarios(self):
        return list(self.__horarios)

    
    def registrar(self):
        
        print(f"Materia registrada: {self.__codigo} - {self.__nombre}")

    def actualizar(self, nombre=None, creditos=None, nivel=None):
        
        if nombre is not None:
            self.nombre = nombre
        if creditos is not None:
            self.creditos = creditos
        if nivel is not None:
            self.nivel = nivel

    def asignar_profesor(self, profesor):
        if self.__horarios and profesor is not self.__profesor:
            raise ValueError("Libere los horarios antes de cambiar el docente")
        self.__profesor = profesor

    def tiene_cupo(self):
        """True si todas las aulas de la materia admiten un estudiante más."""
        return all(
            h.aula is None or h.aula.tiene_capacidad_para(len(self.__estudiantes) + 1)
            for h in self.__horarios
        )

    def inscribir(self, estudiante):
        if estudiante not in self.__estudiantes:
            self.__estudiantes.append(estudiante)

    def retirar(self, estudiante):
        if estudiante in self.__estudiantes:
            self.__estudiantes.remove(estudiante)

    def agregar_horario(self, horario):
        if horario not in self.__horarios:
            self.__horarios.append(horario)

    def quitar_horario(self, horario):
        """Retira una franja de la materia."""
        if horario in self.__horarios:
            self.__horarios.remove(horario)

    def __str__(self):
        return f"Materia({self.__codigo}, {self.__nombre}, nivel {self.__nivel})"

from .persona import Persona


class Estudiante(Persona):
    """Estudiante que cursa materias y consulta sus horarios."""

    def __init__(self, id_estudiante, cedula, nombre, apellido, nivel, paralelo='A', jornada='Matutina'):
        super().__init__(id_estudiante, cedula, nombre, apellido)
        self.__nivel = nivel
        self.__paralelo = paralelo
        self.__jornada = jornada
        self.__materias = []
        self.__materias_arrastre = []
        self.__carrera = None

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
    def paralelo(self):
        return self.__paralelo

    @paralelo.setter
    def paralelo(self, valor):
        if valor not in ("A", "B", "C"):
            raise ValueError("El paralelo debe ser A, B o C")
        self.__paralelo = valor

    @property
    def jornada(self):
        return self.__jornada

    @jornada.setter
    def jornada(self, valor):
        if valor not in ("Matutina", "Vespertina", "Nocturna"):
            raise ValueError("Jornada no válida")
        self.__jornada = valor

    @property
    def carrera(self):
        return self.__carrera

    def asignar_carrera(self, carrera):
        if any(m not in carrera.consultar_materias() for m in self.__materias):
            raise ValueError("El estudiante cursa materias que no son de esa carrera")
        self.__carrera = carrera

    @property
    def materias(self):
        return list(self.__materias)

    @property
    def materias_arrastre(self):
        """Materias de niveles anteriores que el estudiante está repitiendo."""
        return list(getattr(self, "_Estudiante__materias_arrastre", []))

    def asignar_materia_arrastre(self, materia):
        """Inscribe una materia pendiente de un nivel anterior.

        La materia debe tener un horario generado. Reutiliza la matrícula
        normal para validar carrera, cupo y cruces individuales.
        """
        if materia.nivel >= self.nivel:
            raise ValueError("El arrastre debe pertenecer a un semestre anterior")
        if any(m.codigo == materia.codigo for m in self.__materias):
            raise ValueError("El estudiante ya cursa esa materia")
        if not materia.horarios:
            raise ValueError("Primero debe generarse el horario de esa materia")
        if not materia.profesor:
            raise ValueError("La materia todavía no tiene docente asignado")
        if not self.__carrera:
            raise ValueError("Primero debe asignarse una carrera al estudiante")
        if not any(original.codigo == materia.codigo
                   for original in self.__carrera.consultar_materias()):
            raise ValueError("La materia no pertenece a la carrera del estudiante")
        if not self.asignar_materia(materia):
            raise ValueError(self.motivo_rechazo(materia) or
                             "No se pudo matricular la materia de arrastre")
        if not hasattr(self, "_Estudiante__materias_arrastre"):
            self.__materias_arrastre = []
        self.__materias_arrastre.append(materia)
        return True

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

    def motivo_rechazo(self, materia):
        """Explica por qué no puede matricularse; None si sí puede."""
        if materia in self.__materias:
            return "Ya está matriculado en la materia"
        if self.__carrera and not any(
            original.codigo == materia.codigo
            for original in self.__carrera.consultar_materias()
        ):
            return "La materia no pertenece a su carrera"
        if not materia.tiene_cupo():
            return "El aula no tiene capacidad para más estudiantes"
        for h_nuevo in materia.horarios:
            for otra in self.__materias:
                for h_otro in otra.horarios:
                    if h_nuevo.se_solapa_con(h_otro):
                        return "Se cruza con el horario del estudiante"
        return None

    def asignar_materia(self, materia):
        """Matricula al estudiante si cumple todas las restricciones."""
        if self.motivo_rechazo(materia):
            return False
        self.__materias.append(materia)
        materia.inscribir(self)
        return True

    def retirar_materia(self, materia):
        """Anula la matrícula y libera el cupo."""
        if materia in self.__materias:
            self.__materias.remove(materia)
            materia.retirar(self)
        if materia in self.materias_arrastre:
            self.__materias_arrastre.remove(materia)

    def consultar_horario(self):
        """Devuelve una copia de los horarios de sus materias."""
        horarios = []
        for materia in self.__materias:
            horarios.extend(materia.horarios)
        return horarios

    def __str__(self):
        return f"Estudiante({self.nombre} {self.apellido}, nivel {self.nivel}, paralelo {self.paralelo})"

from .persona import Persona


class Estudiante(Persona):
    """Estudiante que cursa materias y consulta su horario."""

    def __init__(self, id_estudiante, cedula, nombre, apellido, nivel=None, paralelo='A', jornada='Matutina'):
        super().__init__(id_estudiante, cedula, nombre, apellido)
        # Un registro personal puede existir antes de la confirmación académica.
        self.__nivel = None
        self.__paralelo = None
        self.__jornada = None
        if nivel is not None:
            self.nivel = nivel
            self.paralelo = paralelo
            self.jornada = jornada
        self.__materias = []
        self.__materias_arrastre = []
        self.__historial_academico = {}
        self.__tutorias = []
        self.__carrera = None

    @property
    def id_estudiante(self):
        return self.identificador

    @property
    def nivel(self):
        return self.__nivel

    @nivel.setter
    def nivel(self, valor):
        if not isinstance(valor, int) or isinstance(valor, bool) or valor <= 0:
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
        codigos_carrera = {m.codigo for m in carrera.consultar_materias()}
        if any(m.codigo not in codigos_carrera for m in self.__materias):
            raise ValueError("El estudiante cursa materias que no son de esa carrera")
        self.__carrera = carrera

    @property
    def materias(self):
        return list(self.__materias)

    @property
    def materias_arrastre(self):
        """Materias de niveles anteriores que el estudiante está repitiendo."""
        return list(self.__materias_arrastre)

    @property
    def historial_academico(self):
        """Copia de los resultados académicos registrados por código de materia."""
        return {codigo: dict(datos) for codigo, datos in getattr(self, "_Estudiante__historial_academico", {}).items()}

    def registrar_resultado_academico(self, materia, resultado, calificacion=None):
        """Registra el resultado de una materia cursada anteriormente.

        resultado acepta únicamente 'Aprobada' o 'Reprobada'. No altera
        automáticamente matrículas activas ni reemplaza el historial de otra materia.
        """
        if resultado not in ("Aprobada", "Reprobada"):
            raise ValueError("El resultado debe ser Aprobada o Reprobada.")
        if self.nivel is None:
            raise ValueError("Confirma primero el semestre del estudiante.")
        if materia.nivel >= self.nivel:
            raise ValueError("Solo se registran resultados de semestres anteriores.")
        if self.__carrera is None:
            raise ValueError("Primero debe asignarse una carrera al estudiante.")
        if not any(m.codigo == materia.codigo for m in self.__carrera.consultar_materias()):
            raise ValueError("La materia no pertenece a la carrera del estudiante.")
        if materia in self.__materias:
            raise ValueError("No se puede cambiar el resultado mientras la materia esté matriculada.")
        if calificacion is not None:
            try:
                calificacion = float(calificacion)
            except (TypeError, ValueError):
                raise ValueError("La calificación debe ser numérica.") from None
            if not 0 <= calificacion <= 10:
                raise ValueError("La calificación debe estar entre 0 y 10.")
        if not hasattr(self, "_Estudiante__historial_academico"):
            self.__historial_academico = {}
        self.__historial_academico[materia.codigo] = {
            "materia": materia.nombre,
            "nivel": materia.nivel,
            "resultado": resultado,
            "calificacion": calificacion,
        }
        return True

    def asignar_materia_arrastre(self, materia):
        """Inscribe una materia pendiente de un nivel anterior.

        La materia debe tener un horario generado. Reutiliza la matrícula
        normal para validar carrera, cupo y cruces individuales.
        """
        if self.nivel is None:
            raise ValueError("Confirma primero el semestre del estudiante.")
        if materia.nivel >= self.nivel:
            raise ValueError("El arrastre debe pertenecer a un semestre anterior")
        historial = getattr(self, "_Estudiante__historial_academico", {}).get(materia.codigo)
        if historial is None:
            raise ValueError("No existe historial académico: registre primero la materia como reprobada.")
        if historial["resultado"] != "Reprobada":
            raise ValueError("Solo se permite arrastrar materias registradas como reprobadas.")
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
        self.__materias_arrastre.append(materia)
        return True

    def registrar(self):
        """Implementación concreta del método abstracto Persona.registrar."""
        print(f"Estudiante registrado: {self.nombre} {self.apellido}")

    def actualizar(self, nombre=None, apellido=None, nivel=None):
        # Parámetros opcionales para actualizar uno o varios datos.
        if nombre is not None:
            self.nombre = nombre
        if apellido is not None:
            self.apellido = apellido
        if nivel is not None:
            self.nivel = nivel

    def motivo_rechazo(self, materia, *, validar_cupo=True):
        """Explica por qué no puede matricularse; None si sí puede.

        Los prerrequisitos se toman de la malla TI-ULEAM 2024. Un curso
        encadenado solo se habilita cuando el historial registra aprobado
        su prerrequisito inmediato.
        """
        if self.nivel is None:
            return "Confirma primero el semestre del estudiante"
        if materia in self.__materias:
            return "Ya está matriculado en la materia"

        prerrequisitos_ti = {
            "TDI-203": ("TDI-104-R", "Algoritmos y Programación"),
            "TDI-406": ("TDI-203", "Estructura de Datos"),
        }
        requisito = prerrequisitos_ti.get(materia.codigo)
        if requisito:
            codigo_requisito, nombre_requisito = requisito
            resultado = getattr(self, "_Estudiante__historial_academico", {}).get(codigo_requisito)
            if resultado is None or resultado.get("resultado") != "Aprobada":
                estado = (
                    "reprobada"
                    if resultado and resultado.get("resultado") == "Reprobada"
                    else "sin aprobar en el historial"
                )
                return (
                    f"No puede matricular {materia.nombre}: primero debe aprobar "
                    f"{nombre_requisito} ({codigo_requisito}). La materia requisito está {estado}."
                )
        if self.__carrera and not any(
            original.codigo == materia.codigo
            for original in self.__carrera.consultar_materias()
        ):
            return "La materia no pertenece a su carrera"
        if validar_cupo and not materia.tiene_cupo():
            return "El aula no tiene capacidad para más estudiantes"
        for h_nuevo in materia.horarios:
            for h_otro in self.consultar_horario():
                if h_nuevo.se_solapa_con(h_otro):
                    return "Se cruza con el horario del estudiante"
        return None

    def asignar_materia(self, materia, *, validar_cupo=True):
        """Matricula si cumple reglas; el generador grupal puede reutilizar su validación de capacidad."""
        if self.motivo_rechazo(materia, validar_cupo=validar_cupo):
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

    @property
    def tutorias(self):
        return list(getattr(self, "_Estudiante__tutorias", []))

    def agregar_tutoria(self, horario):
        from .tutoria import HorarioTutoria
        if not isinstance(horario, HorarioTutoria) or horario.estudiante is not self or horario.estado != "Asignado":
            raise ValueError("La tutoría no corresponde al estudiante.")
        if any(horario.se_solapa_con(h) for h in self.consultar_horario()):
            raise ValueError("La tutoría se cruza con el horario del estudiante.")
        self.__tutorias = self.tutorias + [horario]

    def retirar_tutoria(self, horario):
        self.__tutorias = [h for h in self.tutorias if h is not horario]

    def consultar_horario(self):
        """Devuelve una copia de los horarios de sus materias."""
        horarios = []
        for materia in self.__materias:
            horarios.extend(materia.horarios)
        return horarios + [h for h in self.tutorias if h.estado == "Asignado"]

    def __str__(self):
        contexto = f"nivel {self.nivel}, paralelo {self.paralelo}" if self.nivel is not None else "sin semestre"
        return f"Estudiante({self.nombre} {self.apellido}, {contexto})"

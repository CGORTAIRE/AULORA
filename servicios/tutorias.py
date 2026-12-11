"""Caso de uso de tutorías: agenda individual, disponibilidad y aula."""
from modelos import Materia, Aula
from modelos.tutoria import HorarioTutoria
from .bloques_horarios import ServicioBloquesHorarios
from .inscripcion_academica import ServicioInscripcionAcademica


class ServicioTutorias:
    def __init__(self, sistema):
        self.__sistema = sistema
        self.__bloques = ServicioBloquesHorarios(sistema)

    @staticmethod
    def preparar_aulas(aulas):
        """Añade cinco aulas exclusivas sin sustituir recursos existentes."""
        siguiente = max((a.id_aula for a in aulas), default=0)
        codigos = {a.codigo for a in aulas}
        cantidad = 0
        for i in range(1, 6):
            codigo = f"TUT-{i:02d}"
            if codigo not in codigos:
                siguiente += 1
                aulas.append(Aula(siguiente, codigo, f"Aula de tutorías {i:02d}", 10, "Tutoría"))
                cantidad += 1
        return cantidad

    @staticmethod
    def materias(estudiante, grupos):
        if estudiante is None or estudiante.carrera is None:
            return []
        if grupos is None:
            # Compatibilidad con los casos de uso anteriores sin colección de grupos.
            return [m for m in estudiante.carrera.consultar_materias() if m.nivel == estudiante.nivel]
        grupo = ServicioInscripcionAcademica.grupo_estudiante(estudiante, grupos)
        return grupo.materias if grupo else []

    def docentes(self, estudiante, materia, grupos):
        return [materia.profesor] if (materia in self.materias(estudiante, grupos)
                                     and materia.profesor is not None) else []

    def aulas_disponibles(self, estudiante, materia, profesor, horario, aulas, reservas, grupos=None, *, exigir_disponibilidad=False):
        if horario is None or profesor not in self.docentes(estudiante, materia, grupos):
            return []
        jornada = estudiante.jornada
        if not any((h.dia_semana, h.hora_inicio, h.hora_fin) ==
                   (horario.dia_semana, horario.hora_inicio, horario.hora_fin)
                   for h in self.__bloques.franjas_tutoria([], jornada)):
            return []
        grupo = ServicioInscripcionAcademica.grupo_estudiante(estudiante, grupos or [])
        if grupo and any(horario.se_solapa_con(h) for h in grupo.horarios):
            return []
        if any(horario.se_solapa_con(h) for h in profesor.horarios_asignados):
            return []
        if exigir_disponibilidad and not profesor.consultar_disponibilidad(horario):
            return []
        if any(horario.se_solapa_con(h) for h in estudiante.consultar_horario()):
            return []
        if any((r.profesor is profesor or estudiante in r.grupo.estudiantes)
               and horario.se_solapa_con(r.horario) for r in reservas):
            return []
        return sorted((a for a in aulas if a.tiene_capacidad_para(1) and a.esta_disponible(horario)
                       and not any(horario.se_solapa_con(h) for h in a.horarios_ocupados)
                       and a.tipo == "Tutoría"),
                      key=lambda a: (a.capacidad, a.codigo))

    def horarios_disponibles(self, estudiante, materia, profesor, horarios, aulas, reservas, grupos=None):
        return [h for h in self.__bloques.franjas_tutoria(horarios, estudiante.jornada if estudiante else None)
                if self.aulas_disponibles(estudiante, materia, profesor, h, aulas, reservas, grupos)]

    def bloques_por_confirmar(self, estudiante, materia, profesor, horarios, aulas, reservas, grupos):
        return [h for h in self.__bloques.franjas_tutoria(horarios, estudiante.jornada if estudiante else None)
                if profesor is not None and not profesor.consultar_disponibilidad(h)
                and self.aulas_disponibles(estudiante, materia, profesor, h, aulas, reservas, grupos,
                                           exigir_disponibilidad=False)]

    def confirmar_disponibilidad(self, estudiante, materia, profesor, franja, horarios, aulas, reservas, grupos):
        clave = (franja.dia_semana, franja.hora_inicio, franja.hora_fin)
        if not any((h.dia_semana, h.hora_inicio, h.hora_fin) == clave for h in
                   self.bloques_por_confirmar(estudiante, materia, profesor, horarios, aulas, reservas, grupos)):
            raise ValueError("El bloque no está libre o ya está confirmado.")
        profesor.habilitar_bloque(*clave)

    def asignar(self, estudiante, materia, profesor, franja, aula, horarios, aulas, reservas, grupos=None):
        if aula not in self.aulas_disponibles(estudiante, materia, profesor, franja, aulas, reservas, grupos):
            raise ValueError("El estudiante, docente o aula no están disponibles.")
        if not any(h.dia_semana == franja.dia_semana and h.hora_inicio == franja.hora_inicio
                   and h.hora_fin == franja.hora_fin for h in self.__bloques.franjas_tutoria(horarios, estudiante.jornada if estudiante else None)):
            raise ValueError("Selecciona una franja válida de una hora.")
        identificador = max((h.id_horario for h in horarios), default=0) + 1
        horario = HorarioTutoria(identificador, franja.dia_semana, franja.hora_inicio, franja.hora_fin, estudiante)
        # Materia independiente: no se modifica ni matricula a todo el paralelo.
        actividad = Materia(-identificador, materia.codigo, materia.nombre, materia.creditos,
                            materia.nivel, "Tutoría", horas_semanales=1)
        # La confirmación expresa del usuario al asignar declara esta hora disponible.
        profesor.habilitar_bloque(franja.dia_semana, franja.hora_inicio, franja.hora_fin)
        if not self.__sistema.asignar_horario(horario, actividad, profesor, aula):
            raise ValueError("La asignación no cumple las reglas del sistema.")
        try:
            estudiante.agregar_tutoria(horario)
        except ValueError:
            self.__sistema.liberar_horario(horario)
            raise
        horarios.append(horario)
        return horario

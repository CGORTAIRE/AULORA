"""Fachada que ofrece una entrada sencilla a los casos de uso."""
from typing import Optional

from .asignacion_horarios import ServicioAsignacionHorarios
from .asignacion_docentes import ServicioAsignacionDocentes
from .generacion_horarios import ServicioGeneracionHorarios
from .politicas import PoliticaAsignacion
from .bloques_horarios import ServicioBloquesHorarios
from .tutorias import ServicioTutorias
from .inscripcion_academica import ServicioInscripcionAcademica
from .personas_demo import ServicioPersonasDemo
from .entorno_demo import ServicioEntornoDemo
from modelos.tutoria import HorarioTutoria
from modelos.horario import Horario
from .reglas_jornada import franja_valida
from .integridad_academica import ServicioIntegridadAcademica


class SistemaAulora:
    """Patrón estructural Facade: simplifica el uso del subsistema."""

    def __init__(self, politica: Optional[PoliticaAsignacion] = None):
        self.__asignador = ServicioAsignacionHorarios(politica)
        self.__generador = ServicioGeneracionHorarios(self)
        self.__docentes = ServicioAsignacionDocentes()
        self.__bloques = ServicioBloquesHorarios(self)
        self.__tutorias = ServicioTutorias(self)
        self.__inscripcion = ServicioInscripcionAcademica()
        self.__personas_demo = ServicioPersonasDemo()
        self.__entorno_demo = ServicioEntornoDemo()
        self.__integridad = ServicioIntegridadAcademica()

    def asignar_horario(self, horario, materia, profesor, aula) -> bool:
        return self.__asignador.asignar(horario, materia, profesor, aula)

    def editar_horario(self, horario, dia_semana, hora_inicio, hora_fin, profesor, aula, *, grupo=None, reservas=()) -> bool:
        """Edita una asignación a través del servicio de dominio."""
        if horario.estado != "Asignado" or isinstance(horario, HorarioTutoria):
            return False
        try:
            nueva = Horario(0, dia_semana, hora_inicio, hora_fin)
        except ValueError:
            return False
        materia = horario.materia
        if grupo is not None:
            if horario not in grupo.horarios or not franja_valida(nueva, grupo.jornada):
                return False
            if any(h is not horario and nueva.se_solapa_con(h) for h in grupo.horarios):
                return False
            if not aula.tiene_capacidad_para(len(grupo.estudiantes)):
                return False
        cambio_docente = profesor is not materia.profesor
        afectadas = [nueva] + ([h for h in materia.horarios if h is not horario] if cambio_docente else [])
        if cambio_docente and any(r.materia is materia for r in reservas):
            return False
        if cambio_docente and grupo is not None and any(
                h.materia.codigo == materia.codigo for e in grupo.estudiantes for h in e.tutorias):
            return False
        if any((r.profesor is profesor or (grupo is not None and (r.grupo is grupo or
                 any(e in r.grupo.estudiantes for e in grupo.estudiantes))))
               and any(h.se_solapa_con(r.horario) for h in afectadas) for r in reservas):
            return False
        return self.__asignador.editar(
            horario, dia_semana, hora_inicio, hora_fin, profesor, aula
        )

    def liberar_horario(self, horario) -> bool:
        liberado = self.__asignador.liberar(horario)
        if liberado and isinstance(horario, HorarioTutoria):
            horario.estudiante.retirar_tutoria(horario)
        return liberado

    def matricular(self, estudiante, materia, horarios, aulas):
        """Matricula y, si la materia no tiene clase, le asigna una automáticamente."""
        return self.generar_horario_estudiante(estudiante, [materia], horarios, aulas)

    def generar_horario_estudiante(self, estudiante, materias, horarios, aulas):
        """Delega la generación automática al servicio especializado."""
        return self.__generador.generar(estudiante, materias, horarios, aulas)

    def generar_horario_nivel(self, carrera, nivel, estudiantes, materias, horarios, aulas):
        """Genera un horario compartido para todos los estudiantes del nivel."""
        return self.__generador.generar_nivel(
            carrera, nivel, estudiantes, materias, horarios, aulas
        )

    def generar_horario_grupo(self, grupo, horarios, aulas):
        """Facade para generar el horario de un paralelo completo."""
        return self.__generador.generar_grupo(grupo, horarios, aulas)

    def consultar_materias_docentes(self, carrera, nivel, grupos, paralelo):
        return self.__docentes.consultar(carrera, nivel, grupos, paralelo)

    def asignar_docente(self, carrera, nivel, grupos, paralelo, codigos, profesor, reservas=()):
        return self.__docentes.asignar(carrera, nivel, grupos, paralelo, codigos, profesor, reservas)

    def bloques_disponibles(self, grupo, materia, horarios, reservas):
        return self.__bloques.disponibles(grupo, materia, horarios, reservas)

    def reservar_bloque(self, grupo, materia, horario, horarios, reservas):
        return self.__bloques.reservar(grupo, materia, horario, horarios, reservas)

    def borrar_clase_generada(self, grupo, horario):
        return self.__bloques.borrar_clase(grupo, horario)

    def generar_desde_reservas(self, grupo, reservas, horarios, aulas):
        return self.__bloques.generar(grupo, reservas, horarios, aulas)

    def preparar_aulas_tutoria(self, aulas):
        return self.__tutorias.preparar_aulas(aulas)

    def horarios_tutoria(self, estudiante, materia, profesor, horarios, aulas, reservas, grupos=None):
        return self.__tutorias.horarios_disponibles(estudiante, materia, profesor, horarios, aulas, reservas, grupos)

    def aulas_tutoria(self, estudiante, materia, profesor, horario, aulas, reservas, grupos=None):
        return self.__tutorias.aulas_disponibles(estudiante, materia, profesor, horario, aulas, reservas, grupos)

    def asignar_tutoria(self, estudiante, materia, profesor, franja, aula, horarios, aulas, reservas, grupos=None):
        return self.__tutorias.asignar(estudiante, materia, profesor, franja, aula, horarios, aulas, reservas, grupos)

    def configurar_horas_bloque(self, grupo, materia, horas, reservas):
        return self.__bloques.configurar_horas(grupo, materia, horas, reservas)

    def grupo_estudiante(self, estudiante, grupos):
        return self.__inscripcion.grupo_estudiante(estudiante, grupos)

    def confirmar_semestre(self, estudiante, carrera, nivel, paralelo, grupos, reservas, *, diferir_matricula=False):
        """Confirma contexto; permite diferir materias regulares para registrar arrastres primero."""
        return self.__inscripcion.confirmar(
            estudiante, carrera, nivel, paralelo, grupos, reservas,
            diferir_matricula=diferir_matricula
        )

    def materias_tutoria(self, estudiante, grupos):
        return self.__tutorias.materias(estudiante, grupos)

    def docentes_tutoria(self, estudiante, materia, grupos):
        return self.__tutorias.docentes(estudiante, materia, grupos)

    def bloques_tutoria_por_confirmar(self, estudiante, materia, profesor, horarios, aulas, reservas, grupos):
        return self.__tutorias.bloques_por_confirmar(estudiante, materia, profesor, horarios, aulas, reservas, grupos)

    def confirmar_disponibilidad_tutoria(self, estudiante, materia, profesor, franja, horarios, aulas, reservas, grupos):
        return self.__tutorias.confirmar_disponibilidad(estudiante, materia, profesor, franja, horarios, aulas, reservas, grupos)

    def generar_personas_demo(self, profesores, estudiantes):
        """Prepara registros personales de demostración sin asignaciones."""
        return self.__personas_demo.generar(profesores, estudiantes)

    def cargar_recursos_demo(self, carreras, materias, aulas, horarios, grupos):
        """Prepara el catálogo de demostración sin asignar personas."""
        return self.__entorno_demo.cargar(carreras, materias, aulas, horarios, grupos)

    def motivo_eliminacion_academica(self, objeto, grupos, reservas, estudiantes):
        return self.__integridad.motivo_eliminacion(objeto, grupos, reservas, estudiantes)

    def desvincular_registro_academico(self, objeto, carreras, grupos, reservas, estudiantes):
        return self.__integridad.desvincular(objeto, carreras, grupos, reservas, estudiantes)

    def vincular_materias(self, carrera, materias, grupos, catalogo):
        return self.__integridad.vincular(carrera, materias, grupos, catalogo)

    def sincronizar_materias_paralelos(self, carreras, grupos, catalogo):
        """Recupera copias faltantes de la malla sin alterar asignaciones existentes."""
        return self.__integridad.sincronizar(carreras, grupos, catalogo)

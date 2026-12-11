"""Planificación de bloques de dos horas y generación a partir de reservas."""
from dataclasses import dataclass
from modelos.horario import DIAS
from .fabrica_horarios import FabricaHorarios

from .reglas_jornada import JORNADAS, franja_valida, franjas

@dataclass(frozen=True, eq=False)
class ReservaBloque:
    grupo: object
    materia: object
    horario: object

    @property
    def profesor(self):
        return self.materia.profesor


class ServicioBloquesHorarios:
    """Valida reservas por paralelo y docente; delega la asignación efectiva."""
    def __init__(self, sistema):
        self.__sistema = sistema
        self.__fabrica = FabricaHorarios()

    @staticmethod
    def _minutos(hora):
        h, m = map(int, hora.split(":"))
        return h * 60 + m

    @staticmethod
    def _hora(minutos):
        return f"{minutos // 60:02d}:{minutos % 60:02d}"

    def _franjas_cubiertas(self, horarios, jornada, duracion, clase):
        """Genera franjas ancladas al inicio de jornada, con cobertura real del catálogo."""
        jornadas = [JORNADAS[jornada]] if jornada else JORNADAS.values()
        resultado = []
        for dia in DIAS:
            intervalos = sorted((self._minutos(h.hora_inicio), self._minutos(h.hora_fin))
                                for h in horarios if h.dia_semana == dia)
            unidos = []
            for inicio, fin in intervalos:
                if unidos and inicio <= unidos[-1][1]:
                    unidos[-1][1] = max(fin, unidos[-1][1])
                else:
                    unidos.append([inicio, fin])
            for desde, hasta in jornadas:
                comienzo = self._minutos(desde)
                limite = comienzo + 240 if clase else self._minutos(hasta)
                for hora in range(comienzo, limite - duracion + 1, duracion):
                    if any(inicio <= hora and hora + duracion <= fin for inicio, fin in unidos):
                        resultado.append(self.__fabrica.crear(0, dia, self._hora(hora), self._hora(hora+duracion)))
        return resultado

    def bloques(self, horarios, jornada=None):
        """Dos bloques fijos de dos horas; la quinta hora no se usa para clases."""
        return self._franjas_cubiertas(horarios, jornada, 120, True)

    def franjas_tutoria(self, horarios, jornada=None):
        """La quinta hora de cada jornada es una franja institucional fija."""
        return [self.__fabrica.crear(0, dia, inicio, fin)
                for dia in DIAS for inicio, fin in franjas(jornada, tutoria=True)]

    @staticmethod
    def _mismos_recursos(grupo, materia, reserva):
        return (reserva.grupo is grupo or reserva.profesor is materia.profesor
                or any(e in reserva.grupo.estudiantes for e in grupo.estudiantes))

    def _conflicto(self, grupo, materia, horario, reservas):
        if materia.profesor is None:
            return True
        agendas = grupo.horarios + materia.profesor.horarios_asignados
        agendas += [h for e in grupo.estudiantes for h in e.consultar_horario()]
        return (any(horario.se_solapa_con(h) for h in agendas)
                or any(self._mismos_recursos(grupo, materia, r) and horario.se_solapa_con(r.horario)
                       for r in reservas))

    def disponibles(self, grupo, materia, horarios, reservas):
        if grupo is None or materia is None or materia not in grupo.materias or materia.profesor is None:
            return []
        horas = materia.horas_semanales
        reservadas = sum(r.horario.duracion_horas for r in reservas if r.materia is materia)
        if not horas or horas % 2 or materia.horas_programadas + reservadas + 2 > horas:
            return []
        return [h for h in self.bloques(horarios, grupo.jornada)
                if not self._conflicto(grupo, materia, h, reservas)]

    @staticmethod
    def configurar_horas(grupo, materia, horas, reservas):
        if grupo is None or materia is None or materia not in grupo.materias:
            raise ValueError("Selecciona una materia del paralelo.")
        if isinstance(horas, bool) or not isinstance(horas, int) or horas < 2 or horas > 40 or horas % 2:
            raise ValueError("Las horas semanales deben ser un entero par de 2 a 40.")
        if any(r.materia is materia for r in reservas) or materia.horarios:
            raise ValueError("Libera las clases y quita las reservas antes de cambiar las horas.")
        materia.actualizar(horas_semanales=horas)

    def reservar(self, grupo, materia, horario, horarios, reservas):
        clave = (horario.dia_semana, horario.hora_inicio, horario.hora_fin)
        if not any((h.dia_semana, h.hora_inicio, h.hora_fin) == clave
                   for h in self.disponibles(grupo, materia, horarios, reservas)):
            raise ValueError("El bloque no está disponible o supera las horas semanales.")
        materia.profesor.habilitar_bloque(*clave)
        reserva = ReservaBloque(grupo, materia, horario)
        reservas.append(reserva)
        return reserva

    def borrar_clase(self, grupo, horario):
        """Libera una clase del paralelo sin eliminar matrícula ni catálogo de franjas."""
        if grupo is None or horario is None or not any(h is horario for h in grupo.horarios):
            raise ValueError("Selecciona una clase generada del paralelo.")
        if not self.__sistema.liberar_horario(horario):
            raise ValueError("La clase ya no está asignada.")

    def generar(self, grupo, reservas, horarios, aulas):
        asignados, pendientes = [], []
        siguiente = max((h.id_horario for h in horarios), default=0)
        claves_validas = {(h.dia_semana, h.hora_inicio, h.hora_fin)
                          for h in self.bloques(horarios, grupo.jornada)}
        for materia in grupo.materias:
            horas = materia.horas_semanales
            propias = [r for r in reservas if r.grupo is grupo and r.materia is materia]
            existentes = materia.horarios
            if not horas or horas % 2 or any(not franja_valida(h, grupo.jornada) for h in existentes):
                pendientes.append((materia, "Revisa las horas semanales: deben ser pares y las clases de dos horas."))
                continue
            if any((r.horario.dia_semana, r.horario.hora_inicio, r.horario.hora_fin) not in claves_validas
                   for r in propias):
                pendientes.append((materia, "Quita y vuelve a reservar los bloques fuera de la jornada fija."))
                continue
            if materia.horas_programadas + 2*len(propias) != horas:
                pendientes.append((materia, f"Faltan reservar bloques: {materia.horas_programadas + 2*len(propias):g}/{horas} horas."))
                continue
            nuevos = []
            motivo = None
            if not grupo.estudiantes:
                motivo = "El paralelo no tiene estudiantes."
            if materia.profesor is None:
                motivo = "Falta docente."
            for reserva in propias if motivo is None else []:
                franja = reserva.horario
                otras = [r for r in reservas if r is not reserva]
                if self._conflicto(grupo, materia, franja, otras):
                    motivo = "Una reserva ya no es compatible con las agendas."
                    break
                siguiente += 1
                horario = self.__fabrica.crear(siguiente, franja.dia_semana, franja.hora_inicio, franja.hora_fin)
                # El docente confirma su disponibilidad al reservar.
                materia.profesor.habilitar_bloque(horario.dia_semana, horario.hora_inicio, horario.hora_fin)
                compatibles = sorted((a for a in aulas if a.tipo != "Tutoría" and a.tiene_capacidad_para(len(grupo.estudiantes))
                                      and a.esta_disponible(horario)
                                      and (not materia.tipo_aula or materia.tipo_aula.lower() == a.tipo.lower())),
                                     key=lambda a: (a.capacidad, a.codigo))
                if not any(self.__sistema.asignar_horario(horario, materia, materia.profesor, aula)
                           for aula in compatibles):
                    motivo = "No hay aula compatible o docente disponible para el bloque reservado."
                    break
                nuevos.append(horario)
            matriculados = []
            if motivo is None:
                if any(not h.aula.tiene_capacidad_para(len(grupo.estudiantes)) for h in materia.horarios):
                    motivo = "No hay cupo para todo el paralelo."
                else:
                    for estudiante in grupo.estudiantes:
                        if materia in estudiante.materias:
                            continue
                        if not estudiante.asignar_materia(materia):
                            motivo = "Un estudiante tiene un cruce o no puede matricularse."
                            break
                        matriculados.append(estudiante)
            if motivo:
                for estudiante in matriculados:
                    estudiante.retirar_materia(materia)
                for horario in nuevos:
                    self.__sistema.liberar_horario(horario)
                pendientes.append((materia, motivo))
                continue
            horarios.extend(nuevos)
            for reserva in propias:
                reservas.remove(reserva)
            asignados.extend((materia, h, h.aula) for h in nuevos)
        return {"asignados": asignados, "pendientes": pendientes, "estudiantes": grupo.estudiantes}

"""Consulta y asignación de docentes por malla y paralelo."""


class ServicioAsignacionDocentes:
    """Coordina materias de catálogo y copias independientes de los grupos."""

    TODOS = "Todos los paralelos"

    def _destinos(self, carrera, nivel, grupos, paralelo):
        if carrera is None:
            return {}
        base = {m.codigo: m for m in carrera.consultar_materias() if m.nivel == nivel}
        seleccionados = [g for g in grupos if g.carrera is carrera and g.nivel == nivel
                         and (paralelo == self.TODOS or g.paralelo == paralelo)]
        destinos = {codigo: [m] if paralelo == self.TODOS else []
                    for codigo, m in base.items()}
        for grupo in seleccionados:
            for materia in grupo.materias:
                lista = destinos.get(materia.codigo)
                if lista is not None and materia not in lista:
                    lista.append(materia)
        return {codigo: (base[codigo], materias) for codigo, materias in destinos.items() if materias}

    def consultar(self, carrera, nivel, grupos, paralelo):
        resultado = []
        for base, materias in self._destinos(carrera, nivel, grupos, paralelo).values():
            nombres = {f"{m.profesor.nombre} {m.profesor.apellido}" if m.profesor else "Sin docente"
                       for m in materias}
            resultado.append((base, " / ".join(sorted(nombres))))
        return resultado

    def asignar(self, carrera, nivel, grupos, paralelo, codigos, profesor, reservas=()):
        if profesor is None or carrera is None or not codigos:
            raise ValueError("Selecciona carrera, materias y docente.")
        destinos = self._destinos(carrera, nivel, grupos, paralelo)
        if any(codigo not in destinos for codigo in codigos):
            raise ValueError("Hay materias que no pertenecen al alcance seleccionado.")
        materias = list(dict.fromkeys(m for codigo in codigos for m in destinos[codigo][1]))
        # Prevalidación completa: ninguna modificación parcial si una clase está asignada.
        if any(m.horarios and m.profesor is not profesor for m in materias):
            raise ValueError("Libera primero los horarios de las materias cuyo docente deseas cambiar.")
        if any(r.materia in materias and r.profesor is not profesor for r in reservas):
            raise ValueError("Quita primero las reservas de las materias cuyo docente deseas cambiar.")
        for materia in materias:
            materia.asignar_profesor(profesor)
        return len(materias)

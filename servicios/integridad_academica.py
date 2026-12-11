"""Protege las relaciones entre el catálogo académico y los paralelos."""
from modelos import Carrera, Materia


class ServicioIntegridadAcademica:
    @staticmethod
    def copias(materia, grupos):
        return [(g, m) for g in grupos if materia in g.carrera.consultar_materias()
                for m in g.materias if m.codigo == materia.codigo]

    def motivo_eliminacion(self, objeto, grupos, reservas, estudiantes):
        if isinstance(objeto, Carrera):
            if any(e.carrera is objeto for e in estudiantes):
                return "La carrera tiene estudiantes. Retíralos antes de eliminarla."
            if any(g.carrera is objeto and (g.estudiantes or g.horarios) for g in grupos):
                return "La carrera tiene paralelos en uso. Libera sus clases primero."
            if any(r.grupo.carrera is objeto for r in reservas):
                return "Quita primero las reservas de la carrera."
        if isinstance(objeto, Materia):
            copias = [m for _, m in self.copias(objeto, grupos)]
            vinculadas = [objeto, *copias]
            if any(m.horarios or m.estudiantes for m in vinculadas):
                return "La materia tiene clases o matrículas en el catálogo o en un paralelo."
            if any(r.materia in vinculadas for r in reservas):
                return "Quita primero las reservas de la materia en sus paralelos."
            if any(e.carrera and objeto in e.carrera.consultar_materias() and
                   any(h.materia.codigo == objeto.codigo for h in e.tutorias)
                   for e in estudiantes):
                return "Libera primero las tutorías de la materia."
        return None

    def desvincular(self, objeto, carreras, grupos, reservas, estudiantes):
        motivo = self.motivo_eliminacion(objeto, grupos, reservas, estudiantes)
        if motivo:
            raise ValueError(motivo)
        if isinstance(objeto, Carrera):
            grupos[:] = [g for g in grupos if g.carrera is not objeto]
        elif isinstance(objeto, Materia):
            for grupo, copia in self.copias(objeto, grupos):
                grupo.quitar_materia(copia)
            for carrera in carreras:
                carrera.quitar_materia(objeto)

    @staticmethod
    def _planificar_copias(mallas, grupos, catalogo):
        """Prepara solo copias faltantes, sin modificar materias existentes."""
        for bases in mallas.values():
            if len({m.codigo for m in bases}) != len(bases):
                raise ValueError("Hay códigos de materia duplicados en una carrera.")
        siguiente = max([1000, *(m.id_materia for m in catalogo),
                         *(m.id_materia for bases in mallas.values() for m in bases),
                         *(m.id_materia for g in grupos for m in g.materias)])
        plan = []
        for grupo in grupos:
            existentes = {m.codigo for m in grupo.materias}
            for base in mallas.get(grupo.carrera, ()):
                if base.nivel != grupo.nivel or base.codigo in existentes:
                    continue
                siguiente += 1
                copia = Materia(siguiente, base.codigo, base.nombre, base.creditos,
                                base.nivel, base.tipo_aula, base.horas_semanales)
                if base.profesor is not None:
                    copia.asignar_profesor(base.profesor)
                plan.append((grupo, copia))
                existentes.add(base.codigo)
        return plan

    def sincronizar(self, carreras, grupos, catalogo):
        """Completa los paralelos existentes sin tocar docentes, horas ni reservas.

        No crea paralelos nuevos, no matricula estudiantes y no genera horarios.
        Repetir la operación sobre la misma malla no crea duplicados.
        """
        mallas = {c: c.consultar_materias() for c in carreras}
        plan = self._planificar_copias(mallas, grupos, catalogo)
        for grupo, copia in plan:
            grupo.agregar_materia(copia)
        return len(plan)

    def vincular(self, carrera, nuevas, grupos, catalogo):
        """Vincula al catálogo y completa los paralelos del semestre correspondiente."""
        nuevas = list(nuevas)
        actuales = carrera.consultar_materias()
        codigos = {m.codigo for m in actuales}
        if (any(m not in catalogo for m in nuevas)
                or len({m.codigo for m in nuevas}) != len(nuevas)
                or any(m.codigo in codigos for m in nuevas)):
            raise ValueError("Las materias deben pertenecer al catálogo y tener códigos únicos en la carrera.")
        # Preparar todas las copias antes de cambiar la malla.
        plan = self._planificar_copias({carrera: actuales + nuevas}, grupos, catalogo)
        for base in nuevas:
            carrera.agregar_materia(base)
        for grupo, copia in plan:
            grupo.agregar_materia(copia)
        return len(plan)

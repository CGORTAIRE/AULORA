"""Reglas institucionales compartidas por todas las rutas de asignación."""
JORNADAS = {
    "Matutina": ("07:00", "12:00"),
    "Vespertina": ("13:00", "18:00"),
    "Nocturna": ("18:00", "23:00"),
}


def minutos(hora):
    h, m = map(int, hora.split(":"))
    return h * 60 + m


def hora(minutos_total):
    return f"{minutos_total // 60:02d}:{minutos_total % 60:02d}"


def franjas(jornada=None, *, tutoria=False):
    """Devuelve pares de horas canónicos; None significa todas las jornadas."""
    if jornada is not None and jornada not in JORNADAS:
        return ()
    jornadas = (JORNADAS[jornada],) if jornada else JORNADAS.values()
    return tuple((hora(i), hora(i + (60 if tutoria else 120)))
                 for inicio, _ in jornadas
                 for i in ([minutos(inicio) + 240] if tutoria else
                           [minutos(inicio), minutos(inicio) + 120]))


def franja_valida(horario, jornada=None, *, tutoria=False):
    return (horario.hora_inicio, horario.hora_fin) in franjas(jornada, tutoria=tutoria)

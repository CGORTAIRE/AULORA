"""Carga el catálogo de demostración previo sin asignaciones a personas."""
from modelos import Aula, Carrera, GrupoAcademico, Materia
from modelos.horario import DIAS
from .fabrica_horarios import FabricaHorarios
from .tutorias import ServicioTutorias


class ServicioEntornoDemo:
    """Prepara recursos académicos sin borrar registros ni asignar personas."""
    PLAN = (
        (1, "TDI-110", "Tecnologías de la Información", 2.50),
        (1, "TDI-104-R", "Algoritmos y Programación", 3.33),
        (1, "PDU-2212", "Física General", 2.00),
        (1, "PDU-1201", "Álgebra Lineal", 3.00),
        (1, "9901V01-R22", "Cátedra Alfaro", 2.00),
        (1, "PDU-5202", "Metodología de la Investigación", 2.50),

        (2, "TDI-302", "Sistemas Operativos", 3.00),
        (2, "TDI-203", "Estructura de Datos", 3.00),
        (2, "TDI-204", "Sistemas Eléctricos y Electrónicos", 2.00),
        (2, "TDI-201", "Matemáticas Discretas", 3.00),
        (2, "TDI-403", "Interfaces Humano-Computador", 3.00),

        (3, "TDI-404", "Aplicación de Sistemas Operativos", 3.00),
        (3, "TDI-402", "Análisis y Diseño de Bases de Datos", 3.00),
        (3, "TDI-304", "Sistemas Digitales", 3.00),
        (3, "TDI-303", "Programación Orientada a Objetos", 3.33),
        (3, "TDI-406", "Ingeniería de Requisitos", 2.50),

        (4, "TDI-405", "Sistemas de Comunicaciones", 2.00),
        (4, "TDI-504-R", "Gestión de Bases de Datos", 3.33),
        (4, "PDU-1209", "Estadística y Probabilidad", 2.00),
        (4, "TDI-704", "Gobierno de Tecnologías de la Información", 2.00),
        (4, "TDI-506", "Ingeniería de Software I", 2.50),
        (4, "TDI-1004", "Deontología Profesional", 2.00),

        (5, "TDI-505", "Redes de Computadoras", 3.00),
        (5, "TDI-604", "Minería de Datos", 3.00),
        (5, "TDI-503", "Aplicaciones Web I", 3.00),
        (5, "TDI-803", "Gestión de Proyectos de Tecnologías de la Información", 2.33),
        (5, "TDI-605", "Ingeniería de Software II", 2.50),

        (6, "TDI-602", "Tecnologías de Conmutación y Enrutamiento", 2.00),
        (6, "TDI-703", "Inteligencia de Negocios", 2.00),
        (6, "TDI-610", "Aplicaciones Web II", 3.00),
        (6, "TDI-702AC", "Seguridad de la Información", 2.00),
        (6, "TDI-705", "Sistemas Corporativos de Gestión", 2.00),
        (6, "FIP-6302-1", "Prácticas de Servicio Comunitario", 2.50),

        (7, "TDI-706", "Administración de Servidores", 2.50),
        (7, "TDI-802", "Inteligencia Artificial", 2.00),
        (7, "TDI-710", "Aplicaciones Móviles", 3.00),
        (7, "TDI-904", "Auditoría de Seguridad de la Información", 2.00),
        (7, "TDI-902", "Trabajo de Integración Curricular: Fase de Diseño", 4.00),
        (7, "PRA-LAB-I", "Prácticas Laborales I", 3.75),

        (8, "TDI-810", "Sistemas Distribuidos", 3.00),
        (8, "TDI-1001", "Integración de Sistemas y Plataformas", 3.00),
        (8, "TDI-1003", "Tecnologías de Información Emergentes", 2.00),
        (8, "TDI-902-R", "Informática Forense", 3.00),
        (8, "TDI-902-I", "Trabajo de Integración Curricular: Fase de Resultados e Informe", 3.92),
        (8, "PRA-LAB-II", "Prácticas Laborales II", 2.50),
    )

    FRANJAS = (
        ("07:00", "08:00"), ("08:00", "09:00"), ("09:00", "10:00"),
        ("10:00", "11:00"), ("11:00", "12:00"),
        ("13:00", "14:00"), ("14:00", "15:00"), ("15:00", "16:00"),
        ("16:00", "17:00"), ("17:00", "18:00"),
        ("18:00", "19:00"), ("19:00", "20:00"),
        ("20:00", "21:00"), ("21:00", "22:00"), ("22:00", "23:00"),
    )

    def __init__(self, fabrica=None):
        self.__fabrica = fabrica if fabrica is not None else FabricaHorarios()

    def cargar(self, carreras, materias, aulas, horarios, grupos):
        """Añade recursos faltantes; conserva las entidades y relaciones existentes.

        Si ya existe la carrera demo con una malla propia, se respeta su malla.
        No se crean reservas, asignaciones docentes ni matrículas.
        """
        antes = tuple(map(len, (carreras, materias, aulas, horarios, grupos)))
        carrera = next((c for c in carreras if c.codigo == "TI-ULEAM"), None)
        if carrera is None:
            carrera = Carrera(max((c.id_carrera for c in carreras), default=0) + 1,
                              "TI-ULEAM", "Tecnologías de la Información",
                              "Ciencias de la Vida y Tecnologías")
            carreras.append(carrera)
        # No reemplazar una malla que el usuario ya haya configurado.
        if not carrera.consultar_materias():
            siguiente = max((m.id_materia for m in materias), default=0)
            ocupadas = {m for c in carreras if c is not carrera for m in c.consultar_materias()}
            for nivel, codigo, nombre, creditos in self.PLAN:
                # Reutilizar una materia de catálogo que aún no pertenezca a otra carrera.
                materia = next((m for m in materias if m.codigo == codigo and m.nivel == nivel
                                and m not in ocupadas), None)
                if materia is None:
                    siguiente += 1
                    materia = Materia(siguiente, codigo, nombre, creditos, nivel)
                    materias.append(materia)
                carrera.agregar_materia(materia)
        # Paralelos vacíos para poder asignar profesores antes de matricular alumnos.
        siguiente = max([1000, *(m.id_materia for m in materias),
                         *(m.id_materia for g in grupos for m in g.materias)])
        claves_grupo = {(g.carrera, g.nivel, g.paralelo) for g in grupos}
        for nivel in sorted({m.nivel for m in carrera.consultar_materias()}):
            bases = [m for m in carrera.consultar_materias() if m.nivel == nivel]
            for paralelo in GrupoAcademico.JORNADAS:
                if (carrera, nivel, paralelo) in claves_grupo:
                    continue
                copias = []
                for base in bases:
                    siguiente += 1
                    copias.append(Materia(siguiente, base.codigo, base.nombre,
                                          base.creditos, nivel, base.tipo_aula,
                                          base.horas_semanales))
                grupos.append(GrupoAcademico(carrera, nivel, paralelo, materias=copias))
        siguiente = max((a.id_aula for a in aulas), default=0)
        codigos_aula = {a.codigo for a in aulas}
        catalogo = [(f"A-{100+i}", f"Aula de teoría {100+i}", 40, "Teoría")
                    for i in range(1, 13)]
        catalogo += [(f"LAB-{i:02d}", f"Laboratorio {i:02d}", 35, "Laboratorio")
                     for i in range(1, 7)]
        for codigo, nombre, capacidad, tipo in catalogo:
            if codigo not in codigos_aula:
                siguiente += 1
                aulas.append(Aula(siguiente, codigo, nombre, capacidad, tipo))
        ServicioTutorias.preparar_aulas(aulas)
        siguiente = max((h.id_horario for h in horarios), default=0)
        franjas = {(h.dia_semana, h.hora_inicio, h.hora_fin) for h in horarios}
        for dia in DIAS:
            for inicio, fin in self.FRANJAS:
                if (dia, inicio, fin) not in franjas:
                    siguiente += 1
                    horarios.append(self.__fabrica.crear(siguiente, dia, inicio, fin))
        despues = tuple(map(len, (carreras, materias, aulas, horarios, grupos)))
        return dict(zip(("carreras", "materias", "aulas", "franjas", "paralelos"),
                        (b - a for a, b in zip(antes, despues))))

"""Genera únicamente registros personales ficticios, sin contexto académico."""
from modelos import Profesor, Estudiante


class ServicioPersonasDemo:
    """Construye lotes sin reemplazar ni modificar registros existentes."""
    DOCENTES = (
            ("Andrea", "Mendoza", "Programación"),
            ("Carlos", "Zambrano", "Programación"),
            ("María", "Cedeño", "Bases de datos"),
            ("Jorge", "Vera", "Bases de datos"),
            ("Daniela", "Ponce", "Redes"),
            ("Luis", "Mora", "Redes"),
            ("Gabriela", "Loor", "Sistemas operativos"),
            ("Pedro", "Cevallos", "Sistemas operativos"),
            ("Sofía", "Delgado", "Matemáticas"),
            ("Miguel", "Paz", "Matemáticas"),
            ("Paola", "Bravo", "Ingeniería de software"),
            ("José", "Mendoza", "Ingeniería de software"),
            ("Camila", "Reyes", "Seguridad informática"),
            ("David", "Molina", "Seguridad informática"),
            ("Valeria", "Alcívar", "Inteligencia artificial"),
            ("Mateo", "Vera", "Inteligencia artificial"),
            ("Isabel", "Ponce", "Electrónica"),
            ("Javier", "Loor", "Electrónica"),
            ("Emilia", "Cedeño", "Investigación"),
            ("Samuel", "Bravo", "Investigación"),
            ("Renata", "Mora", "Gestión TI"),
            ("Adrián", "Paz", "Gestión TI"),
            ("Julieta", "Reyes", "Física"),
            ("Benjamín", "Molina", "Física"),
            ("Antonella", "Delgado", "Aplicaciones web"),
            ("Thiago", "Zambrano", "Aplicaciones web"),
            ("Mariana", "Cevallos", "Auditoría"),
            ("Nicolás", "Alcívar", "Auditoría"),
            ("Lucía", "Mendoza", "Sistemas distribuidos"),
            ("Martín", "Vera", "Sistemas distribuidos"),
    )

    ESTUDIANTES = (
        ("Sofía", "Vera"), ("Mateo", "Ponce"), ("Valentina", "Loor"),
        ("Ismael", "Mendoza"), ("Camila", "Reyes"), ("Joaquín", "Mora"),
        ("Daniela", "Cedeño"), ("Andrés", "Zambrano"), ("Paula", "Bravo"),
        ("Gabriel", "Delgado"), ("Lucía", "Paz"), ("Martín", "Cevallos"),
        ("Emilia", "Alcívar"), ("Sebastián", "Molina"), ("Antonella", "Vera"),
        ("Elena", "Santos"), ("Diego", "Murillo"), ("Natalia", "Vélez"),
        ("Hugo", "Quijije"), ("Alicia", "Pico"), ("Tomás", "Salazar"),
        ("Clara", "Macías"), ("Felipe", "Rivera"), ("Julia", "García"),
        ("Nicolás", "Rosado"), ("Ana", "Zambrano"), ("Bruno", "Vargas"),
        ("Irene", "Castro"), ("Lucas", "Ortiz"), ("Sara", "Ramos"),
    )

    def generar(self, profesores, estudiantes):
        """Retorna dos listas de nuevas personas; repetir no duplica cédulas.

        Se reutilizan las cédulas ficticias de la versión anterior para no
        duplicar personas si ya se había cargado aquella demostración.
        """
        ocupadas = {p.cedula for p in (*profesores, *estudiantes)}
        id_p = max((p.id_profesor for p in profesores), default=0)
        id_e = max((e.id_estudiante for e in estudiantes), default=0)
        nuevos_p, nuevos_e = [], []
        for i, (nombre, apellido, especialidad) in enumerate(self.DOCENTES, 1):
            cedula = f"130000{i:04d}"
            if cedula in ocupadas:
                continue
            id_p += 1
            nuevos_p.append(Profesor(id_p, cedula, nombre, apellido, especialidad))
            ocupadas.add(cedula)
        for i, (nombre, apellido) in enumerate(self.ESTUDIANTES, 1):
            cedula = f"099{i:07d}"
            if cedula in ocupadas:
                continue
            id_e += 1
            nuevos_e.append(Estudiante(id_e, cedula, nombre, apellido))
            ocupadas.add(cedula)
        return nuevos_p, nuevos_e

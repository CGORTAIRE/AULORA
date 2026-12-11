"""Prueba integral ejecutable del sistema AULORA.

Ejecutar desde la raíz del proyecto:
    python main.py

Este archivo demuestra los modelos, reglas de negocio, generación automática,
validaciones, edición, liberación y patrones estudiados en las unidades 1-3.
La interfaz gráfica se ejecuta por separado con: python interfaz.py
"""

from modelos import (
    Aula,
    Carrera,
    Estudiante,
    GrupoAcademico,
    Horario,
    Materia,
    Persona,
    Profesor,
)
from servicios import (
    FabricaHorarios,
    PoliticaAsignacion,
    SistemaAulora,
)


class PoliticaRechazaTodo(PoliticaAsignacion):
    """Estrategia alternativa para demostrar inyección de dependencias."""

    def es_valida(self, horario, profesor, aula):
        return False


class PruebaAulora:
    """Ejecuta escenarios de integración y cuenta sus comprobaciones."""

    def __init__(self):
        self.total = 0
        self.aprobadas = 0

    def comprobar(self, descripcion, condicion):
        self.total += 1
        if condicion:
            self.aprobadas += 1
            print(f"[OK] {descripcion}")
        else:
            print(f"[ERROR] {descripcion}")
        return bool(condicion)

    def finalizar(self):
        print("\n" + "=" * 62)
        print(f"RESULTADO: {self.aprobadas}/{self.total} comprobaciones aprobadas")
        if self.aprobadas == self.total:
            print("AULORA SUPERÓ TODAS LAS PRUEBAS DE INTEGRACIÓN.")
        else:
            print("AULORA TIENE PRUEBAS PENDIENTES. Revise los errores anteriores.")
        print("=" * 62)
        return self.aprobadas == self.total


def registrar_disponibilidad_completa(profesor):
    """Registra disponibilidad de lunes a sábado para los escenarios de prueba."""
    for dia in ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"):
        profesor.agregar_disponibilidad(dia, "07:00", "18:00")


def main():
    prueba = PruebaAulora()
    sistema = SistemaAulora()
    fabrica = FabricaHorarios()

    print("=" * 62)
    print("AULORA | PRUEBA INTEGRAL DEL SISTEMA")
    print("POO · Herencia y polimorfismo · SOLID · Patrones de diseño")
    print("=" * 62)

    # ---------------------------------------------------------
    # 1. MODELOS, RELACIONES, ENCAPSULAMIENTO Y POLIMORFISMO
    # ---------------------------------------------------------
    print("\n1. MODELOS Y PROGRAMACIÓN ORIENTADA A OBJETOS")

    carrera = Carrera(
        1, "TI", "Tecnologías de la Información",
        "Ciencias de la Vida y Tecnologías"
    )

    poo = Materia(
        1, "POO", "Programación Orientada a Objetos",
        3, 1, horas_semanales=2
    )
    bd = Materia(
        2, "BD", "Base de Datos",
        3, 1, horas_semanales=2
    )
    laboratorio = Materia(
        3, "LAB", "Prácticas de laboratorio",
        2, 1, tipo_aula="Laboratorio", horas_semanales=1
    )

    for materia in (poo, bd, laboratorio):
        carrera.agregar_materia(materia)

    docente_poo = Profesor(
        1, "1300000001", "Jharol", "Ormaza", "Programación"
    )
    docente_bd = Profesor(
        2, "1300000002", "Ana", "Pérez", "Bases de datos"
    )
    docente_lab = Profesor(
        3, "1300000003", "Luis", "Mora", "Laboratorio"
    )

    for docente in (docente_poo, docente_bd, docente_lab):
        registrar_disponibilidad_completa(docente)

    poo.asignar_profesor(docente_poo)
    bd.asignar_profesor(docente_bd)
    laboratorio.asignar_profesor(docente_lab)

    aula_teoria = Aula(1, "A-101", "Aula 101", 35, "Teoría")
    aula_laboratorio = Aula(2, "LAB-01", "Laboratorio 1", 25, "Laboratorio")
    aula_pequena = Aula(3, "A-103", "Aula pequeña", 2, "Teoría")

    estudiantes = [
        Estudiante(1, "1300000011", "Carlos", "Gortaire", 1),
        Estudiante(2, "1300000012", "María", "López", 1),
        Estudiante(3, "1300000013", "Pedro", "Vera", 1),
    ]
    for estudiante in estudiantes:
        estudiante.asignar_carrera(carrera)

    personas: list[Persona] = [docente_poo, docente_bd, estudiantes[0]]
    for persona in personas:
        persona.registrar()

    prueba.comprobar(
        "Herencia: Profesor y Estudiante derivan de Persona",
        all(isinstance(persona, Persona) for persona in personas)
    )
    prueba.comprobar(
        "Polimorfismo: las clases concretas implementan registrar()",
        all(callable(persona.registrar) for persona in personas)
    )
    prueba.comprobar(
        "Encapsulamiento: la capacidad se consulta mediante propiedad",
        aula_teoria.capacidad == 35 and not hasattr(aula_teoria, "__capacidad")
    )
    prueba.comprobar(
        "Relación Carrera-Materia: las tres materias están vinculadas",
        len(carrera.consultar_materias()) == 3
    )

    # ---------------------------------------------------------
    # 2. FACTORY, FACADE Y ASIGNACIÓN MANUAL
    # ---------------------------------------------------------
    print("\n2. FACTORY, FACADE Y VALIDACIÓN DE HORARIOS")

    grupo = GrupoAcademico(carrera, 1, "A", estudiantes, [poo, bd, laboratorio])
    prueba.comprobar(
        "Grupo académico: paralelo A y jornada Matutina",
        grupo.paralelo == "A" and grupo.jornada == "Matutina"
    )

    horario_fabrica = fabrica.crear(1, "Viernes", "14:00", "15:00")
    prueba.comprobar(
        "Factory: crea correctamente un objeto Horario",
        isinstance(horario_fabrica, Horario) and horario_fabrica.estado == "Libre"
    )

    horario_manual = fabrica.crear(2, "Viernes", "08:00", "09:00")
    asignacion_manual = sistema.asignar_horario(
        horario_manual, laboratorio, docente_lab, aula_laboratorio
    )
    prueba.comprobar(
        "Facade: asigna una clase en un laboratorio compatible",
        asignacion_manual and horario_manual.estado == "Asignado"
    )

    # Debe rechazarse: el docente ya está ocupado en el mismo intervalo.
    materia_conflicto_docente = Materia(
        4, "CON-DOC", "Conflicto docente", 2, 1, horas_semanales=1
    )
    materia_conflicto_docente.asignar_profesor(docente_lab)
    horario_conflicto_docente = fabrica.crear(
        3, "Viernes", "08:30", "09:30"
    )
    prueba.comprobar(
        "Rechaza cruce de horario del docente",
        not sistema.asignar_horario(
            horario_conflicto_docente, materia_conflicto_docente,
            docente_lab, aula_teoria
        )
        and horario_conflicto_docente.estado == "Libre"
    )

    docente_aula = Profesor(
        10, "1300000010", "Rosa", "Díaz", "Laboratorio"
    )
    docente_aula.agregar_disponibilidad("Viernes", "08:00", "10:00")
    materia_conflicto_aula = Materia(
        10, "CON-AULA", "Conflicto de aula", 2, 1,
        tipo_aula="Laboratorio", horas_semanales=1
    )
    materia_conflicto_aula.asignar_profesor(docente_aula)
    horario_conflicto_aula = fabrica.crear(
        31, "Viernes", "08:30", "09:30"
    )
    prueba.comprobar(
        "Rechaza cruce de horario del aula",
        not sistema.asignar_horario(
            horario_conflicto_aula, materia_conflicto_aula,
            docente_aula, aula_laboratorio
        )
        and horario_conflicto_aula.estado == "Libre"
    )

    # Debe rechazarse: el aula de teoría no cumple el tipo solicitado.
    horario_tipo = fabrica.crear(4, "Viernes", "10:00", "11:00")
    prueba.comprobar(
        "Rechaza aula de tipo incorrecto",
        not sistema.asignar_horario(
            horario_tipo, laboratorio, docente_lab, aula_teoria
        )
    )

    # ---------------------------------------------------------
    # 3. GENERACIÓN AUTOMÁTICA DE UN PARALELO
    # ---------------------------------------------------------
    print("\n3. GENERACIÓN AUTOMÁTICA DEL PARALELO COMPLETO")

    franjas_grupo = [
        fabrica.crear(10, "Lunes", "08:00", "09:00"),
        fabrica.crear(11, "Lunes", "09:00", "10:00"),
        fabrica.crear(12, "Martes", "08:00", "09:00"),
        fabrica.crear(13, "Martes", "09:00", "10:00"),
        fabrica.crear(14, "Miércoles", "08:00", "09:00"),
        fabrica.crear(15, "Miércoles", "09:00", "10:00"),
        fabrica.crear(16, "Jueves", "08:00", "09:00"),
        fabrica.crear(17, "Jueves", "09:00", "10:00"),
    ]

    resultado_grupo = sistema.generar_horario_grupo(
        grupo, franjas_grupo, [aula_teoria, aula_laboratorio]
    )

    prueba.comprobar(
        "Generación grupal: no deja materias pendientes",
        len(resultado_grupo["pendientes"]) == 0
    )
    prueba.comprobar(
        "Generación grupal: matricula a los tres estudiantes en POO y BD",
        all(poo in e.materias and bd in e.materias for e in estudiantes)
    )
    prueba.comprobar(
        "Generación grupal: completa las horas semanales de POO y BD",
        poo.horas_programadas == 2 and bd.horas_programadas == 2
    )
    prueba.comprobar(
        "Generación grupal: los tres estudiantes comparten el horario",
        all(
            len(e.consultar_horario()) == len(estudiantes[0].consultar_horario())
            for e in estudiantes
        )
    )

    print("\nHorario generado para el paralelo:")
    for horario in sorted(
        grupo.horarios,
        key=lambda h: (h.dia_semana, h.hora_inicio)
    ):
        print("  ", horario)

    # ---------------------------------------------------------
    # 4. REGRESIÓN: MATERIA AGREGADA DESPUÉS DE CREAR EL PARALELO
    # ---------------------------------------------------------
    print("\n4. MATERIA NUEVA Y SINCRONIZACIÓN DEL PARALELO")

    docente_mecatronica = Profesor(
        11, "1300000011", "Elena", "Vera", "Mecatrónica"
    )
    registrar_disponibilidad_completa(docente_mecatronica)
    mecatronica = Materia(
        20, "MEC-101", "Mecatrónica", 3, 1,
        horas_semanales=1
    )
    mecatronica.asignar_profesor(docente_mecatronica)
    carrera.agregar_materia(mecatronica)
    grupo.agregar_materia(mecatronica)
    franjas_mecatronica = [
        fabrica.crear(60, "Viernes", "09:00", "10:00"),
        fabrica.crear(61, "Sábado", "09:00", "10:00"),
    ]
    resultado_mecatronica = sistema.generar_horario_grupo(
        grupo, franjas_mecatronica, [aula_teoria, aula_laboratorio]
    )
    prueba.comprobar(
        "Materia nueva: Mecatrónica entra al grupo creado previamente",
        mecatronica in grupo.materias
    )
    prueba.comprobar(
        "Materia nueva: el generador asigna Mecatrónica automáticamente",
        any(m.codigo == "MEC-101" for m, _, _ in resultado_mecatronica["asignados"])
        and not any(m is mecatronica for m, _ in resultado_mecatronica["pendientes"])
    )
    prueba.comprobar(
        "Materia nueva: los estudiantes del paralelo quedan matriculados",
        all(mecatronica in e.materias for e in estudiantes)
    )
    prueba.comprobar(
        "Materia nueva: completa sus horas semanales",
        mecatronica.horas_programadas == 1
    )

    # ---------------------------------------------------------
    # 5. CONFLICTO INDIVIDUAL Y CAPACIDAD DEL AULA
    # ---------------------------------------------------------
    print("\n5. MATRÍCULA, CRUCES INDIVIDUALES Y CAPACIDAD")

    materia_choque = Materia(
        5, "CHOQUE", "Materia con cruce", 2, 1, horas_semanales=1
    )
    carrera.agregar_materia(materia_choque)
    docente_choque = Profesor(
        12, "1300000012", "Marco", "Díaz", "General"
    )
    registrar_disponibilidad_completa(docente_choque)
    materia_choque.asignar_profesor(docente_choque)
    aula_choque = Aula(4, "A-104", "Aula de prueba de conflictos", 35, "Teoría")
    horario_choque = fabrica.crear(20, "Lunes", "08:00", "09:00")
    choque_asignado = sistema.asignar_horario(
        horario_choque, materia_choque, docente_choque, aula_choque
    )
    prueba.comprobar(
        "El servicio puede programar una clase independiente",
        choque_asignado
    )
    prueba.comprobar(
        "Rechaza matrícula individual cuando se cruza con otra materia",
        not estudiantes[0].asignar_materia(materia_choque)
    )

    materia_cupo = Materia(
        6, "CUPO", "Materia con cupo limitado", 2, 1, horas_semanales=1
    )
    materia_cupo.asignar_profesor(docente_lab)
    horario_cupo = fabrica.crear(21, "Viernes", "11:00", "12:00")
    prueba.comprobar(
        "Permite programar una clase en un aula pequeña disponible",
        sistema.asignar_horario(
            horario_cupo, materia_cupo, docente_lab, aula_pequena
        )
    )

    estudiantes_cupo = [
        Estudiante(10 + i, f"13000001{20 + i}", "Alumno", str(i), 1)
        for i in range(3)
    ]
    for alumno in estudiantes_cupo:
        alumno.asignar_carrera(carrera)
    carrera.agregar_materia(materia_cupo)

    primera = estudiantes_cupo[0].asignar_materia(materia_cupo)
    segunda = estudiantes_cupo[1].asignar_materia(materia_cupo)
    tercera = estudiantes_cupo[2].asignar_materia(materia_cupo)
    prueba.comprobar(
        "Capacidad: admite dos estudiantes en el aula de capacidad 2",
        primera and segunda
    )
    prueba.comprobar(
        "Capacidad: rechaza al tercer estudiante",
        not tercera
    )

    # ---------------------------------------------------------
    # 6. STRATEGY E INYECCIÓN DE DEPENDENCIAS
    # ---------------------------------------------------------
    print("\n6. STRATEGY E INYECCIÓN DE DEPENDENCIAS")

    sistema_restrictivo = SistemaAulora(PoliticaRechazaTodo())
    materia_estrategia = Materia(
        7, "ESTRATEGIA", "Prueba de estrategia", 2, 1,
        horas_semanales=1
    )
    materia_estrategia.asignar_profesor(docente_poo)
    horario_estrategia = fabrica.crear(30, "Sábado", "14:00", "15:00")
    prueba.comprobar(
        "Strategy: la política alternativa puede rechazar una asignación",
        not sistema_restrictivo.asignar_horario(
            horario_estrategia, materia_estrategia,
            docente_poo, aula_teoria
        )
        and horario_estrategia.estado == "Libre"
    )

    # ---------------------------------------------------------
    # 7. EDICIÓN TRANSACCIONAL Y RESTAURACIÓN
    # ---------------------------------------------------------
    print("\n7. EDICIÓN Y CONTROL DE CAMBIOS")

    clase_poo = poo.horarios[0]
    edicion_correcta = sistema.editar_horario(
        clase_poo, clase_poo.dia_semana, "12:00", "13:00",
        docente_poo, clase_poo.aula
    )
    prueba.comprobar(
        "Edición: permite mover una clase a una franja disponible",
        edicion_correcta and clase_poo.hora_inicio == "12:00"
    )

    docente_sin_tiempo = Profesor(
        9, "1300000099", "Eva", "Ruiz", "Programación"
    )
    docente_sin_tiempo.agregar_disponibilidad(
        "Lunes", "07:00", "08:00"
    )
    clase_original = poo.horarios[-1]
    docente_original = poo.profesor
    hora_original = (
        clase_original.dia_semana,
        clase_original.hora_inicio,
        clase_original.hora_fin
    )
    edicion_rechazada = sistema.editar_horario(
        clase_original, *hora_original,
        docente_sin_tiempo, clase_original.aula
    )
    prueba.comprobar(
        "Edición: rechaza un docente no disponible y restaura el horario",
        not edicion_rechazada
        and poo.profesor is docente_original
        and clase_original.profesor is docente_original
        and (
            clase_original.dia_semana,
            clase_original.hora_inicio,
            clase_original.hora_fin
        ) == hora_original
    )

    # ---------------------------------------------------------
    # 8. HISTORIAL ACADÉMICO Y MATERIA DE ARRASTRE
    # ---------------------------------------------------------
    print("\n8. HISTORIAL ACADÉMICO Y ARRASTRE")

    materia_anterior = Materia(
        8, "MAT-I", "Matemática I", 3, 1, horas_semanales=1
    )
    carrera.agregar_materia(materia_anterior)
    materia_anterior.asignar_profesor(docente_bd)

    estudiante_arrastre = Estudiante(
        30, "1300000030", "Sofía", "Vera", 2
    )
    estudiante_arrastre.asignar_carrera(carrera)

    horario_arrastre = fabrica.crear(
        40, "Sábado", "15:00", "16:00"
    )
    asignacion_arrastre = sistema.asignar_horario(
        horario_arrastre, materia_anterior, docente_bd, aula_teoria
    )
    estudiante_arrastre.registrar_resultado_academico(
        materia_anterior, "Reprobada", 4.5
    )
    arrastre_correcto = estudiante_arrastre.asignar_materia_arrastre(
        materia_anterior
    ) if asignacion_arrastre else False

    prueba.comprobar(
        "Historial: registra una materia reprobada de un nivel anterior",
        estudiante_arrastre.historial_academico.get(
            materia_anterior.codigo, {}
        ).get("resultado") == "Reprobada"
    )
    prueba.comprobar(
        "Arrastre: permite matricular la materia reprobada con horario",
        arrastre_correcto
        and materia_anterior in estudiante_arrastre.materias_arrastre
    )

    # ---------------------------------------------------------
    # 9. LIBERACIÓN Y RECHAZO DE DATOS INCOMPLETOS
    # ---------------------------------------------------------
    print("\n9. LIBERACIÓN Y VALIDACIONES FINALES")

    liberacion = sistema.liberar_horario(horario_manual)
    prueba.comprobar(
        "Liberación: deja libre la franja y desocupa docente y aula",
        liberacion
        and horario_manual.estado == "Libre"
        and horario_manual not in docente_lab.horarios_asignados
        and horario_manual not in aula_laboratorio.horarios_ocupados
    )

    materia_sin_horas = Materia(
        9, "SIN-HORAS", "Materia sin horas configuradas", 2, 1
    )
    materia_sin_horas.asignar_profesor(docente_poo)
    estudiante_sin_horas = Estudiante(
        40, "1300000040", "Andrés", "Mora", 1
    )
    estudiante_sin_horas.asignar_carrera(carrera)
    carrera.agregar_materia(materia_sin_horas)
    resultado_sin_horas = sistema.generar_horario_estudiante(
        estudiante_sin_horas,
        [materia_sin_horas],
        [fabrica.crear(50, "Sábado", "16:00", "17:00")],
        [aula_teoria]
    )
    prueba.comprobar(
        "Generación: no inventa horas semanales si no están configuradas",
        len(resultado_sin_horas["pendientes"]) == 1
        and not estudiante_sin_horas.materias
    )

    prueba.comprobar(
        "Validación: rechaza horas con formato incorrecto",
        _rechaza_horario_invalido()
    )

    # Resumen final.
    return prueba.finalizar()


def _rechaza_horario_invalido():
    try:
        Horario(999, "Lunes", "8:00", "10:00")
    except ValueError:
        return True
    return False


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)

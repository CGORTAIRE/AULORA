"""Interfaz gráfica de administración para AULORA.

Ejecutar desde la raíz del proyecto: python interfaz.py
La aplicación administra datos en memoria y guarda el estado local en data/aulora_v2.pkl.
El panel de cambios muestra el archivo y las líneas de código responsables de cada operación;
no modifica automáticamente el código fuente del programa.
"""
from __future__ import annotations

import inspect
import pickle
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from modelos import Aula, Carrera, Estudiante, Horario, Materia, Profesor, GrupoAcademico
from modelos.horario import DIAS
from servicios import FabricaHorarios, SistemaAulora

BASE = Path(__file__).resolve().parent
DATA = BASE / "data" / "aulora_v2.pkl"

CAMPOS = {
    "Carreras": ("id_carrera", "codigo", "nombre", "facultad"),
    "Materias": ("id_materia", "codigo", "nombre", "creditos", "horas_semanales", "nivel", "tipo_aula"),
    "Profesores": ("id_profesor", "cedula", "nombre", "apellido", "especialidad"),
    "Aulas": ("id_aula", "codigo", "nombre", "capacidad", "tipo"),
    "Estudiantes": ("id_estudiante", "cedula", "nombre", "apellido", "nivel"),
    "Horarios": ("id_horario", "dia_semana", "hora_inicio", "hora_fin"),
}
CLASES = {
    "Carreras": Carrera, "Materias": Materia, "Profesores": Profesor,
    "Aulas": Aula, "Estudiantes": Estudiante,
}
METODOS = {
    "Carreras": "actualizar", "Materias": "actualizar",
    "Profesores": "actualizar", "Aulas": "actualizar",
    "Estudiantes": "actualizar", "Horarios": "actualizar",
}


# Horas que abarca cada jornada.
JORNADAS = {
    "Matutina": ("07:00", "12:00"),
    "Vespertina": ("13:00", "18:00"),
    "Nocturna": ("18:00", "22:00"),
}


class AuloraApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("AULORA | Administración académica")
        self.geometry("1180x760")
        self.minsize(980, 640)
        self.configure(bg="#f3f6fb")

        self.carreras, self.materias = [], []
        self.profesores, self.aulas, self.estudiantes, self.horarios = [], [], [], []
        self.grupos = []
        self.historial = []
        self.fabrica = FabricaHorarios()
        self.sistema = SistemaAulora()

        self._cargar()
        self._estilos()
        self._construir()
        self._refrescar_todo()

    def _estilos(self):
        """Tema visual uniforme: tipografía, tablas, campos y pestañas."""
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#f4f7fb")
        style.configure("TLabel", background="#f4f7fb", foreground="#26364a",
                        font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 23, "bold"),
                        foreground="#142b4a")
        style.configure("Sub.TLabel", font=("Segoe UI", 10), foreground="#667085")
        style.configure("TButton", font=("Segoe UI", 9, "bold"),
                        padding=(12, 8), background="#e8eef6",
                        foreground="#15345b", borderwidth=0)
        style.map("TButton", background=[("active", "#d9e5f2")])
        style.configure("Treeview", rowheight=34, font=("Segoe UI", 9),
                        background="white", fieldbackground="white",
                        foreground="#26364a", borderwidth=0)
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"),
                        background="#e9eff6", foreground="#15345b",
                        padding=(8, 10), relief="flat")
        style.map("Treeview", background=[("selected", "#d8e8f8")],
                  foreground=[("selected", "#15345b")])
        style.configure("TNotebook", background="#f4f7fb", borderwidth=0)
        style.configure("TNotebook.Tab", padding=(16, 10),
                        font=("Segoe UI", 9, "bold"))
        style.map("TNotebook.Tab",
                  background=[("selected", "white"), ("!selected", "#e8eef6")],
                  foreground=[("selected", "#15345b"), ("!selected", "#667085")])
        style.configure("TEntry", padding=7, fieldbackground="white")
        style.configure("TCombobox", padding=7, fieldbackground="white")

    def _cargar(self):
        if DATA.exists():
            try:
                with DATA.open("rb") as archivo:
                    datos = pickle.load(archivo)
                for nombre in ("carreras", "materias", "profesores", "aulas",
                               "estudiantes", "horarios", "historial", "grupos"):
                    setattr(self, nombre, datos.get(nombre, []))
                self._sincronizar_horarios()
                # Migración compatible: si solo hay una carrera registrada,
                # las materias globales existentes pertenecen inequívocamente
                # a su malla. También actualiza los paralelos ya guardados.
                if len(self.carreras) == 1:
                    carrera_unica = self.carreras[0]
                    for materia in self.materias:
                        carrera_unica.agregar_materia(materia)
                        self._sincronizar_materia_en_grupos(materia)
            except Exception:
                messagebox.showwarning("Datos", "No se pudieron cargar los datos guardados. Se iniciará vacío.")

    def _guardar(self):
        DATA.parent.mkdir(parents=True, exist_ok=True)
        datos = {n: getattr(self, n) for n in (
            "carreras", "materias", "profesores", "aulas",
            "estudiantes", "horarios", "historial", "grupos")}
        with DATA.open("wb") as archivo:
            pickle.dump(datos, archivo)

    def _sincronizar_horarios(self):
        """Incluye en la pestaña Horarios las clases creadas para los paralelos."""
        for grupo in self.grupos:
            for horario in grupo.horarios:
                if horario not in self.horarios:
                    self.horarios.append(horario)

    def _franjas_base(self):
        """Una sola franja por cada combinación de día y horas."""
        unicas = {}
        for h in self.horarios:
            unicas.setdefault((h.dia_semana, h.hora_inicio, h.hora_fin), h)
        return list(unicas.values())

    def _franjas_de_jornada(self, jornada):
        """Crea franjas libres, con identificador nuevo, dentro de una jornada."""
        inicio, fin = JORNADAS[jornada]
        siguiente = max((h.id_horario for h in self.horarios), default=0)
        franjas = []
        for base in self._franjas_base():
            if inicio <= base.hora_inicio and base.hora_fin <= fin:
                siguiente += 1
                franjas.append(self.fabrica.crear(
                    siguiente, base.dia_semana, base.hora_inicio, base.hora_fin))
        return franjas

    def _construir(self):
        """Construye la navegación lateral y las vistas principales."""
        principal = tk.Frame(self, bg="#f4f7fb")
        principal.pack(fill="both", expand=True)

        lateral = tk.Frame(principal, bg="#142b4a", width=220)
        lateral.pack(side="left", fill="y")
        lateral.pack_propagate(False)

        tk.Label(
            lateral, text="AULORA", bg="#142b4a", fg="white",
            font=("Segoe UI", 21, "bold")
        ).pack(anchor="w", padx=22, pady=(25, 2))
        tk.Label(
            lateral, text="GESTIÓN ACADÉMICA", bg="#142b4a", fg="#a9bfd9",
            font=("Segoe UI", 8, "bold")
        ).pack(anchor="w", padx=24, pady=(0, 24))

        area_trabajo = tk.Frame(principal, bg="#eef2f7")
        area_trabajo.pack(side="right", fill="both", expand=True)

        barra_superior = tk.Frame(area_trabajo, bg="white", height=66,
                                  highlightbackground="#e1e7ef", highlightthickness=1)
        barra_superior.pack(fill="x")
        barra_superior.pack_propagate(False)
        tk.Label(
            barra_superior, text="PLATAFORMA ACADÉMICA",
            bg="white", fg="#17365d", font=("Segoe UI", 10, "bold")
        ).pack(side="left", padx=26)
        tk.Label(
            barra_superior, text="Gestión de grupos · Docentes · Horarios",
            bg="white", fg="#7b8798", font=("Segoe UI", 9)
        ).pack(side="left", padx=12)
        tk.Label(
            barra_superior, text="ULEAM  /  AULORA",
            bg="white", fg="#53657d", font=("Segoe UI", 9, "bold")
        ).pack(side="right", padx=26)

        self.contenido = tk.Frame(area_trabajo, bg="#eef2f7")
        self.contenido.pack(fill="both", expand=True, padx=14, pady=14)

        self.paginas = {}
        self.vistas = {}
        nombres = ["Inicio", "Registros", *CAMPOS.keys(), "Asignaciones", "Historial"]
        menu_principal = ["Inicio", "Registros", "Asignaciones", "Historial"]
        for nombre in nombres:
            pagina = tk.Frame(self.contenido, bg="#f4f7fb")
            self.paginas[nombre] = pagina

        self.botones_menu = {}
        iconos = {"Inicio": "⌂", "Registros": "▦",
                  "Asignaciones": "▤", "Historial": "◷"}
        tk.Label(lateral, text="ESPACIO DE TRABAJO", bg="#142b4a",
                 fg="#829bb8", font=("Segoe UI", 8, "bold")
                 ).pack(anchor="w", padx=20, pady=(18, 8))
        for nombre in menu_principal:
            boton = tk.Button(
                lateral, text=f"  {iconos.get(nombre, '•')}    {nombre}",
                command=lambda n=nombre: self._mostrar_pagina(n),
                anchor="w", relief="flat", bd=0,
                bg="#142b4a", fg="#dce7f4", activebackground="#24466e",
                activeforeground="white", font=("Segoe UI", 10, "bold"),
                padx=14, pady=13, cursor="hand2"
            )
            boton.pack(fill="x", padx=10, pady=3)
            self.botones_menu[nombre] = boton

        pie = tk.Label(
            lateral, text="ULEAM · AULORA", bg="#142b4a", fg="#a9bfd9",
            font=("Segoe UI", 8)
        )
        pie.pack(side="bottom", pady=18)

        self._crear_inicio()
        self._crear_registros()
        for nombre in CAMPOS:
            self.vistas[nombre] = self._crear_pestana(nombre)
        self._crear_relaciones()
        self._crear_historial()
        self._mostrar_pagina("Inicio")

    def _mostrar_pagina(self, nombre):
        for pagina in self.paginas.values():
            pagina.pack_forget()
        self.paginas[nombre].pack(fill="both", expand=True)
        for clave, boton in getattr(self, "botones_menu", {}).items():
            activo = clave == nombre
            boton.configure(
                bg="#24466e" if activo else "#142b4a",
                fg="white" if activo else "#dce7f4"
            )

    def _ir_a_asignaciones(self, indice=0):
        """Abre Asignaciones directamente en la etapa solicitada."""
        self._mostrar_pagina("Asignaciones")
        notebook = getattr(self, "notebook_asignaciones", None)
        if notebook is not None:
            notebook.select(max(0, min(indice, len(notebook.tabs()) - 1)))

    def _encabezado_pagina(self, parent, titulo, descripcion):
        tk.Label(
            parent, text=titulo, bg="#f4f7fb", fg="#15345b",
            font=("Segoe UI", 20, "bold")
        ).pack(anchor="w", padx=24, pady=(22, 2))
        tk.Label(
            parent, text=descripcion, bg="#f4f7fb", fg="#667085",
            font=("Segoe UI", 10)
        ).pack(anchor="w", padx=25, pady=(0, 16))

    def _crear_inicio(self):
        """Dashboard principal con indicadores, accesos y flujo académico."""
        pagina = self.paginas["Inicio"]
        pagina.configure(bg="#eef2f7")

        canvas = tk.Canvas(pagina, bg="#eef2f7", highlightthickness=0, borderwidth=0)
        barra = ttk.Scrollbar(pagina, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        frame = tk.Frame(canvas, bg="#eef2f7")
        ventana_canvas = canvas.create_window((0, 0), window=frame, anchor="nw")

        def ajustar_region(_evento=None):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def ajustar_ancho(evento):
            canvas.itemconfigure(ventana_canvas, width=evento.width)

        def rueda(evento):
            canvas.yview_scroll(int(-1 * (evento.delta / 120)), "units")

        frame.bind("<Configure>", ajustar_region)
        canvas.bind("<Configure>", ajustar_ancho)
        canvas.bind("<Enter>", lambda _e: canvas.bind_all("<MouseWheel>", rueda))
        canvas.bind("<Leave>", lambda _e: canvas.unbind_all("<MouseWheel>"))

        encabezado = tk.Frame(frame, bg="#eef2f7")
        encabezado.pack(fill="x", padx=22, pady=(16, 18))
        tk.Label(
            encabezado, text="Panel de control",
            bg="#eef2f7", fg="#142b4a", font=("Segoe UI", 24, "bold")
        ).pack(anchor="w")
        tk.Label(
            encabezado,
            text="Administra la información académica y construye horarios por semestre y paralelo.",
            bg="#eef2f7", fg="#68778b", font=("Segoe UI", 10)
        ).pack(anchor="w", pady=(4, 0))

        hero = tk.Frame(frame, bg="#17365d", padx=24, pady=22)
        hero.pack(fill="x", padx=22, pady=(0, 16))
        hero_texto = tk.Frame(hero, bg="#17365d")
        hero_texto.pack(side="left", fill="x", expand=True)
        tk.Label(
            hero_texto, text="ORGANIZACIÓN ACADÉMICA",
            bg="#17365d", fg="#a9c7e8", font=("Segoe UI", 8, "bold")
        ).pack(anchor="w")
        tk.Label(
            hero_texto, text="Tu universidad, organizada.",
            bg="#17365d", fg="white", font=("Segoe UI", 19, "bold")
        ).pack(anchor="w", pady=(5, 3))
        tk.Label(
            hero_texto,
            text="Prepara docentes y materias, genera horarios sin cruces y consulta cada paralelo.",
            bg="#17365d", fg="#d9e5f2", font=("Segoe UI", 9),
            wraplength=620, justify="left"
        ).pack(anchor="w")
        tk.Button(
            hero, text="ABRIR ASIGNACIONES  →",
            command=lambda: self._ir_a_asignaciones(0),
            bg="#ffffff", fg="#17365d", activebackground="#e5edf6",
            relief="flat", bd=0, padx=16, pady=11,
            font=("Segoe UI", 9, "bold"), cursor="hand2"
        ).pack(side="right", padx=(14, 0), pady=10)

        tk.Label(
            frame, text="RESUMEN DEL SISTEMA",
            bg="#eef2f7", fg="#53657d", font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", padx=24, pady=(2, 8))

        indicadores = tk.Frame(frame, bg="#eef2f7")
        indicadores.pack(fill="x", padx=18)
        self.indicadores = {}
        metricas = (
            ("estudiantes", "Estudiantes", "#2864a5"),
            ("profesores", "Docentes", "#26836a"),
            ("materias", "Materias", "#7954a6"),
            ("aulas", "Aulas", "#b7791f"),
            ("horarios_libres", "Franjas libres", "#64748b"),
            ("horarios_asignados", "Clases asignadas", "#0f766e"),
        )
        for indice, (clave, titulo, acento) in enumerate(metricas):
            tarjeta = tk.Frame(
                indicadores, bg="white", padx=15, pady=13,
                highlightbackground="#dce3ec", highlightthickness=1
            )
            tarjeta.grid(row=indice // 3, column=indice % 3, sticky="nsew",
                         padx=5, pady=5)
            indicadores.columnconfigure(indice % 3, weight=1)
            tk.Frame(tarjeta, bg=acento, width=4).pack(side="left", fill="y", padx=(0, 12))
            datos = tk.Frame(tarjeta, bg="white")
            datos.pack(side="left", fill="x", expand=True)
            tk.Label(
                datos, text=titulo.upper(), bg="white", fg="#8290a3",
                font=("Segoe UI", 8, "bold")
            ).pack(anchor="w")
            valor = tk.Label(
                datos, text="0", bg="white", fg="#142b4a",
                font=("Segoe UI", 22, "bold")
            )
            valor.pack(anchor="w", pady=(2, 0))
            self.indicadores[clave] = valor

        seccion = tk.Frame(frame, bg="#eef2f7")
        seccion.pack(fill="x", padx=22, pady=(22, 8))
        tk.Label(
            seccion, text="ACCESOS PRINCIPALES",
            bg="#eef2f7", fg="#53657d", font=("Segoe UI", 9, "bold")
        ).pack(anchor="w")

        accesos = tk.Frame(frame, bg="#eef2f7")
        accesos.pack(fill="x", padx=18)
        opciones = (
            ("01", "Registros", "Carreras, materias, docentes, aulas y estudiantes.",
             lambda: self._mostrar_pagina("Registros"), "#eaf1fb", "#245b91"),
            ("02", "Preparar", "Vincula materias con docentes y registra disponibilidad.",
             lambda: self._ir_a_asignaciones(0), "#eaf6f1", "#247451"),
            ("03", "Generar", "Construye horarios comunes por semestre y paralelo.",
             lambda: self._ir_a_asignaciones(1), "#f2edfa", "#70509b"),
            ("04", "Consultar", "Visualiza la semana completa de cada paralelo.",
             lambda: self._ir_a_asignaciones(2), "#fff4e8", "#a66519"),
        )
        for indice, (numero, titulo, descripcion, accion, fondo, color) in enumerate(opciones):
            tarjeta = tk.Frame(
                accesos, bg="white", padx=16, pady=15,
                highlightbackground="#dce3ec", highlightthickness=1
            )
            tarjeta.grid(row=indice // 2, column=indice % 2, sticky="nsew",
                         padx=5, pady=5)
            accesos.columnconfigure(indice % 2, weight=1)
            tk.Label(
                tarjeta, text=numero, bg=fondo, fg=color,
                font=("Segoe UI", 10, "bold"), padx=9, pady=5
            ).pack(anchor="w")
            tk.Label(
                tarjeta, text=titulo, bg="white", fg="#1d3553",
                font=("Segoe UI", 13, "bold")
            ).pack(anchor="w", pady=(10, 3))
            tk.Label(
                tarjeta, text=descripcion, bg="white", fg="#748196",
                font=("Segoe UI", 9), wraplength=340, justify="left"
            ).pack(anchor="w")
            tk.Button(
                tarjeta, text="Abrir módulo  →", command=accion,
                bg="#f0f4f8", fg="#23486e", activebackground="#e2eaf3",
                relief="flat", bd=0, padx=12, pady=7,
                font=("Segoe UI", 9, "bold"), cursor="hand2"
            ).pack(anchor="w", pady=(12, 0))

        demo = tk.Frame(
            frame, bg="white", padx=18, pady=13,
            highlightbackground="#dce3ec", highlightthickness=1
        )
        demo.pack(fill="x", padx=22, pady=(16, 20))
        demo_texto = tk.Frame(demo, bg="white")
        demo_texto.pack(side="left", fill="x", expand=True)
        tk.Label(
            demo_texto, text="¿Quieres probar AULORA?",
            bg="white", fg="#1d3553", font=("Segoe UI", 11, "bold")
        ).pack(anchor="w")
        tk.Label(
            demo_texto,
            text="Carga una malla y datos ficticios para comprobar el generador. Reemplaza los datos actuales.",
            bg="white", fg="#748196", font=("Segoe UI", 9)
        ).pack(anchor="w", pady=(3, 0))
        tk.Button(
            demo, text="CARGAR DEMOSTRACIÓN",
            command=self._cargar_datos_demo,
            bg="#eaf1fb", fg="#245b91", activebackground="#dce7f3",
            relief="flat", padx=14, pady=9,
            font=("Segoe UI", 8, "bold"), cursor="hand2"
        ).pack(side="right", padx=(12, 0))

    def _crear_registros(self):
        """Agrupa los seis mantenimientos en tres categorías fáciles de identificar."""
        frame = self.paginas["Registros"]
        self._encabezado_pagina(
            frame, "Gestión de información",
            "Selecciona una categoría. Cada opción abre su tabla para registrar, editar o eliminar."
        )

        grupos = [
            ("INFORMACIÓN ACADÉMICA",
             "Carreras y asignaturas de cada nivel.",
             [("Carreras", "Administrar carreras"), ("Materias", "Administrar materias")]),
            ("PERSONAS",
             "Docentes y estudiantes registrados.",
             [("Profesores", "Administrar profesores"), ("Estudiantes", "Administrar estudiantes")]),
            ("ESPACIOS Y TIEMPOS",
             "Aulas disponibles y franjas horarias.",
             [("Aulas", "Administrar aulas"), ("Horarios", "Administrar franjas")]),
        ]

        for titulo, descripcion, opciones in grupos:
            tarjeta = tk.Frame(
                frame, bg="white", highlightbackground="#dce4ee",
                highlightthickness=1, padx=18, pady=14
            )
            tarjeta.pack(fill="x", padx=24, pady=7)
            tk.Label(
                tarjeta, text=titulo, bg="white", fg="#15345b",
                font=("Segoe UI", 11, "bold")
            ).pack(anchor="w")
            tk.Label(
                tarjeta, text=descripcion, bg="white", fg="#667085",
                font=("Segoe UI", 9)
            ).pack(anchor="w", pady=(2, 8))
            fila = tk.Frame(tarjeta, bg="white")
            fila.pack(fill="x")
            for destino, texto in opciones:
                tk.Button(
                    fila, text=texto,
                    command=lambda n=destino: self._mostrar_pagina(n),
                    bg="#eaf0f7", fg="#15345b", activebackground="#dce7f3",
                    relief="flat", padx=14, pady=8, cursor="hand2"
                ).pack(side="left", padx=(0, 8))

    def _refrescar_inicio(self):
        if not hasattr(self, "indicadores"):
            return
        valores = {
            "estudiantes": len(self.estudiantes),
            "profesores": len(self.profesores),
            "materias": len(self.materias),
            "aulas": len(self.aulas),
            "horarios_libres": sum(h.estado == "Libre" for h in self.horarios),
            "horarios_asignados": sum(h.estado == "Asignado" for h in self.horarios),
        }
        for clave, valor in valores.items():
            self.indicadores[clave].config(text=str(valor))

    def _crear_pestana(self, nombre):
        frame = self.paginas[nombre]
        self._encabezado_pagina(
            frame, nombre,
            f"Administración y consulta de {nombre.lower()} registrados en AULORA"
        )
        acciones = tk.Frame(frame, bg="#f4f7fb")
        acciones.pack(fill="x", padx=22, pady=(0, 10))
        tk.Button(
            acciones, text="+ Registrar",
            command=lambda n=nombre: self._formulario(n),
            bg="#1f5b91", fg="white", relief="flat",
            padx=14, pady=8, cursor="hand2"
        ).pack(side="left", padx=(0, 7))
        tk.Button(
            acciones, text="Editar",
            command=lambda n=nombre: self._editar(n),
            relief="flat", padx=14, pady=8, cursor="hand2"
        ).pack(side="left", padx=4)
        tk.Button(
            acciones, text="Eliminar",
            command=lambda n=nombre: self._eliminar(n),
            relief="flat", padx=14, pady=8, cursor="hand2"
        ).pack(side="left", padx=4)
        if nombre == "Horarios":
            tk.Button(
                acciones, text="Liberar franja",
                command=self._liberar_horario, relief="flat",
                padx=14, pady=8, cursor="hand2"
            ).pack(side="left", padx=4)

        tabla_frame = tk.Frame(frame, bg="white", padx=10, pady=10)
        tabla_frame.pack(fill="both", expand=True, padx=22, pady=(0, 20))
        columnas = CAMPOS[nombre]
        if nombre == "Horarios":
            columnas += ("estado", "materia", "profesor", "aula")
        tabla = ttk.Treeview(tabla_frame, columns=columnas,
                             show="headings", height=15)
        for campo in columnas:
            tabla.heading(campo, text=campo.replace("_", " ").title())
            tabla.column(campo, width=88 if nombre == "Horarios" else 145, anchor="center")
        if nombre == "Horarios":
            tabla.column("materia", width=230)
            tabla.column("profesor", width=140)
        scroll = ttk.Scrollbar(tabla_frame, orient="vertical", command=tabla.yview)
        tabla.configure(yscrollcommand=scroll.set)
        tabla.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        return {"tabla": tabla}

    def _coleccion(self, nombre):
        return getattr(self, nombre.lower())

    def _valores(self, nombre, objeto):
        if nombre == "Horarios":
            asignado = objeto.materia is not None
            return (objeto.id_horario, objeto.dia_semana, objeto.hora_inicio,
                    objeto.hora_fin, objeto.estado,
                    objeto.materia.nombre if asignado else "-",
                    f"{objeto.profesor.nombre} {objeto.profesor.apellido}" if asignado else "-",
                    objeto.aula.codigo if asignado else "-")
        if nombre == "Carreras":
            return (objeto.id_carrera, objeto.codigo, objeto.nombre, objeto.facultad)
        if nombre == "Materias":
            return (objeto.id_materia, objeto.codigo, objeto.nombre,
                    objeto.creditos, objeto.horas_semanales or "",
                    objeto.nivel, objeto.tipo_aula or "Cualquiera")
        if nombre == "Profesores":
            return (objeto.id_profesor, objeto.cedula, objeto.nombre, objeto.apellido, objeto.especialidad)
        if nombre == "Aulas":
            return (objeto.id_aula, objeto.codigo, objeto.nombre, objeto.capacidad, objeto.tipo)
        return (objeto.id_estudiante, objeto.cedula, objeto.nombre, objeto.apellido, objeto.nivel)

    def _refrescar(self, nombre):
        tabla = self.vistas[nombre]["tabla"]
        tabla.delete(*tabla.get_children())
        objetos = self._coleccion(nombre)
        if nombre == "Horarios":
            # Primero las clases asignadas, luego las franjas libres.
            objetos = sorted(objetos, key=lambda h: h.estado != "Asignado")
        for obj in objetos:
            tabla.insert("", "end", values=self._valores(nombre, obj))

    def _refrescar_todo(self):
        for nombre in CAMPOS:
            self._refrescar(nombre)
        self._refrescar_relaciones()
        self._refrescar_historial()
        self._refrescar_inicio()

    def _seleccion(self, nombre):
        tabla = self.vistas[nombre]["tabla"]
        seleccionado = tabla.selection()
        if not seleccionado:
            messagebox.showinfo("Seleccionar", "Primero selecciona un registro de la tabla.")
            return None
        identificador = tabla.item(seleccionado[0], "values")[0]
        return next((o for o in self._coleccion(nombre)
                     if str(self._valores(nombre, o)[0]) == str(identificador)), None)

    def _lineas(self, clase, metodo):
        funcion = getattr(clase, metodo, None)
        if funcion is None:
            funcion = clase.__init__
        try:
            codigo, inicio = inspect.getsourcelines(funcion)
            return f"Líneas {inicio}-{inicio + len(codigo) - 1}"
        except (OSError, TypeError):
            return "Líneas no disponibles"

    def _registrar_cambio(self, accion, entidad, objeto, clase, metodo, detalle):
        archivo = inspect.getsourcefile(clase) or "interfaz.py"
        ruta = Path(archivo)
        try:
            archivo_relativo = str(ruta.resolve().relative_to(BASE))
        except ValueError:
            archivo_relativo = ruta.name
        self.historial.insert(0, {
            "accion": accion, "entidad": entidad,
            "registro": str(objeto), "archivo": archivo_relativo,
            "lineas": self._lineas(clase, metodo), "detalle": detalle,
        })
        self._guardar()
        self._refrescar_historial()

    def _formulario(self, nombre, objeto=None):
        campos = CAMPOS[nombre]
        ventana = tk.Toplevel(self)
        ventana.title(("Editar " if objeto else "Registrar ") + nombre[:-1])
        ventana.resizable(False, False)
        ventana.transient(self)
        ventana.grab_set()
        contenedor = ttk.Frame(ventana, padding=18)
        contenedor.pack(fill="both", expand=True)
        ttk.Label(contenedor, text=("Editar " if objeto else "Nuevo registro"),
                  font=("Segoe UI", 14, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))
        entradas = {}
        actuales = self._valores(nombre, objeto) if objeto else ()
        for i, campo in enumerate(campos):
            etiqueta = ("Horas semanales (no son créditos)" if campo == "horas_semanales"
                        else campo.replace("_", " ").title())
            ttk.Label(contenedor, text=etiqueta).grid(row=i+1, column=0, sticky="w", padx=(0, 12), pady=5)
            entrada = ttk.Entry(contenedor, width=30)
            entrada.grid(row=i+1, column=1, pady=5)
            if objeto:
                entrada.insert(0, str(actuales[i]))
            if objeto and campo in (campos[0], "codigo", "cedula"):
                entrada.state(["disabled"])
            entradas[campo] = entrada

        def guardar():
            try:
                datos = {c: e.get().strip() for c, e in entradas.items()}
                if any(not v for v in datos.values()):
                    raise ValueError("Completa todos los campos.")
                if not objeto:
                    nuevo_id = int(datos[campos[0]])
                    if any(int(self._valores(nombre, o)[0]) == nuevo_id
                           for o in self._coleccion(nombre)):
                        raise ValueError(f"Ya existe un registro con el identificador {nuevo_id}.")
                if nombre == "Horarios":
                    if objeto:
                        objeto.actualizar(dia_semana=datos["dia_semana"],
                                          hora_inicio=datos["hora_inicio"],
                                          hora_fin=datos["hora_fin"])
                        clase, metodo = Horario, "actualizar"
                    else:
                        nuevo = self.fabrica.crear(int(datos["id_horario"]), datos["dia_semana"],
                                                  datos["hora_inicio"], datos["hora_fin"])
                        self.horarios.append(nuevo)
                        clase, metodo = Horario, "__init__"
                elif objeto:
                    if nombre == "Carreras":
                        objeto.actualizar(nombre=datos["nombre"], facultad=datos["facultad"])
                    elif nombre == "Materias":
                        if objeto.horarios and datos["tipo_aula"] != (objeto.tipo_aula or "Cualquiera"):
                            raise ValueError("Libera los horarios antes de cambiar el tipo de aula.")
                        objeto.actualizar(nombre=datos["nombre"], creditos=float(datos["creditos"]),
                                          nivel=int(datos["nivel"]),
                                          horas_semanales=float(datos["horas_semanales"]))
                        objeto.tipo_aula = datos["tipo_aula"]
                    elif nombre == "Profesores":
                        objeto.actualizar(nombre=datos["nombre"], apellido=datos["apellido"],
                                          especialidad=datos["especialidad"])
                    elif nombre == "Aulas":
                        ocupacion = max((len(h.materia.estudiantes) for h in objeto.horarios_ocupados), default=0)
                        if int(datos["capacidad"]) < ocupacion:
                            raise ValueError(f"El aula ya tiene clases con {ocupacion} estudiantes.")
                        if datos["tipo"] != objeto.tipo and objeto.horarios_ocupados:
                            raise ValueError("Libera los horarios antes de cambiar el tipo de aula.")
                        objeto.actualizar(nombre=datos["nombre"], capacidad=int(datos["capacidad"]), tipo=datos["tipo"])
                    else:
                        objeto.actualizar(nombre=datos["nombre"], apellido=datos["apellido"], nivel=int(datos["nivel"]))
                    clase, metodo = type(objeto), "actualizar"
                else:
                    if nombre == "Carreras":
                        nuevo = Carrera(int(datos["id_carrera"]), datos["codigo"], datos["nombre"], datos["facultad"])
                    elif nombre == "Materias":
                        nuevo = Materia(int(datos["id_materia"]), datos["codigo"], datos["nombre"],
                                        float(datos["creditos"]), int(datos["nivel"]),
                                        datos["tipo_aula"], float(datos["horas_semanales"]))
                    elif nombre == "Profesores":
                        nuevo = Profesor(int(datos["id_profesor"]), datos["cedula"],
                                         datos["nombre"], datos["apellido"], datos["especialidad"])
                    elif nombre == "Aulas":
                        nuevo = Aula(int(datos["id_aula"]), datos["codigo"], datos["nombre"], int(datos["capacidad"]), datos["tipo"])
                    else:
                        nuevo = Estudiante(int(datos["id_estudiante"]), datos["cedula"], datos["nombre"], datos["apellido"], int(datos["nivel"]))
                    self._coleccion(nombre).append(nuevo)
                    # Si existe una sola carrera, la vinculación es inequívoca:
                    # incorporar la materia a su malla y a los paralelos existentes.
                    if nombre == "Materias" and len(self.carreras) == 1:
                        self.carreras[0].agregar_materia(nuevo)
                        self._sincronizar_materia_en_grupos(nuevo)
                    clase, metodo = type(nuevo), "__init__"
                if nombre == "Materias" and objeto is not None:
                    self._sincronizar_materia_en_grupos(objeto)
                self._registrar_cambio("Actualización" if objeto else "Registro",
                                       nombre[:-1], objeto or nuevo, clase, metodo,
                                       "Datos modificados desde la interfaz")
                self._refrescar(nombre)
                self._refrescar_relaciones()
                ventana.destroy()
            except (ValueError, TypeError) as error:
                messagebox.showerror("Revisar datos", str(error), parent=ventana)

        ttk.Button(contenedor, text="Guardar cambios", command=guardar).grid(
            row=len(campos)+1, column=0, columnspan=2, sticky="ew", pady=(14, 0))

    def _editar(self, nombre):
        objeto = self._seleccion(nombre)
        if objeto is not None:
            if nombre == "Horarios" and objeto.estado == "Asignado":
                messagebox.showwarning("Horario asignado", "Libera el horario antes de modificarlo.")
                return
            self._formulario(nombre, objeto)

    def _eliminar(self, nombre):
        objeto = self._seleccion(nombre)
        if objeto is None:
            return
        motivo = self._motivo_en_uso(objeto)
        if motivo:
            messagebox.showwarning("No se puede eliminar", motivo)
            return
        if not messagebox.askyesno("Confirmar", "¿Deseas eliminar este registro?"):
            return
        self._coleccion(nombre).remove(objeto)
        if isinstance(objeto, Materia):
            for carrera in self.carreras:
                carrera.quitar_materia(objeto)
        if isinstance(objeto, Estudiante):
            for materia in objeto.materias:
                objeto.retirar_materia(materia)
        clase = type(objeto)
        self._registrar_cambio("Eliminación", nombre[:-1], objeto, AuloraApp, "_eliminar",
                               "Eliminación del registro de la colección")
        self._refrescar(nombre)
        self._refrescar_relaciones()

    def _motivo_en_uso(self, objeto):
        """Evita eliminar registros que dejarían referencias rotas."""
        if isinstance(objeto, Horario) and objeto.estado == "Asignado":
            return "El horario está asignado. Primero libéralo."
        if isinstance(objeto, Carrera) and any(e.carrera is objeto for e in self.estudiantes):
            return "La carrera tiene estudiantes."
        if isinstance(objeto, Materia) and (objeto.horarios or objeto.estudiantes):
            return "La materia tiene horarios o estudiantes matriculados."
        if isinstance(objeto, Profesor) and (
                objeto.horarios_asignados or any(m.profesor is objeto for m in self.materias)):
            return "El profesor tiene materias u horarios asignados."
        if isinstance(objeto, Aula) and objeto.horarios_ocupados:
            return "El aula tiene horarios asignados."
        return None
    def _liberar_horario(self):
        horario = self._seleccion("Horarios")
        if horario is None:
            return
        if not self.sistema.liberar_horario(horario):
            messagebox.showinfo("Horario libre", "Ese horario no está asignado.")
            return
        self._registrar_cambio("Liberación", "Horario", str(horario), SistemaAulora,
                               "liberar_horario", "La franja volvió a quedar disponible")
        self._refrescar("Horarios")
        self._refrescar_relaciones()

    def _crear_relaciones(self):
        """Organiza las operaciones en un flujo guiado de tres etapas."""
        frame = self.paginas["Asignaciones"]
        self._encabezado_pagina(
            frame, "Organizar horarios",
            "Sigue las etapas en orden. No necesitas utilizar todas las opciones a la vez."
        )

        notebook = ttk.Notebook(frame)
        notebook.pack(fill="both", expand=True, padx=22, pady=(0, 8))
        self.notebook_asignaciones = notebook

        def pestana_desplazable(titulo):
            """Crea una pestaña con desplazamiento vertical para ventanas pequeñas."""
            pagina = ttk.Frame(notebook)
            canvas = tk.Canvas(
                pagina, bg="#f4f7fb", highlightthickness=0, borderwidth=0
            )
            barra = ttk.Scrollbar(pagina, orient="vertical", command=canvas.yview)
            canvas.configure(yscrollcommand=barra.set)
            barra.pack(side="right", fill="y")
            canvas.pack(side="left", fill="both", expand=True)

            contenido = ttk.Frame(canvas, padding=16)
            ventana_canvas = canvas.create_window(
                (0, 0), window=contenido, anchor="nw"
            )

            def ajustar_region(_evento=None):
                canvas.configure(scrollregion=canvas.bbox("all"))

            def ajustar_ancho(evento):
                canvas.itemconfigure(ventana_canvas, width=evento.width)

            contenido.bind("<Configure>", ajustar_region)
            canvas.bind("<Configure>", ajustar_ancho)

            def rueda(evento):
                canvas.yview_scroll(int(-1 * (evento.delta / 120)), "units")

            canvas.bind("<Enter>", lambda _e: canvas.bind_all("<MouseWheel>", rueda))
            canvas.bind("<Leave>", lambda _e: canvas.unbind_all("<MouseWheel>"))

            notebook.add(pagina, text=titulo)
            return contenido

        preparar = pestana_desplazable("1. Preparar información")
        generar = pestana_desplazable("2. Generar horarios")
        consultar = pestana_desplazable("3. Consultar horario")

        def seccion(parent, titulo, descripcion):
            caja = tk.LabelFrame(
                parent, text=titulo, bg="white", fg="#15345b",
                font=("Segoe UI", 10, "bold"), padx=12, pady=10
            )
            caja.pack(fill="x", pady=6)
            tk.Label(
                caja, text=descripcion, bg="white", fg="#667085",
                font=("Segoe UI", 9), wraplength=760, justify="left"
            ).pack(anchor="w", pady=(0, 7))
            return caja

        # ETAPA 1: preparar relaciones académicas y disponibilidad.
        tk.Label(
            preparar,
            text="Antes de generar horarios, completa las relaciones necesarias.",
            font=("Segoe UI", 11, "bold")
        ).pack(anchor="w", pady=(0, 5))
        tk.Label(
            preparar,
            text="Realiza estas operaciones cuando registres nuevos datos o necesites corregir una relación.",
            foreground="#667085"
        ).pack(anchor="w", pady=(0, 8))

        relacion = seccion(
            preparar, "A. Carrera y materias",
            "Selecciona una carrera y marca todas las materias que pertenecen a ella. "
            "Puedes elegir varias con Ctrl o Shift."
        )
        self.cmb_carrera = self._combo(relacion, "Carrera")
        ttk.Label(relacion, text="Semestre:").pack(anchor="w", pady=(7, 3))
        self.cmb_nivel_carrera = ttk.Combobox(relacion, state="readonly", width=12,
            values=[f"{n}° semestre" for n in range(1, 9)])
        self.cmb_nivel_carrera.set("1° semestre")
        self.cmb_nivel_carrera.pack(anchor="w")
        self.cmb_nivel_carrera.bind("<<ComboboxSelected>>", self._filtrar_materias_carrera)
        ttk.Label(relacion, text="Materias del semestre seleccionado:").pack(anchor="w", pady=(7, 3))
        lista_frame_carrera = ttk.Frame(relacion)
        lista_frame_carrera.pack(fill="x")
        self.lista_materias_carrera = tk.Listbox(
            lista_frame_carrera, selectmode=tk.EXTENDED, height=7,
            exportselection=False, font=("Segoe UI", 9)
        )
        barra_lista_carrera = ttk.Scrollbar(
            lista_frame_carrera, orient="vertical",
            command=self.lista_materias_carrera.yview
        )
        self.lista_materias_carrera.configure(
            yscrollcommand=barra_lista_carrera.set
        )
        self.lista_materias_carrera.pack(side="left", fill="x", expand=True)
        barra_lista_carrera.pack(side="right", fill="y")
        ttk.Button(
            relacion, text="Vincular materias seleccionadas a la carrera",
            command=self._vincular_materias_seleccionadas
        ).pack(anchor="w", pady=(7, 0))

        docentes = seccion(
            preparar, "B. Docentes",
            "Selecciona un profesor una sola vez y marca todas las materias que impartirá."
        )
        self.cmb_profesor = self._combo(docentes, "Profesor")
        ttk.Label(docentes, text="Semestre:").pack(anchor="w", pady=(7, 3))
        self.cmb_nivel_prof = ttk.Combobox(docentes, state="readonly", width=12,
            values=[f"{n}° semestre" for n in range(1, 9)])
        self.cmb_nivel_prof.set("1° semestre")
        self.cmb_nivel_prof.pack(anchor="w")
        self.cmb_nivel_prof.bind("<<ComboboxSelected>>", self._filtrar_materias_prof)
        ttk.Label(docentes, text="Materias del semestre (Ctrl o Shift para varias):").pack(anchor="w", pady=(7, 3))
        lista_frame = ttk.Frame(docentes)
        lista_frame.pack(fill="x")
        self.lista_materias_prof = tk.Listbox(
            lista_frame, selectmode=tk.EXTENDED, height=6,
            exportselection=False, font=("Segoe UI", 9)
        )
        barra_materias = ttk.Scrollbar(
            lista_frame, orient="vertical", command=self.lista_materias_prof.yview
        )
        self.lista_materias_prof.configure(yscrollcommand=barra_materias.set)
        self.lista_materias_prof.pack(side="left", fill="x", expand=True)
        barra_materias.pack(side="right", fill="y")
        ttk.Button(
            docentes, text="Asignar profesor a las materias seleccionadas",
            command=self._asignar_profesor_materias
        ).pack(anchor="w", pady=(7, 0))

        disponibilidad = seccion(
            preparar, "C. Disponibilidad",
            "Selecciona un profesor una sola vez y marca todas las franjas en las que puede enseñar. "
            "Cada docente puede tener una disponibilidad diferente."
        )
        self.cmb_profesor_d = self._combo(disponibilidad, "Profesor")
        ttk.Label(
            disponibilidad,
            text="Franjas disponibles (selecciona varias con Ctrl o Shift):"
        ).pack(anchor="w", pady=(7, 3))
        lista_frame_disponibilidad = ttk.Frame(disponibilidad)
        lista_frame_disponibilidad.pack(fill="x")
        self.lista_franjas_disponibilidad = tk.Listbox(
            lista_frame_disponibilidad, selectmode=tk.EXTENDED, height=7,
            exportselection=False, font=("Segoe UI", 9)
        )
        barra_franjas = ttk.Scrollbar(
            lista_frame_disponibilidad, orient="vertical",
            command=self.lista_franjas_disponibilidad.yview
        )
        self.lista_franjas_disponibilidad.configure(
            yscrollcommand=barra_franjas.set
        )
        self.lista_franjas_disponibilidad.pack(side="left", fill="x", expand=True)
        barra_franjas.pack(side="right", fill="y")
        ttk.Button(
            disponibilidad, text="GUARDAR TODAS LAS FRANJAS SELECCIONADAS",
            command=self._marcar_disponibilidades
        ).pack(anchor="w", pady=(7, 0))

        # ETAPA 2: generación automática como acción principal.
        tk.Label(
            generar, text="Generación automática",
            font=("Segoe UI", 14, "bold")
        ).pack(anchor="w", pady=(2, 4))
        tk.Label(
            generar,
            text=("Selecciona el semestre y paralelo. AULORA organiza un horario común "
                  "para todo el grupo y asigna automáticamente aulas compatibles "
                  "según el tipo y la capacidad requeridos."),
            foreground="#667085", wraplength=800, justify="left"
        ).pack(anchor="w", pady=(0, 12))

        grupo = seccion(
            generar, "Generación automática del grupo",
            "Antes de generar, cada materia debe tener horas semanales configuradas y "
            "un docente responsable con disponibilidad registrada. AULORA busca franjas "
            "sin cruces y selecciona automáticamente el aula compatible más pequeña "
            "que pueda recibir al paralelo."
        )
        self.cmb_grupo = self._combo(grupo, "Semestre · paralelo · jornada")
        ttk.Button(grupo, text="Editar una asignación generada",
                   command=self._editar_asignacion_grupo).pack(anchor="w", pady=(7, 2))

        tk.Button(
            grupo, text="GENERAR HORARIO DEL PARALELO",
            command=self._generar_horario_automatico,
            bg="#1f5b91", fg="white", activebackground="#17466f",
            activeforeground="white", relief="flat", padx=16, pady=10,
            font=("Segoe UI", 10, "bold"), cursor="hand2"
        ).pack(anchor="w", pady=(8, 2))

        ttk.Button(
            grupo, text="GENERAR AUTOMÁTICAMENTE TODOS LOS PARALELOS",
            command=self._generar_todos_horarios
        ).pack(anchor="w", pady=(5, 2))

        manual = ttk.LabelFrame(generar, text="Opciones manuales", padding=12)
        manual.pack(fill="x", pady=10)
        ttk.Label(
            manual,
            text="Utiliza estas opciones solo si necesitas asignar una franja o matricular a un estudiante individualmente.",
            wraplength=780
        ).pack(anchor="w", pady=(0, 8))

        self.cmb_horario = self._combo(manual, "Horario libre")
        self.cmb_materia_h = self._combo(manual, "Materia")
        self.cmb_profesor_h = self._combo(manual, "Profesor")
        self.cmb_materia_h.bind("<<ComboboxSelected>>", self._sugerir_profesor_materia)
        self.cmb_aula_h = self._combo(manual, "Aula")
        ttk.Button(manual, text="Asignar horario manualmente y validar",
                   command=self._asignar_horario).pack(anchor="w", pady=(5, 8))

        ttk.Separator(manual).pack(fill="x", pady=5)
        self.cmb_estudiante = self._combo(manual, "Estudiante")
        self.cmb_materia_e = self._combo(manual, "Materia para matrícula")
        ttk.Button(manual, text="Matricular estudiante seleccionado",
                   command=self._matricular).pack(anchor="w", pady=(5, 0))

        # ETAPA 3: consulta separada para evitar mezclarla con la generación.
        tk.Label(
            consultar, text="Consultar horario semanal",
            font=("Segoe UI", 14, "bold")
        ).pack(anchor="w", pady=(4, 5))
        tk.Label(
            consultar,
            text=("La consulta principal se realiza por semestre y paralelo. "
                  "El horario mostrado corresponde a todas las materias comunes del grupo. "
                  "Las materias de arrastre se gestionan aparte para cada estudiante."),
            foreground="#667085", wraplength=780, justify="left"
        ).pack(anchor="w", pady=(0, 12))
        consulta = seccion(
            consultar, "Semestre y paralelo",
            "Selecciona el grupo académico para visualizar su horario semanal completo."
        )
        self.cmb_grupo_consulta = self._combo(consulta, "Grupo académico")
        ttk.Button(
            consulta, text="CONSULTAR HORARIO DEL PARALELO",
            command=self._ver_horario_desde_consulta
        ).pack(anchor="w", pady=(7, 0))
        consulta_docente = seccion(
            consultar, "Docente",
            "Consulta todas las clases asignadas al profesor seleccionado."
        )
        self.cmb_profesor_consulta = self._combo(consulta_docente, "Profesor")
        ttk.Button(
            consulta_docente, text="CONSULTAR HORARIO DEL DOCENTE",
            command=self._ver_horario_profesor_desde_consulta
        ).pack(anchor="w", pady=(7, 0))

        self.relaciones_info = tk.Label(
            frame, text="", bg="#f4f7fb", fg="#667085", justify="left"
        )
        self.relaciones_info.pack(anchor="w", padx=24, pady=(2, 8))

    def _actualizar_opciones_arrastre(self, _evento=None):
        estudiante = self._objeto_combo(
            self.cmb_estudiante_arrastre, self.estudiantes,
            lambda o: f"{o.cedula} - {o.nombre} {o.apellido}"
        )
        opciones = {}
        if estudiante and estudiante.carrera:
            codigos_cursados = {m.codigo for m in estudiante.materias}
            historial = estudiante.historial_academico
            for grupo in self.grupos:
                if grupo.carrera is not estudiante.carrera or grupo.nivel >= estudiante.nivel:
                    continue
                for materia in grupo.materias:
                    registro = historial.get(materia.codigo)
                    if (registro is None or registro["resultado"] != "Reprobada"
                            or materia.codigo in codigos_cursados or not materia.horarios
                            or materia.profesor is None):
                        continue
                    etiqueta = (f"{materia.nivel}° · Paralelo {grupo.paralelo} · "
                                f"{materia.codigo} - {materia.nombre}")
                    opciones[etiqueta] = materia
        self._mapa_materias_arrastre = opciones
        self.cmb_materia_arrastre["values"] = list(opciones)
        self.cmb_materia_arrastre.set("")

    def _actualizar_opciones_historial(self, _evento=None):
        estudiante = self._objeto_combo(
            self.cmb_estudiante_historial, self.estudiantes,
            lambda o: f"{o.cedula} - {o.nombre} {o.apellido}"
        )
        opciones = {}
        if estudiante and estudiante.carrera:
            for grupo in self.grupos:
                if grupo.carrera is not estudiante.carrera or grupo.nivel >= estudiante.nivel:
                    continue
                for materia in grupo.materias:
                    etiqueta = (f"{materia.nivel}° · Paralelo {grupo.paralelo} · "
                                f"{materia.codigo} - {materia.nombre}")
                    opciones[etiqueta] = materia
        self._mapa_materias_historial = opciones
        self.cmb_materia_historial["values"] = list(opciones)
        self.cmb_materia_historial.set("")

    def _registrar_resultado_academico(self):
        estudiante = self._objeto_combo(
            self.cmb_estudiante_historial, self.estudiantes,
            lambda o: f"{o.cedula} - {o.nombre} {o.apellido}"
        )
        materia = getattr(self, "_mapa_materias_historial", {}).get(
            self.cmb_materia_historial.get()
        )
        resultado = self.cmb_resultado_historial.get()
        calificacion = self.ent_calificacion_historial.get().strip() or None
        if estudiante is None or materia is None or not resultado:
            messagebox.showwarning("Faltan datos", "Selecciona estudiante, materia y resultado.")
            return
        try:
            estudiante.registrar_resultado_academico(materia, resultado, calificacion)
        except ValueError as error:
            messagebox.showwarning("No se pudo registrar", str(error))
            return
        self._registrar_cambio(
            "Resultado académico", "Historial académico",
            f"{estudiante.nombre} {estudiante.apellido} · {materia.codigo} · {resultado}",
            Estudiante, "registrar_resultado_academico",
            "Resultado anterior registrado y validado"
        )
        self._guardar()
        self._actualizar_opciones_arrastre()
        messagebox.showinfo(
            "Historial actualizado",
            f"{materia.nombre}: {resultado} para {estudiante.nombre} {estudiante.apellido}."
        )

    def _matricular_arrastre(self):
        estudiante = self._objeto_combo(
            self.cmb_estudiante_arrastre, self.estudiantes,
            lambda o: f"{o.cedula} - {o.nombre} {o.apellido}"
        )
        materia = getattr(self, "_mapa_materias_arrastre", {}).get(
            self.cmb_materia_arrastre.get()
        )
        if estudiante is None or materia is None:
            messagebox.showwarning("Faltan datos", "Selecciona un estudiante y una materia de arrastre.")
            return
        try:
            estudiante.asignar_materia_arrastre(materia)
        except ValueError as error:
            messagebox.showwarning("No se pudo matricular", str(error))
            return
        self._registrar_cambio(
            "Matrícula de arrastre", "Estudiante-Materia",
            f"{estudiante.nombre} {estudiante.apellido} → {materia.codigo} {materia.nombre}",
            Estudiante, "asignar_materia_arrastre",
            "Matrícula individual validada por nivel, carrera, cupo y cruces"
        )
        self._guardar()
        self._refrescar_todo()
        self._actualizar_opciones_arrastre()
        messagebox.showinfo("Arrastre registrado",
            f"{materia.nombre} se añadió al horario de {estudiante.nombre}.")

    def _ver_horario_profesor_desde_consulta(self):
        profesor = self._objeto_combo(
            self.cmb_profesor_consulta, self.profesores,
            lambda o: f"{o.nombre} {o.apellido}"
        )
        if profesor is None:
            messagebox.showwarning("Falta docente", "Selecciona un profesor.")
            return
        clases = sorted(
            profesor.horarios_asignados,
            key=lambda h: (DIAS.index(h.dia_semana), h.hora_inicio)
        )
        subtitulo = f"Docente: {profesor.nombre} {profesor.apellido}   ·   Especialidad: {profesor.especialidad}"
        grupos = {}
        for h in clases:
            grupo = next((g for g in self.grupos if h.materia in g.materias), None)
            grupos[id(h)] = f"{grupo.nivel}° · Paralelo {grupo.paralelo}" if grupo else f"{h.materia.nivel}°"
        self._mostrar_horario_semanal(
            f"Horario de {profesor.nombre} {profesor.apellido}",
            "HORARIO SEMANAL DEL DOCENTE", subtitulo, clases,
            grupo_por_horario=grupos
        )

    def _ver_horario_desde_consulta(self):
        """Muestra el horario común del semestre y paralelo seleccionado."""
        grupo = self._objeto_combo(
            self.cmb_grupo_consulta, self.grupos, lambda o: o.nombre
        )
        if grupo is None:
            messagebox.showwarning(
                "Falta grupo académico",
                "Selecciona el semestre y paralelo que deseas consultar."
            )
            return
        clases = [h for h in grupo.horarios if h.materia is not None]
        clases.sort(key=lambda h: (DIAS.index(h.dia_semana), h.hora_inicio))
        subtitulo = (
            f"Semestre: {grupo.nivel}°   ·   Paralelo: {grupo.paralelo}   ·   "
            f"Jornada: {grupo.jornada}   ·   Estudiantes: {len(grupo.estudiantes)}"
        )
        self._mostrar_horario_semanal(
            f"Horario de {grupo.nombre}",
            "HORARIO ACADÉMICO DEL PARALELO", subtitulo, clases
        )

    def _cargar_datos_demo(self):
        """Carga datos ficticios basados en los ocho niveles de la malla TI 2024."""
        if not messagebox.askyesno(
            "Cargar malla de demostración",
            "Se reemplazarán los datos actuales por la malla de Tecnologías de la "
            "Información de 8 semestres y 45 asignaturas, con estudiantes, docentes, "
            "aulas y franjas ficticias para pruebas. ¿Continuar?"
        ):
            return

        self.carreras = [
            Carrera(1, "TI-ULEAM", "Tecnologías de la Información",
                    "Ciencias de la Vida y Tecnologías")
        ]

        # Datos académicos transcritos de la malla curricular TI 2024.
        # Los códigos PRA-LAB-I y PRA-LAB-II son identificadores internos de
        # demostración: la malla compartida no muestra código para esas prácticas.
        plan = [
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
        ]

        self.materias = [
            Materia(indice, codigo, nombre, creditos, nivel,
                    horas_semanales=max(1, round(creditos)))
            for indice, (nivel, codigo, nombre, creditos) in enumerate(plan, start=1)
        ]
        for materia in self.materias:
            self.carreras[0].agregar_materia(materia)

        # Docentes de demostración: la malla no contiene asignaciones docentes.
        docentes_demo = [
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
        ]
        self.profesores = [
            Profesor(i, f"130000{i:04d}", nombre, apellido, especialidad)
            for i, (nombre, apellido, especialidad) in enumerate(docentes_demo, start=1)
        ]

        def especialidad_para(materia):
            nombre = materia.nombre.lower()
            reglas = [
                (("program", "algoritmo", "estructura de datos", "orientada a objetos"), "Programación"),
                (("base de datos", "minería de datos"), "Bases de datos"),
                (("red", "conmutación", "enrutamiento", "comunicaciones"), "Redes"),
                (("sistema operativo", "servidor"), "Sistemas operativos"),
                (("álgebra", "matemática", "estadística", "discreta"), "Matemáticas"),
                (("software", "requisitos", "interfaces"), "Ingeniería de software"),
                (("seguridad", "forense", "auditoría"), "Seguridad informática"),
                (("inteligencia artificial", "inteligencia de negocios"), "Inteligencia artificial"),
                (("física", "electrónicos", "digitales"), "Electrónica"),
                (("investigación", "metodología"), "Investigación"),
                (("gobierno", "gestión", "proyectos", "deontología"), "Gestión TI"),
                (("web", "móviles", "emergentes"), "Aplicaciones web"),
                (("distribuidos", "integración", "plataformas"), "Sistemas distribuidos"),
            ]
            return next((area for palabras, area in reglas if any(p in nombre for p in palabras)), "Gestión TI")

        for indice, materia in enumerate(self.materias):
            area = especialidad_para(materia)
            candidatos = [p for p in self.profesores if p.especialidad == area]
            materia.asignar_profesor(candidatos[indice % len(candidatos)])

        # Tres paralelos por semestre: A matutino, B vespertino y C nocturno.
        # Cada paralelo posee copias independientes de las materias de la malla,
        # mientras los docentes y las aulas comparten sus agendas reales.
        self.grupos = []
        self.estudiantes = []
        nombres = [
            ("Sofía", "Vera"), ("Mateo", "Ponce"), ("Valentina", "Loor"),
            ("Ismael", "Mendoza"), ("Camila", "Reyes"), ("Joaquín", "Mora"),
            ("Daniela", "Cedeño"), ("Andrés", "Zambrano"), ("Paula", "Bravo"),
            ("Gabriel", "Delgado"), ("Lucía", "Paz"), ("Martín", "Cevallos"),
            ("Emilia", "Alcívar"), ("Sebastián", "Molina"), ("Antonella", "Vera"),
        ]
        id_estudiante = 1
        id_materia_grupo = 1000
        for nivel in range(1, 9):
            materias_base = [m for m in self.materias if m.nivel == nivel]
            for paralelo in ("A", "B", "C"):
                estudiantes_grupo = []
                for numero in range(30):
                    nombre, apellido = nombres[numero % len(nombres)]
                    estudiante = Estudiante(
                        id_estudiante, f"099{id_estudiante:07d}",
                        nombre, f"{apellido}{numero // len(nombres) + 1}",
                        nivel, paralelo, GrupoAcademico.JORNADAS[paralelo]
                    )
                    estudiante.asignar_carrera(self.carreras[0])
                    estudiantes_grupo.append(estudiante)
                    self.estudiantes.append(estudiante)
                    id_estudiante += 1

                materias_grupo = []
                for base in materias_base:
                    copia = Materia(
                        id_materia_grupo, base.codigo, base.nombre,
                        base.creditos, base.nivel, base.tipo_aula,
                        horas_semanales=base.horas_semanales
                    )
                    copia.asignar_profesor(base.profesor)
                    materias_grupo.append(copia)
                    id_materia_grupo += 1

                grupo = GrupoAcademico(
                    self.carreras[0], nivel, paralelo,
                    estudiantes_grupo, materias_grupo
                )
                self.grupos.append(grupo)

        # Casos académicos ficticios para demostrar arrastres reales:
        # Mateo cursa segundo nivel y reprobó una materia de primero.
        # Valentina cursa tercer nivel y reprobó dos materias de primero.
        grupo_primero = next(g for g in self.grupos if g.nivel == 1 and g.paralelo == "A")
        grupo_segundo = next(g for g in self.grupos if g.nivel == 2 and g.paralelo == "A")
        grupo_tercero = next(g for g in self.grupos if g.nivel == 3 and g.paralelo == "A")
        mateo = next(e for e in grupo_segundo.estudiantes
                     if e.nombre == "Mateo" and e.apellido == "Ponce1")
        valentina = next(e for e in grupo_tercero.estudiantes
                         if e.nombre == "Valentina" and e.apellido == "Loor1")
        if grupo_primero.materias:
            mateo.registrar_resultado_academico(
                grupo_primero.materias[0], "Reprobada", 5.5
            )
        for materia_reprobada in grupo_primero.materias[:2]:
            valentina.registrar_resultado_academico(
                materia_reprobada, "Reprobada", 5.0
            )

        # Aulas de prueba distribuidas entre teoría y laboratorios.
        self.aulas = []
        for i in range(1, 13):
            self.aulas.append(
                Aula(i, f"A-{100+i}", f"Aula de teoría {100+i}", 40, "Teoría")
            )
        for i in range(1, 7):
            self.aulas.append(
                Aula(12+i, f"LAB-{i:02d}", f"Laboratorio {i:02d}", 35, "Laboratorio")
            )

        # Franjas base: lunes a sábado, con jornadas matutina, vespertina y nocturna.
        franjas_dia = [
            ("07:00", "08:00"), ("08:00", "09:00"), ("09:00", "10:00"),
            ("10:00", "11:00"), ("11:00", "12:00"),
            ("13:00", "14:00"), ("14:00", "15:00"), ("15:00", "16:00"),
            ("16:00", "17:00"), ("17:00", "18:00"),
            ("18:00", "19:00"), ("19:00", "20:00"),
            ("20:00", "21:00"), ("21:00", "22:00"),
        ]
        # Disponibilidad ficticia en las franjas de demostración.
        # En un registro real deben sustituirse por la disponibilidad de cada docente.
        for profesor in self.profesores:
            for dia in DIAS:
                for inicio, fin in franjas_dia:
                    profesor.agregar_disponibilidad(dia, inicio, fin)

        self.horarios = [
            self.fabrica.crear(
                indice + 1, DIAS[indice // len(franjas_dia)],
                *franjas_dia[indice % len(franjas_dia)]
            )
            for indice in range(6 * len(franjas_dia))
        ]

        self.historial = []
        self._guardar()
        self._refrescar_todo()
        self._registrar_cambio(
            "Carga de demostración", "Malla TI 2024",
            "8 semestres, 45 asignaturas, 24 paralelos, 720 estudiantes, "
            "18 aulas y franjas para tres jornadas",
            AuloraApp, "_cargar_datos_demo",
            "Datos de prueba basados en la malla curricular TI 2024; "
            "personas, aulas y franjas son ficticias"
        )
        messagebox.showinfo(
            "Malla de demostración cargada",
            "Se cargaron los 8 semestres y 45 asignaturas de la malla TI 2024.\n"
            "También se crearon 24 paralelos, 720 estudiantes, 30 docentes "
            "ficticios, 18 aulas y franjas para tres jornadas.\n\n"
            "Las asignaciones de docentes, disponibilidad y recursos son datos de prueba, "
            "no información oficial de la ULEAM. Las horas semanales se estiman solo "
            "para demostrar el generador; deben reemplazarse por las horas oficiales."
        )

    def _combo(self, parent, etiqueta):
        fila = ttk.Frame(parent)
        fila.pack(fill="x", pady=4)
        ttk.Label(fila, text=etiqueta, width=14).pack(side="left")
        combo = ttk.Combobox(fila, state="readonly", width=34)
        combo.pack(side="left", fill="x", expand=True)
        return combo

    def _objeto_combo(self, combo, lista, formato):
        valor = combo.get()
        return next((o for o in lista if formato(o) == valor), None)

    def _refrescar_relaciones(self):
        def llenar(combo, lista, formato):
            if hasattr(self, combo):
                getattr(self, combo)["values"] = [formato(o) for o in lista]
        llenar("cmb_carrera", self.carreras, lambda o: f"{o.codigo} - {o.nombre}")
        llenar("cmb_grupo", self.grupos, lambda o: o.nombre)
        if hasattr(self, "lista_materias_carrera"):
            self._filtrar_materias_carrera()
        llenar("cmb_profesor", self.profesores, lambda o: f"{o.nombre} {o.apellido}")
        if hasattr(self, "lista_materias_prof"):
            self._filtrar_materias_prof()
        llenar("cmb_horario", [h for h in self.horarios if h.estado == "Libre"], str)
        llenar("cmb_materia_h", self.materias, lambda o: f"{o.codigo} - {o.nombre}")
        llenar("cmb_profesor_h", self.profesores, lambda o: f"{o.nombre} {o.apellido}")
        llenar("cmb_aula_h", self.aulas, lambda o: f"{o.codigo} - {o.nombre}")
        llenar("cmb_estudiante", self.estudiantes, lambda o: f"{o.cedula} - {o.nombre} {o.apellido}")
        llenar("cmb_grupo_consulta", self.grupos, lambda o: o.nombre)
        llenar("cmb_estudiante_arrastre", self.estudiantes, lambda o: f"{o.cedula} - {o.nombre} {o.apellido}")
        llenar("cmb_estudiante_historial", self.estudiantes, lambda o: f"{o.cedula} - {o.nombre} {o.apellido}")
        llenar("cmb_profesor_consulta", self.profesores, lambda o: f"{o.nombre} {o.apellido}")
        if hasattr(self, "cmb_materia_historial"):
            self._actualizar_opciones_historial()
        if hasattr(self, "cmb_materia_arrastre"):
            self._actualizar_opciones_arrastre()
        llenar("cmb_estudiante_c", self.estudiantes, lambda o: f"{o.cedula} - {o.nombre} {o.apellido}")
        llenar("cmb_profesor_d", self.profesores, lambda o: f"{o.nombre} {o.apellido}")
        if hasattr(self, "lista_franjas_disponibilidad"):
            seleccionadas = {
                self.lista_franjas_disponibilidad.get(i)
                for i in self.lista_franjas_disponibilidad.curselection()
            }
            self.lista_franjas_disponibilidad.delete(0, "end")
            for franja in self._franjas_base():
                etiqueta = self._franja(franja)
                self.lista_franjas_disponibilidad.insert("end", etiqueta)
                if etiqueta in seleccionadas:
                    self.lista_franjas_disponibilidad.selection_set("end")
        llenar("cmb_materia_e", self.materias, lambda o: f"{o.codigo} - {o.nombre}")
        if hasattr(self, "relaciones_info"):
            self.relaciones_info.config(text=f"Carreras: {len(self.carreras)}   Materias: {len(self.materias)}   Profesores: {len(self.profesores)}   Aulas: {len(self.aulas)}   Estudiantes: {len(self.estudiantes)}   Horarios: {len(self.horarios)}")

    def _materias_del_semestre(self, combo):
        """Devuelve las materias del semestre elegido."""
        nivel = int(combo.get().split("°")[0]) if combo.get() else 1
        return [materia for materia in self.materias if materia.nivel == nivel]

    def _sincronizar_materia_en_grupos(self, materia_base):
        """Propaga una materia de la malla a todos los paralelos de su semestre.

        Los grupos conservan instancias independientes para no compartir
        horarios entre paralelos, pero heredan código, horas, aula y docente.
        """
        carreras_vinculadas = [
            carrera for carrera in self.carreras
            if materia_base in carrera.consultar_materias()
        ]
        for grupo in self.grupos:
            if grupo.carrera not in carreras_vinculadas or grupo.nivel != materia_base.nivel:
                continue
            existente = next(
                (m for m in grupo.materias if m.codigo == materia_base.codigo),
                None
            )
            if existente is None:
                copia = Materia(
                    max((m.id_materia for g in self.grupos for m in g.materias), default=0) + 1,
                    materia_base.codigo, materia_base.nombre,
                    materia_base.creditos, materia_base.nivel,
                    materia_base.tipo_aula,
                    horas_semanales=materia_base.horas_semanales
                )
                if materia_base.profesor is not None:
                    copia.asignar_profesor(materia_base.profesor)
                grupo.agregar_materia(copia)
                continue

            # No modificar una materia que ya tiene clases generadas.
            if not existente.horarios:
                existente.actualizar(
                    nombre=materia_base.nombre,
                    creditos=materia_base.creditos,
                    nivel=materia_base.nivel,
                    horas_semanales=materia_base.horas_semanales
                )
                existente.tipo_aula = materia_base.tipo_aula
                if materia_base.profesor is not None:
                    existente.asignar_profesor(materia_base.profesor)

    def _sincronizar_malla_con_grupos(self, carrera):
        """Asegura que cada grupo tenga todas las materias de su semestre."""
        for materia in carrera.consultar_materias():
            if materia.nivel >= 1:
                self._sincronizar_materia_en_grupos(materia)

    def _filtrar_materias_carrera(self, _evento=None):
        self.lista_materias_carrera.delete(0, "end")
        for materia in self._materias_del_semestre(self.cmb_nivel_carrera):
            self.lista_materias_carrera.insert("end", f"{materia.codigo} - {materia.nombre}")

    def _filtrar_materias_prof(self, _evento=None):
        self.lista_materias_prof.delete(0, "end")
        for materia in self._materias_del_semestre(self.cmb_nivel_prof):
            self.lista_materias_prof.insert("end", f"{materia.codigo} - {materia.nombre}")
    def _vincular_materias_seleccionadas(self):
        """Vincula varias materias a una carrera en una sola operación."""
        carrera = self._objeto_combo(
            self.cmb_carrera, self.carreras,
            lambda o: f"{o.codigo} - {o.nombre}"
        )
        indices = self.lista_materias_carrera.curselection()
        if carrera is None or not indices:
            messagebox.showwarning(
                "Faltan datos",
                "Selecciona una carrera y al menos una materia."
            )
            return

        materias_semestre = self._materias_del_semestre(self.cmb_nivel_carrera)
        materias = [materias_semestre[i] for i in indices]
        nuevas = [
            materia for materia in materias
            if materia not in carrera.consultar_materias()
        ]
        if not nuevas:
            messagebox.showinfo(
                "Sin cambios", "Las materias seleccionadas ya pertenecen a esa carrera."
            )
            return

        if not messagebox.askyesno(
            "Confirmar vinculación",
            f"¿Vincular {len(nuevas)} materias a {carrera.nombre}?"
        ):
            return

        for materia in nuevas:
            carrera.agregar_materia(materia)
            self._sincronizar_materia_en_grupos(materia)

        nombres = ", ".join(materia.nombre for materia in nuevas)
        self._registrar_cambio(
            "Vinculación grupal", "Carrera-Materias",
            f"{carrera.nombre}: {nombres}",
            Carrera, "agregar_materia",
            f"Se vincularon {len(nuevas)} materias a la carrera"
        )
        messagebox.showinfo(
            "Vinculación completada",
            f"Se vincularon {len(nuevas)} materias a {carrera.nombre}."
        )

    @staticmethod
    def _franja(horario):
        return f"{horario.dia_semana} {horario.hora_inicio}-{horario.hora_fin} (#{horario.id_horario})"

    def _inscribir_carrera(self):
        carrera = self._objeto_combo(self.cmb_carrera, self.carreras, lambda o: f"{o.codigo} - {o.nombre}")
        estudiante = self._objeto_combo(self.cmb_estudiante_c, self.estudiantes, lambda o: f"{o.cedula} - {o.nombre} {o.apellido}")
        if not carrera or not estudiante:
            messagebox.showwarning("Faltan datos", "Selecciona una carrera y un estudiante."); return
        try:
            estudiante.asignar_carrera(carrera)
        except ValueError as error:
            messagebox.showerror("No se pudo inscribir", str(error)); return
        self._registrar_cambio("Inscripción", "Estudiante-Carrera", f"{estudiante.nombre} → {carrera.nombre}",
                               Estudiante, "asignar_carrera", "El estudiante pertenece a la carrera")

    def _inscribir_grupo_carrera(self):
        """Inscribe de una vez a todos los estudiantes que aún no tienen carrera."""
        carrera = self._objeto_combo(
            self.cmb_carrera, self.carreras,
            lambda o: f"{o.codigo} - {o.nombre}"
        )
        if carrera is None:
            messagebox.showwarning("Falta carrera", "Selecciona primero la carrera.")
            return

        pendientes = [e for e in self.estudiantes if e.carrera is None]
        if not pendientes:
            messagebox.showinfo(
                "Sin estudiantes pendientes",
                "Todos los estudiantes ya tienen una carrera asignada."
            )
            return

        if not messagebox.askyesno(
            "Confirmar inscripción grupal",
            f"Se inscribirán {len(pendientes)} estudiantes sin carrera en "
            f"{carrera.nombre}. Los estudiantes que ya pertenecen a otra carrera "
            "no serán modificados. ¿Deseas continuar?"
        ):
            return

        inscritos = []
        errores = []
        for estudiante in pendientes:
            try:
                estudiante.asignar_carrera(carrera)
                inscritos.append(estudiante)
            except ValueError as error:
                errores.append(f"{estudiante.nombre} {estudiante.apellido}: {error}")

        if inscritos:
            self._registrar_cambio(
                "Inscripción grupal", "Estudiantes",
                f"{len(inscritos)} estudiantes → {carrera.nombre}",
                Estudiante, "asignar_carrera",
                "Inscripción masiva de estudiantes que no tenían carrera"
            )
        self._refrescar_relaciones()
        self._refrescar_inicio()
        mensaje = f"Estudiantes inscritos: {len(inscritos)}"
        if errores:
            mensaje += "\n\nNo se pudieron inscribir:\n" + "\n".join(errores)
        messagebox.showinfo("Resultado de inscripción", mensaje)

    def _marcar_disponibilidades(self):
        """Registra varias franjas disponibles para un docente en una operación."""
        profesor = self._objeto_combo(
            self.cmb_profesor_d, self.profesores,
            lambda o: f"{o.nombre} {o.apellido}"
        )
        indices = self.lista_franjas_disponibilidad.curselection()
        if profesor is None or not indices:
            messagebox.showwarning(
                "Faltan datos",
                "Selecciona un profesor y al menos una franja."
            )
            return

        base = self._franjas_base()
        franjas = [base[i] for i in indices]
        nuevas = [
            franja for franja in franjas
            if (franja.dia_semana, franja.hora_inicio, franja.hora_fin)
            not in profesor.disponibilidad
        ]
        if not nuevas:
            messagebox.showinfo(
                "Sin cambios",
                "El profesor ya tiene registradas todas las franjas seleccionadas."
            )
            return

        if not messagebox.askyesno(
            "Confirmar disponibilidad",
            f"¿Registrar {len(nuevas)} franjas para "
            f"{profesor.nombre} {profesor.apellido}?"
        ):
            return

        for franja in nuevas:
            profesor.agregar_disponibilidad(
                franja.dia_semana, franja.hora_inicio, franja.hora_fin
            )

        detalle = "\n".join(self._franja(franja) for franja in nuevas)
        self._registrar_cambio(
            "Disponibilidad grupal", "Profesor",
            f"{profesor.nombre} {profesor.apellido}: {detalle}",
            Profesor, "agregar_disponibilidad",
            f"Se registraron {len(nuevas)} franjas de disponibilidad"
        )
        messagebox.showinfo(
            "Disponibilidad guardada",
            f"Se registraron {len(nuevas)} franjas para "
            f"{profesor.nombre} {profesor.apellido}."
        )

    def _ver_horario(self):
        """Abre la vista semanal individual cuando se requiere revisar arrastres."""
        estudiante = self._objeto_combo(
            self.cmb_estudiante, self.estudiantes,
            lambda o: f"{o.cedula} - {o.nombre} {o.apellido}"
        )
        if estudiante is None:
            messagebox.showwarning("Falta estudiante", "Selecciona un estudiante.")
            return
        clases = estudiante.consultar_horario()
        subtitulo = (
            f"Estudiante: {estudiante.nombre} {estudiante.apellido}   ·   "
            f"Nivel: {estudiante.nivel}   ·   Paralelo: {estudiante.paralelo}   ·   "
            f"Jornada: {estudiante.jornada}"
        )
        self._mostrar_horario_semanal(
            f"Horario de {estudiante.nombre} {estudiante.apellido}",
            "HORARIO ACADÉMICO SEMANAL", subtitulo, clases,
            materias_arrastre=estudiante.materias_arrastre
        )

    def _mostrar_horario_semanal(
        self, titulo_ventana, titulo, subtitulo, clases, materias_arrastre=None,
        grupo_por_horario=None
    ):
        """Renderiza una cuadrícula semanal legible y una versión imprimible."""
        materias_arrastre = materias_arrastre or []
        clases = sorted(
            [h for h in clases if h.materia is not None],
            key=lambda h: (DIAS.index(h.dia_semana), h.hora_inicio)
        )
        dias = list(DIAS)
        franjas = sorted({(h.hora_inicio, h.hora_fin) for h in clases})
        ventana = tk.Toplevel(self)
        ventana.title(titulo_ventana)
        ventana.geometry("1240x780")
        ventana.minsize(900, 600)
        ventana.configure(bg="#f3f6fb")

        cabecera = tk.Frame(ventana, bg="#142b4a", padx=24, pady=18)
        cabecera.pack(fill="x")
        tk.Label(cabecera, text=titulo, bg="#142b4a", fg="white",
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(cabecera, text=subtitulo, bg="#142b4a", fg="#d5e2f0",
                 font=("Segoe UI", 9)).pack(anchor="w", pady=(5, 0))

        resumen = tk.Frame(ventana, bg="#f3f6fb", padx=18, pady=12)
        resumen.pack(fill="x")
        tarjetas = (
            ("CLASES ASIGNADAS", str(len(clases))),
            ("DÍAS CON CLASES", str(len({h.dia_semana for h in clases}))),
            ("MATERIAS", str(len({h.materia.codigo for h in clases}))),
        )
        for i, (etiqueta, valor) in enumerate(tarjetas):
            tarjeta = tk.Frame(resumen, bg="white", padx=16, pady=9,
                               highlightbackground="#dce4ee", highlightthickness=1)
            tarjeta.pack(side="left", padx=(0, 9), fill="x", expand=True)
            tk.Label(tarjeta, text=etiqueta, bg="white", fg="#667085",
                     font=("Segoe UI", 8, "bold")).pack(anchor="w")
            tk.Label(tarjeta, text=valor, bg="white", fg="#15345b",
                     font=("Segoe UI", 17, "bold")).pack(anchor="w")

        barra_acciones = tk.Frame(ventana, bg="#f3f6fb")
        barra_acciones.pack(fill="x", padx=20, pady=(0, 10))
        tk.Label(barra_acciones, text="Vista semanal · Lunes a sábado",
                 bg="#f3f6fb", fg="#15345b",
                 font=("Segoe UI", 11, "bold")).pack(side="left")
        tk.Button(
            barra_acciones, text="IMPRIMIR / GUARDAR COMO PDF",
            command=lambda: self._exportar_horario_html(
                titulo, subtitulo, clases, dias, franjas, materias_arrastre,
                grupo_por_horario
            ),
            bg="#1f5b91", fg="white", activebackground="#17466f",
            activeforeground="white", relief="flat", padx=13, pady=8,
            font=("Segoe UI", 9, "bold"), cursor="hand2"
        ).pack(side="right")

        exterior = tk.Frame(ventana, bg="#f3f6fb")
        exterior.pack(fill="both", expand=True, padx=18, pady=(0, 18))
        canvas = tk.Canvas(exterior, bg="#f3f6fb", highlightthickness=0)
        scroll_y = ttk.Scrollbar(exterior, orient="vertical", command=canvas.yview)
        scroll_x = ttk.Scrollbar(exterior, orient="horizontal", command=canvas.xview)
        canvas.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")
        exterior.rowconfigure(0, weight=1)
        exterior.columnconfigure(0, weight=1)
        malla = tk.Frame(canvas, bg="#f3f6fb")
        ventana_malla = canvas.create_window((0, 0), window=malla, anchor="nw")
        malla.bind("<Configure>", lambda _e: canvas.configure(
            scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(
            ventana_malla, width=max(e.width, 1080)))

        ancho_hora = 112
        tk.Label(malla, text="HORA", bg="#142b4a", fg="white",
                 font=("Segoe UI", 9, "bold"), width=15, height=2
                 ).grid(row=0, column=0, sticky="nsew", padx=2, pady=2)
        for col, dia in enumerate(dias, start=1):
            tk.Label(malla, text=dia.upper(), bg="#142b4a", fg="white",
                     font=("Segoe UI", 9, "bold"), height=2, width=23
                     ).grid(row=0, column=col, sticky="nsew", padx=2, pady=2)

        paleta = ("#e8f1fb", "#eaf5ef", "#f3edfb", "#fff3e5", "#e7f5f5", "#fcecf0")
        colores_texto = ("#17466f", "#21633e", "#603c89", "#8a4b12", "#17646a", "#8d3650")
        mapa_colores = {}
        for h in clases:
            mapa_colores.setdefault(h.materia.codigo, len(mapa_colores) % len(paleta))

        if not franjas:
            tk.Label(malla, text="Todavía no hay clases asignadas.",
                     bg="white", fg="#667085", font=("Segoe UI", 11),
                     padx=30, pady=30).grid(row=1, column=0, columnspan=len(dias)+1,
                                            sticky="nsew", padx=2, pady=2)
        for fila, (inicio, fin) in enumerate(franjas, start=1):
            tk.Label(malla, text=f"{inicio}\n—\n{fin}", bg="white",
                     fg="#344054", font=("Segoe UI", 9, "bold"),
                     width=15, height=7, justify="center"
                     ).grid(row=fila, column=0, sticky="nsew", padx=2, pady=2)
            for col, dia in enumerate(dias, start=1):
                celda = tk.Frame(malla, bg="white", padx=5, pady=5,
                                 highlightbackground="#dce4ee", highlightthickness=1,
                                 width=185, height=112)
                celda.grid(row=fila, column=col, sticky="nsew", padx=2, pady=2)
                celda.grid_propagate(False)
                coincidencias = [h for h in clases if
                    (h.dia_semana, h.hora_inicio, h.hora_fin) == (dia, inicio, fin)]
                if not coincidencias:
                    tk.Label(celda, text="LIBRE", bg="white", fg="#98a2b3",
                             font=("Segoe UI", 9)).pack(expand=True)
                for h in coincidencias:
                    indice = mapa_colores[h.materia.codigo]
                    tarjeta = tk.Frame(celda, bg=paleta[indice], padx=7, pady=6)
                    tarjeta.pack(fill="both", expand=True, pady=1)
                    tk.Label(tarjeta, text=h.materia.nombre, bg=paleta[indice],
                             fg=colores_texto[indice], font=("Segoe UI", 9, "bold"),
                             wraplength=160, justify="left").pack(anchor="w")
                    profesor = (f"{h.profesor.nombre} {h.profesor.apellido}"
                                if h.profesor else "Docente pendiente")
                    aula = (h.aula.codigo if h.aula else "Aula pendiente")
                    tk.Label(tarjeta, text=f"{profesor}\nAula: {aula}",
                             bg=paleta[indice], fg=colores_texto[indice],
                             font=("Segoe UI", 8), justify="left",
                             wraplength=160).pack(anchor="w", pady=(4, 0))
                    if h.materia in materias_arrastre:
                        tk.Label(tarjeta, text="MATERIA DE ARRASTRE",
                                 bg=paleta[indice], fg=colores_texto[indice],
                                 font=("Segoe UI", 7, "bold")).pack(anchor="w")
        for col in range(len(dias) + 1):
            malla.grid_columnconfigure(col, weight=1, minsize=ancho_hora if col == 0 else 185)

    def _exportar_horario_html(
        self, titulo, subtitulo, clases, dias, franjas, materias_arrastre=None,
        grupo_por_horario=None
    ):
        """Abre una versión imprimible; el navegador permite guardarla como PDF."""
        import html
        import webbrowser

        materias_arrastre = materias_arrastre or []
        filas = []
        for inicio, fin in franjas:
            celdas = [f"<td class='hora'>{html.escape(inicio)}–{html.escape(fin)}</td>"]
            for dia in dias:
                coincidencias = [h for h in clases if
                    (h.dia_semana, h.hora_inicio, h.hora_fin) == (dia, inicio, fin)]
                if not coincidencias:
                    celdas.append("<td class='libre'>Libre</td>")
                    continue
                tarjetas = []
                for h in coincidencias:
                    materia = html.escape(h.materia.nombre)
                    profesor = html.escape(
                        f"{h.profesor.nombre} {h.profesor.apellido}" if h.profesor else "Docente pendiente"
                    )
                    aula = html.escape(h.aula.codigo if h.aula else "Aula pendiente")
                    extra = ""
                    if grupo_por_horario:
                        extra = html.escape(grupo_por_horario.get(id(h), ""))
                    arrastre = "<small>Materia de arrastre</small>" if h.materia in materias_arrastre else ""
                    tarjetas.append(
                        f"<div class='clase'><b>{materia}</b><span>{profesor}</span>"
                        f"<span>Aula: {aula}</span>{('<span>'+extra+'</span>') if extra else ''}{arrastre}</div>"
                    )
                celdas.append("<td>" + "".join(tarjetas) + "</td>")
            filas.append("<tr>" + "".join(celdas) + "</tr>")
        encabezados = "".join(f"<th>{html.escape(d.upper())}</th>" for d in dias)
        documento = f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<title>{html.escape(titulo)}</title><style>
body{{font-family:Arial,sans-serif;color:#1d2939;margin:28px;background:#f5f7fa}}
h1{{color:#15345b;margin-bottom:6px}}.sub{{color:#667085;margin-bottom:22px}}
button{{background:#1f5b91;color:white;border:0;padding:11px 18px;border-radius:6px;cursor:pointer;margin-bottom:18px}}
table{{width:100%;border-collapse:separate;border-spacing:3px;table-layout:fixed}}
th{{background:#142b4a;color:white;padding:12px 5px;font-size:12px}}
td{{background:white;vertical-align:top;padding:7px;height:92px;font-size:11px;overflow-wrap:anywhere}}
td.hora{{width:85px;text-align:center;font-weight:bold;color:#344054;vertical-align:middle}}
td.libre{{color:#98a2b3;text-align:center;vertical-align:middle}}
.clase{{background:#e8f1fb;border-left:4px solid #1f5b91;border-radius:5px;padding:8px;margin-bottom:5px}}
.clase b,.clase span,.clase small{{display:block;margin-bottom:4px}}.clase small{{font-weight:bold;color:#8a4b12}}
@media print{{body{{background:white;margin:8mm}}button{{display:none}}table{{page-break-inside:avoid}}}}
</style></head><body><button onclick="window.print()">Imprimir o guardar como PDF</button>
<h1>{html.escape(titulo)}</h1><div class="sub">{html.escape(subtitulo)}</div>
<table><thead><tr><th>HORA</th>{encabezados}</tr></thead><tbody>{''.join(filas)}</tbody></table>
</body></html>"""
        carpeta = DATA.parent / "horarios_exportados"
        carpeta.mkdir(parents=True, exist_ok=True)
        destino = carpeta / "horario_semanal.html"
        destino.write_text(documento, encoding="utf-8")
        webbrowser.open(destino.resolve().as_uri())

    @staticmethod
    def _tabla(parent, columnas, anchos, filas):
        tabla = ttk.Treeview(parent, columns=tuple(columnas), show="headings", height=filas)
        for columna, ancho in zip(columnas, anchos):
            tabla.heading(columna, text=columna)
            tabla.column(columna, width=ancho, anchor="center")
        tabla.pack(fill="both", expand=True, padx=12, pady=(12, 0))
        return tabla

    def _asignar_profesor(self):
        materia = self._objeto_combo(self.cmb_materia_prof, self.materias, lambda o: f"{o.codigo} - {o.nombre}")
        profesor = self._objeto_combo(self.cmb_profesor, self.profesores, lambda o: f"{o.nombre} {o.apellido}")
        if not materia or not profesor:
            messagebox.showwarning("Faltan datos", "Selecciona una materia y un profesor."); return
        try:
            materia.asignar_profesor(profesor)
        except ValueError as error:
            messagebox.showerror("No se pudo asignar", str(error))
            return
        self._registrar_cambio("Asignación", "Materia-Profesor", f"{materia.nombre} ← {profesor.nombre}", Materia, "asignar_profesor", "Se cambió el docente responsable")

    def _asignar_profesor_materias(self):
        """Asigna un docente a varias materias seleccionadas en una sola operación."""
        profesor = self._objeto_combo(
            self.cmb_profesor, self.profesores,
            lambda o: f"{o.nombre} {o.apellido}"
        )
        indices = self.lista_materias_prof.curselection()
        if profesor is None or not indices:
            messagebox.showwarning(
                "Faltan datos",
                "Selecciona un profesor y al menos una materia."
            )
            return

        materias_semestre = self._materias_del_semestre(self.cmb_nivel_prof)
        materias = [materias_semestre[i] for i in indices]
        bloqueadas = [
            m.nombre for m in materias
            if m.horarios and m.profesor is not profesor
        ]
        if bloqueadas:
            messagebox.showwarning(
                "No se puede cambiar el docente",
                "Primero libera los horarios de estas materias:\n"
                + "\n".join(bloqueadas)
            )
            return

        if not messagebox.askyesno(
            "Confirmar asignación",
            f"¿Asignar a {profesor.nombre} {profesor.apellido} "
            f"{len(materias)} materia(s)?"
        ):
            return

        for materia in materias:
            materia.asignar_profesor(profesor)
            self._sincronizar_materia_en_grupos(materia)

        nombres = ", ".join(m.nombre for m in materias)
        self._registrar_cambio(
            "Asignación grupal", "Materias-Profesor",
            f"{profesor.nombre} {profesor.apellido}: {nombres}",
            Materia, "asignar_profesor",
            f"Se asignó un mismo docente a {len(materias)} materias"
        )
        messagebox.showinfo(
            "Asignación completada",
            f"Se asignaron {len(materias)} materias a "
            f"{profesor.nombre} {profesor.apellido}."
        )

    def _sugerir_profesor_materia(self, _evento=None):
        """Selecciona automáticamente al docente responsable de la materia."""
        materia = self._objeto_combo(
            self.cmb_materia_h, self.materias,
            lambda o: f"{o.codigo} - {o.nombre}"
        )
        if materia is not None and materia.profesor is not None:
            self.cmb_profesor_h.set(
                f"{materia.profesor.nombre} {materia.profesor.apellido}"
            )

    def _asignar_horario(self):
        horario = self._objeto_combo(self.cmb_horario, [h for h in self.horarios if h.estado == "Libre"], str)
        materia = self._objeto_combo(self.cmb_materia_h, self.materias, lambda o: f"{o.codigo} - {o.nombre}")
        profesor = self._objeto_combo(self.cmb_profesor_h, self.profesores, lambda o: f"{o.nombre} {o.apellido}")
        aula = self._objeto_combo(self.cmb_aula_h, self.aulas, lambda o: f"{o.codigo} - {o.nombre}")
        if not all((horario, materia, profesor, aula)):
            messagebox.showwarning("Faltan datos", "Selecciona horario, materia, profesor y aula."); return
        if materia.profesor is not None and materia.profesor is not profesor:
            responsable = f"{materia.profesor.nombre} {materia.profesor.apellido}"
            messagebox.showwarning(
                "Docente incorrecto",
                f"La materia {materia.nombre} está asignada a {responsable}. "
                "Selecciona ese docente para continuar."
            )
            self.cmb_profesor_h.set(responsable)
            return
        try:
            resultado = self.sistema.asignar_horario(horario, materia, profesor, aula)
            if not resultado:
                raise ValueError("No cumple las restricciones: disponibilidad del docente y del aula, docente de la materia, "
                    "tipo y capacidad del aula, y cruces de los estudiantes.")
            self._registrar_cambio("Asignación", "Horario", str(horario), SistemaAulora, "asignar_horario",
                                   "La fachada validó y asignó materia, profesor y aula")
            self._refrescar("Horarios")
            self._refrescar_relaciones()
        except ValueError as error:
            messagebox.showerror("No se pudo asignar", str(error))

    def _matricular(self):
        estudiante = self._objeto_combo(self.cmb_estudiante, self.estudiantes, lambda o: f"{o.cedula} - {o.nombre} {o.apellido}")
        materia = self._objeto_combo(self.cmb_materia_e, self.materias, lambda o: f"{o.codigo} - {o.nombre}")
        if not estudiante or not materia:
            messagebox.showwarning("Faltan datos", "Selecciona estudiante y materia."); return
        # La matrícula asigna la franja y el aula sin pasos adicionales.
        # Si pertenece a un paralelo, usa la materia y la jornada de su grupo.
        horarios = self.horarios
        grupo = next((g for g in self.grupos if estudiante in g.estudiantes), None)
        if grupo is not None:
            materia = next((m for m in grupo.materias if m.codigo == materia.codigo), materia)
            horarios = [h for h in grupo.horarios] + self._franjas_de_jornada(grupo.jornada)
        resultado = self.sistema.matricular(estudiante, materia, horarios, self.aulas)
        if resultado["pendientes"]:
            messagebox.showerror("Matrícula rechazada", resultado["pendientes"][0][1]); return
        franjas = ", ".join(f"{h.dia_semana} {h.hora_inicio}" for _, h, _ in resultado["asignados"])
        self._registrar_cambio("Matrícula", "Estudiante-Materia",
                               f"{estudiante.nombre} → {materia.nombre} | {franjas}",
                               SistemaAulora, "matricular", "Matrícula con horario asignado automáticamente")
        for _, horario, _ in resultado["asignados"]:
            if horario not in self.horarios:
                self.horarios.append(horario)
        self._guardar()
        self._refrescar("Horarios")
        self._refrescar_relaciones()
        self._ver_horario()

    def _editar_asignacion_grupo(self):
        """Edita día, hora, docente o aula de una clase del paralelo."""
        grupo = next((g for g in self.grupos if g.nombre == self.cmb_grupo.get()), None)
        if grupo is None:
            messagebox.showwarning("Falta grupo", "Selecciona un paralelo.")
            return
        asignaciones = [h for h in grupo.horarios if h.estado == "Asignado" and h.materia]
        if not asignaciones:
            messagebox.showinfo("Sin clases", "Primero genera el horario de este paralelo.")
            return

        ventana = tk.Toplevel(self)
        ventana.title("Editar asignaciones - " + grupo.nombre)
        ventana.geometry("900x590")
        ventana.minsize(760, 480)
        ttk.Label(ventana, text="Editar horario de " + grupo.nombre,
                  font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=14, pady=12)
        columnas = ("dia", "hora", "materia", "profesor", "aula")
        tabla = ttk.Treeview(ventana, columns=columnas, show="headings", height=9)
        for col, titulo, ancho in (
            ("dia", "Día", 90), ("hora", "Hora", 110),
            ("materia", "Materia", 250), ("profesor", "Profesor", 190),
            ("aula", "Aula", 130)
        ):
            tabla.heading(col, text=titulo)
            tabla.column(col, width=ancho, anchor="w")
        tabla.pack(fill="both", expand=True, padx=14, pady=(0, 12))
        por_id = {}
        for indice, h in enumerate(asignaciones):
            iid = str(indice)
            por_id[iid] = h
            tabla.insert("", "end", iid=iid, values=(
                h.dia_semana, h.hora_inicio + "-" + h.hora_fin, h.materia.nombre,
                h.profesor.nombre + " " + h.profesor.apellido, h.aula.codigo))

        editor = ttk.LabelFrame(ventana, text="Modificar clase (el cambio de docente se aplica a toda la materia)", padding=12)
        editor.pack(fill="x", padx=14, pady=(0, 12))
        fila = ttk.Frame(editor)
        fila.pack(fill="x")
        ttk.Label(fila, text="Día").grid(row=0, column=0, sticky="w")
        dia = ttk.Combobox(fila, state="readonly", values=DIAS, width=12)
        dia.grid(row=1, column=0, padx=(0, 8), sticky="ew")
        ttk.Label(fila, text="Hora inicio").grid(row=0, column=1, sticky="w")
        inicio = ttk.Entry(fila, width=9)
        inicio.grid(row=1, column=1, padx=(0, 8), sticky="ew")
        ttk.Label(fila, text="Hora fin").grid(row=0, column=2, sticky="w")
        fin = ttk.Entry(fila, width=9)
        fin.grid(row=1, column=2, padx=(0, 8), sticky="ew")
        ttk.Label(fila, text="Docente responsable").grid(row=0, column=3, sticky="w")
        nombres_docentes = [p.nombre + " " + p.apellido for p in self.profesores]
        profesor = ttk.Combobox(fila, state="readonly", values=nombres_docentes, width=23)
        profesor.grid(row=1, column=3, padx=(0, 8), sticky="ew")
        ttk.Label(fila, text="Aula").grid(row=0, column=4, sticky="w")
        nombres_aulas = [a.codigo + " - " + a.nombre for a in self.aulas]
        aula = ttk.Combobox(fila, state="readonly", values=nombres_aulas, width=18)
        aula.grid(row=1, column=4, sticky="ew")
        for columna in range(5):
            fila.columnconfigure(columna, weight=1)
        seleccion = {"horario": None}

        def cargar(_evento=None):
            ids = tabla.selection()
            if not ids:
                return
            actual = por_id[ids[0]]
            seleccion["horario"] = actual
            dia.set(actual.dia_semana)
            inicio.delete(0, "end")
            inicio.insert(0, actual.hora_inicio)
            fin.delete(0, "end")
            fin.insert(0, actual.hora_fin)
            profesor.set(actual.profesor.nombre + " " + actual.profesor.apellido)
            aula.set(actual.aula.codigo + " - " + actual.aula.nombre)
        tabla.bind("<<TreeviewSelect>>", cargar)

        def guardar():
            actual = seleccion["horario"]
            if actual is None:
                messagebox.showwarning("Selecciona una clase", "Elige una fila.", parent=ventana)
                return
            docente = next((p for p in self.profesores
                            if p.nombre + " " + p.apellido == profesor.get()), None)
            espacio = next((a for a in self.aulas
                            if a.codigo + " - " + a.nombre == aula.get()), None)
            if not dia.get() or docente is None or espacio is None:
                messagebox.showwarning("Datos incompletos", "Completa todos los campos.", parent=ventana)
                return
            try:
                correcto = self.sistema.editar_horario(
                    actual, dia.get(), inicio.get().strip(), fin.get().strip(), docente, espacio)
                if not correcto:
                    messagebox.showerror("Cambio rechazado",
                        "Hay un conflicto o se incumple una regla. La asignación anterior se conservó.",
                        parent=ventana)
                    return
                self._registrar_cambio("Edición manual", "Horario",
                    grupo.nombre + " | " + actual.materia.nombre + " | " + str(actual),
                    SistemaAulora, "editar_horario",
                    "Cambio validado de día, hora, docente o aula")
                self._guardar()
                for iid, h in por_id.items():
                    tabla.item(iid, values=(
                        h.dia_semana, h.hora_inicio + "-" + h.hora_fin, h.materia.nombre,
                        h.profesor.nombre + " " + h.profesor.apellido, h.aula.codigo))
                self._refrescar("Horarios")
                self._refrescar_relaciones()
                self._refrescar_historial()
                messagebox.showinfo("Guardado", "La asignación se actualizó correctamente.", parent=ventana)
            except (ValueError, RuntimeError) as error:
                messagebox.showerror("No se pudo editar", str(error), parent=ventana)

        ttk.Button(editor, text="Guardar cambios y validar", command=guardar).pack(anchor="e", pady=(10, 0))
        tabla.selection_set("0")
        cargar()

    def _generar_horario_automatico(self):
        """Genera el horario del paralelo seleccionado, no de un estudiante."""
        grupo = next(
            (g for g in self.grupos if g.nombre == self.cmb_grupo.get()), None
        )
        if grupo is None:
            messagebox.showwarning("Falta grupo", "Selecciona semestre y paralelo.")
            return

        franjas = self._franjas_de_jornada(grupo.jornada)

        resultado = self.sistema.generar_horario_grupo(grupo, franjas, self.aulas)
        for materia, horario, aula in resultado["asignados"]:
            self._registrar_cambio(
                "Generación por paralelo", "Horario",
                f"{grupo.nombre} | {materia.nombre} | {horario} | {aula.nombre}",
                SistemaAulora, "generar_horario_grupo",
                f"Horario grupal para {len(grupo.estudiantes)} estudiantes"
            )
        self._sincronizar_horarios()
        self._guardar()
        self._refrescar("Horarios")
        self._refrescar_relaciones()
        self._refrescar_inicio()
        if not resultado["asignados"] and not resultado["pendientes"]:
            messagebox.showinfo(
                "Horario completo",
                f"{grupo.nombre} ya tiene su horario: {len(grupo.horarios)} clases.")
            return
        detalle = "\n".join(
            f"- {materia.nombre if materia else 'Grupo'}: {motivo}"
            for materia, motivo in resultado["pendientes"]
        )
        aulas = sorted({
            f"{franja.aula.codigo} - {franja.aula.nombre}"
            for _, franja, _ in resultado["asignados"] if franja.aula
        })
        docentes = sorted({
            f"{materia.nombre}: {materia.profesor.nombre} {materia.profesor.apellido}"
            for materia, _, _ in resultado["asignados"] if materia.profesor
        })
        mensaje = (
            f"Grupo: {grupo.nombre}\n"
            f"Jornada: {grupo.jornada}\n"
            f"Estudiantes: {len(grupo.estudiantes)}\n"
            f"Franjas asignadas: {len(resultado['asignados'])}\n"
            f"Materias pendientes: {len(resultado['pendientes'])}"
        )
        if aulas:
            mensaje += "\n\nAulas seleccionadas:\n" + "\n".join(aulas)
        if docentes:
            mensaje += "\n\nDocentes responsables:\n" + "\n".join(docentes)
        if detalle:
            mensaje += "\n\nPendientes:\n" + detalle
        messagebox.showinfo("Resultado de generación", mensaje)

    def _generar_todos_horarios(self):
        """Genera secuencialmente todos los paralelos compartiendo docentes y aulas."""
        if not self.grupos:
            messagebox.showwarning("Sin grupos", "Primero registra o carga los grupos académicos.")
            return
        if not messagebox.askyesno(
            "Generación integral",
            f"Se procesarán {len(self.grupos)} paralelos en orden. "
            "Docentes y aulas serán recursos compartidos y se validarán sus cruces. "
            "¿Continuar?"
        ):
            return

        total_asignados = 0
        total_pendientes = 0
        resumen = []
        for grupo in sorted(self.grupos, key=lambda g: (g.nivel, g.paralelo)):
            franjas = self._franjas_de_jornada(grupo.jornada)
            resultado = self.sistema.generar_horario_grupo(grupo, franjas, self.aulas)
            # Sincroniza inmediatamente para que el siguiente paralelo reciba
            # identificadores nuevos y vea las reservas compartidas.
            self._sincronizar_horarios()
            asignados = len(resultado["asignados"])
            pendientes = len(resultado["pendientes"])
            total_asignados += asignados
            total_pendientes += pendientes
            resumen.append(
                f"{grupo.nivel}° {grupo.paralelo}: {asignados} clases, "
                f"{pendientes} pendientes"
            )
            if asignados:
                self._registrar_cambio(
                    "Generación integral", "Grupo académico",
                    grupo.nombre, SistemaAulora, "generar_horario_grupo",
                    f"{asignados} clases asignadas; {pendientes} pendientes"
                )

        self._sincronizar_horarios()
        self._guardar()
        self._refrescar("Horarios")
        self._refrescar_relaciones()
        self._refrescar_inicio()

        detalle = "\n".join(resumen)
        messagebox.showinfo(
            "Resultado de generación integral",
            f"Paralelos procesados: {len(self.grupos)}\n"
            f"Clases asignadas: {total_asignados}\n"
            f"Materias pendientes: {total_pendientes}\n\n"
            f"Detalle por paralelo:\n{detalle}"
        )

    def _crear_historial(self):
        frame = self.paginas["Historial"]
        self._encabezado_pagina(
            frame, "Registro de cambios",
            "Trazabilidad de las operaciones realizadas en el sistema"
        )
        tabla_frame = tk.Frame(frame, bg="white", padx=10, pady=10)
        tabla_frame.pack(fill="both", expand=True, padx=22, pady=(0, 20))
        cols = ("accion", "entidad", "registro", "archivo", "lineas", "detalle")
        self.tabla_historial = ttk.Treeview(
            tabla_frame, columns=cols, show="headings"
        )
        for c, ancho in zip(cols, (105, 120, 180, 210, 110, 300)):
            self.tabla_historial.heading(c, text=c.title())
            self.tabla_historial.column(c, width=ancho, anchor="w")
        self.tabla_historial.pack(fill="both", expand=True)

    def _refrescar_historial(self):
        if not hasattr(self, "tabla_historial"):
            return
        self.tabla_historial.delete(*self.tabla_historial.get_children())
        for item in self.historial:
            self.tabla_historial.insert("", "end", values=tuple(item.get(k, "") for k in
                ("accion", "entidad", "registro", "archivo", "lineas", "detalle")))


if __name__ == "__main__":
    AuloraApp().mainloop()
"""Interfaz gráfica de administración para AULORA.

Ejecutar desde la raíz del proyecto: python interfaz.py
La aplicación administra datos en memoria y guarda el estado local en data/aulora_v2.pkl.
El panel de cambios muestra el archivo y las líneas de código responsables de cada operación;
no modifica automáticamente el código fuente del programa.
"""
from __future__ import annotations

import inspect
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk, simpledialog

from modelos import Aula, Carrera, Estudiante, Horario, Materia, Profesor, GrupoAcademico
from modelos.horario import DIAS
from modelos.tutoria import HorarioTutoria
from servicios import FabricaHorarios, SistemaAulora
from servicios.entorno_demo import ServicioEntornoDemo
from servicios.persistencia import AlmacenLocal
from servicios.reglas_jornada import JORNADAS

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


class AuloraApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("AULORA | Administración académica")
        self.geometry("1280x800")
        self.minsize(980, 640)
        self.configure(bg="#0B1120")

        self.carreras, self.materias = [], []
        self.profesores, self.aulas, self.estudiantes, self.horarios = [], [], [], []
        self.grupos = []
        self.reservas = []
        self.historial = []
        self.fabrica = FabricaHorarios()
        self.sistema = SistemaAulora()

        self._cargar()
        self.sistema.preparar_aulas_tutoria(self.aulas)
        self._estilos()
        self._construir()
        self._refrescar_todo()

    def _estilos(self):
        """Tema AULORA: superficies oscuras, contraste y acentos eléctricos."""
        fondo, tarjeta, borde = "#0B1120", "#151F32", "#293A54"
        texto, suave, acento = "#E5EFFD", "#9DAFC8", "#55D6FF"
        campo, azul = "#10192B", "#245FC8"
        self.option_add("*Font", ("Segoe UI", 10))
        for patron, valor in {
            "*background": tarjeta, "*foreground": texto,
            "*activeBackground": "#324B6E", "*activeForeground": texto,
            "*selectBackground": azul, "*selectForeground": "#FFFFFF",
            "*highlightBackground": borde, "*highlightColor": acento,
            "*insertBackground": texto,
            "*Button.background": "#233550", "*Button.relief": "flat",
            "*Button.borderWidth": 0, "*Button.highlightThickness": 0,
            "*Button.cursor": "hand2", "*Button.font": ("Segoe UI", 10, "bold"),
            "*Listbox.background": campo, "*Listbox.foreground": texto,
            "*Listbox.selectBackground": azul, "*Listbox.selectForeground": "#FFFFFF",
            "*Listbox.relief": "flat", "*Listbox.borderWidth": 0,
            "*Listbox.highlightThickness": 1,
            "*TCombobox*Listbox.background": campo,
            "*TCombobox*Listbox.foreground": texto,
        }.items():
            self.option_add(patron, valor)
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background=tarjeta, foreground=texto,
                        font=("Segoe UI", 10), bordercolor=borde,
                        lightcolor=borde, darkcolor=borde, troughcolor=campo,
                        focuscolor=acento)
        style.configure("TFrame", background=tarjeta)
        style.configure("TLabel", background=tarjeta, foreground=texto)
        style.configure("Title.TLabel", font=("Segoe UI", 22, "bold"), foreground=texto)
        style.configure("Sub.TLabel", foreground=suave)
        style.configure("TButton", background="#233550", foreground=texto,
                        borderwidth=0, relief="flat", padding=(14, 9),
                        font=("Segoe UI", 10, "bold"))
        style.map("TButton", background=[("disabled", borde), ("pressed", azul), ("active", "#324B6E")],
                  foreground=[("disabled", suave)])
        style.configure("Primary.TButton", background=azul, foreground="white")
        style.map("Primary.TButton", background=[("disabled", borde), ("active", "#3477E4")])
        for nombre in ("TEntry", "TCombobox"):
            style.configure(nombre, fieldbackground=campo, background=campo,
                            foreground=texto, insertcolor=texto, arrowcolor=acento,
                            padding=(9, 6), borderwidth=1)
            style.map(nombre, fieldbackground=[("disabled", borde), ("readonly", campo)],
                      foreground=[("disabled", suave), ("readonly", texto)],
                      bordercolor=[("focus", acento)],
                      selectbackground=[("!disabled", azul)], selectforeground=[("!disabled", "white")])
        style.configure("TNotebook", background=fondo, borderwidth=0, tabmargins=(0, 0, 0, 8))
        style.configure("TNotebook.Tab", background=tarjeta, foreground=suave,
                        padding=(18, 11), font=("Segoe UI", 10, "bold"), borderwidth=0)
        style.map("TNotebook.Tab", background=[("selected", azul), ("active", "#233550")],
                  foreground=[("selected", "white"), ("active", texto)],
                  padding=[("selected", (18, 11))],
                  lightcolor=[("selected", azul), ("!selected", tarjeta)],
                  bordercolor=[("selected", azul), ("!selected", tarjeta)])
        style.configure("TLabelframe", background=tarjeta, bordercolor=borde, relief="solid", borderwidth=1)
        style.configure("TLabelframe.Label", background=tarjeta, foreground=acento,
                        font=("Segoe UI", 11, "bold"))
        style.configure("Treeview", background=campo, fieldbackground=campo,
                        foreground=texto, borderwidth=0, rowheight=34, font=("Segoe UI", 10))
        style.map("Treeview", background=[("selected", azul)], foreground=[("selected", "white")])
        style.configure("Treeview.Heading", background="#233550", foreground=texto,
                        borderwidth=0, relief="flat", padding=(8, 10), font=("Segoe UI", 9, "bold"))
        style.map("Treeview.Heading", background=[("active", "#324B6E")])
        for nombre in ("Vertical.TScrollbar", "Horizontal.TScrollbar"):
            style.configure(nombre, background="#324B6E", troughcolor=campo,
                            bordercolor=campo, arrowcolor=suave, gripcount=0, borderwidth=0)
            style.map(nombre, background=[("active", azul)])
        style.configure("TSeparator", background=borde)

    def _cargar(self):
        if DATA.exists():
            try:
                datos = AlmacenLocal.cargar(DATA)
                for nombre in ("carreras", "materias", "profesores", "aulas",
                               "estudiantes", "horarios", "historial", "grupos", "reservas"):
                    setattr(self, nombre, datos.get(nombre, []))
                self._sincronizar_horarios()
            except Exception:
                messagebox.showwarning("Datos", "No se pudieron cargar los datos guardados. Se iniciará vacío.")
                return
            try:
                self.sistema.sincronizar_materias_paralelos(self.carreras, self.grupos, self.materias)
            except ValueError as error:
                messagebox.showwarning("Sincronización de materias", str(error))

    def _guardar(self):
        DATA.parent.mkdir(parents=True, exist_ok=True)
        datos = {n: getattr(self, n) for n in (
            "carreras", "materias", "profesores", "aulas",
            "estudiantes", "horarios", "historial", "grupos", "reservas")}
        AlmacenLocal.guardar(DATA, datos)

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
        principal = tk.Frame(self, bg="#0B1120")
        principal.pack(fill="both", expand=True)

        lateral = tk.Frame(principal, bg="#10192B", width=220)
        lateral.pack(side="left", fill="y")
        lateral.pack_propagate(False)

        marca = tk.Frame(lateral, bg="#10192B")
        marca.pack(fill="x", padx=18, pady=(26, 24))
        logo = tk.Canvas(marca, width=38, height=38, bg="#10192B", highlightthickness=0)
        logo.pack(side="left", padx=(0, 10))
        logo.create_polygon(19, 2, 36, 12, 36, 26, 19, 36, 2, 26, 2, 12,
                            fill="#245FC8", outline="#55D6FF", width=1)
        logo.create_line(10, 26, 19, 10, 28, 26, fill="white", width=2)
        logo.create_line(15, 21, 23, 21, fill="white", width=2)
        nombre_marca = tk.Frame(marca, bg="#10192B")
        nombre_marca.pack(side="left")
        tk.Label(nombre_marca, text="AULORA", bg="#10192B", fg="#E5EFFD",
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(nombre_marca, text="GESTIÓN ACADÉMICA", bg="#10192B", fg="#91A4C2",
                 font=("Segoe UI", 7, "bold")).pack(anchor="w")
        tk.Frame(lateral, bg="#293A54", height=1).pack(fill="x", padx=18, pady=(0, 18))
        tk.Label(lateral, text="ESPACIO DE TRABAJO", bg="#10192B", fg="#91A4C2",
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=20, pady=(0, 8))

        self.contenido = tk.Frame(principal, bg="#0B1120")
        self.contenido.pack(side="right", fill="both", expand=True)

        self.paginas = {}
        self.vistas = {}
        nombres = ["Inicio", "Registros", *CAMPOS.keys(), "Asignaciones", "Historial"]
        menu_principal = ["Inicio", "Registros", "Asignaciones", "Historial"]
        for nombre in nombres:
            pagina = tk.Frame(self.contenido, bg="#0B1120")
            self.paginas[nombre] = pagina

        self.botones_menu = {}
        iconos = {"Inicio": "⌂", "Registros": "▤", "Asignaciones": "▦", "Historial": "◷"}
        for nombre in menu_principal:
            boton = tk.Button(
                lateral, text=f"{iconos[nombre]}    {nombre}",
                command=lambda n=nombre: self._mostrar_pagina(n),
                anchor="w", relief="flat", bd=0,
                bg="#10192B", fg="#B0C0D7", activebackground="#233B60",
                activeforeground="white", font=("Segoe UI", 11, "bold"),
                padx=15, pady=12, cursor="hand2"
            )
            boton.pack(fill="x", padx=12, pady=3)
            self.botones_menu[nombre] = boton
        pie = tk.Frame(lateral, bg="#10192B")
        pie.pack(side="bottom", fill="x", padx=18, pady=22)
        tk.Frame(pie, bg="#293A54", height=1).pack(fill="x", pady=(0, 12))
        tk.Label(pie, text="●  Sistema académico", bg="#10192B", fg="#55D6FF",
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        tk.Label(pie, text="ULEAM  /  AULORA", bg="#10192B", fg="#91A4C2",
                 font=("Segoe UI", 8)).pack(anchor="w", pady=(6, 0))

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
        activo = "Registros" if nombre in CAMPOS else nombre
        for clave, boton in self.botones_menu.items():
            boton.configure(bg="#233B60" if clave == activo else "#10192B",
                            fg="#55D6FF" if clave == activo else "#B0C0D7")
        if nombre == "Inicio":
            self._refrescar_inicio()

    def _ir_a_asignaciones(self, indice=0):
        """Abre Asignaciones directamente en la etapa solicitada."""
        self._mostrar_pagina("Asignaciones")
        notebook = getattr(self, "notebook_asignaciones", None)
        if notebook is not None:
            notebook.select(max(0, min(indice, len(notebook.tabs()) - 1)))

    def _encabezado_pagina(self, parent, titulo, descripcion):
        encabezado = tk.Frame(parent, bg="#0B1120")
        encabezado.pack(fill="x", padx=26, pady=(24, 16))
        tk.Label(encabezado, text="AULORA  /  ADMINISTRACIÓN ACADÉMICA",
                 bg="#0B1120", fg="#55D6FF", font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(encabezado, text=titulo, bg="#0B1120", fg="#E5EFFD",
                 font=("Segoe UI", 25, "bold")).pack(anchor="w", pady=(4, 2))
        subtitulo = tk.Label(encabezado, text=descripcion, bg="#0B1120", fg="#9DAFC8",
                            font=("Segoe UI", 10), justify="left", anchor="w")
        subtitulo.pack(fill="x")
        encabezado.bind("<Configure>", lambda e: subtitulo.configure(wraplength=max(260, e.width-8)))

    def _crear_inicio(self):
        """Panel principal desplazable con accesos directos a cada flujo."""
        pagina = self.paginas["Inicio"]
        canvas = tk.Canvas(pagina, bg="#0B1120", highlightthickness=0, borderwidth=0)
        barra = ttk.Scrollbar(pagina, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        frame = tk.Frame(canvas, bg="#0B1120")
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
        self._encabezado_pagina(
            frame, "Bienvenido a AULORA",
            "Sistema para registrar información académica y organizar horarios."
        )

        indicadores = tk.Frame(frame, bg="#0B1120")
        indicadores.pack(fill="x", padx=22, pady=(0, 10))
        self.indicadores = {}
        for indice, (clave, titulo, sigla) in enumerate((
            ("estudiantes", "Estudiantes", "ES"), ("profesores", "Profesores", "PR"),
            ("materias", "Materias", "MA"), ("aulas", "Aulas", "AU"),
            ("horarios_libres", "Horarios libres", "HL"),
            ("horarios_asignados", "Horarios asignados", "HA")
        )):
            tarjeta = tk.Frame(indicadores, bg="#151F32", highlightbackground="#293A54",
                               highlightthickness=1, padx=16, pady=12)
            tarjeta.grid(row=indice // 3, column=indice % 3, sticky="nsew", padx=4, pady=4)
            indicadores.columnconfigure(indice % 3, weight=1, uniform="metricas")
            tk.Label(tarjeta, text=sigla, bg="#233550", fg="#55D6FF",
                     font=("Segoe UI", 9, "bold"), padx=7, pady=5).pack(side="right", anchor="n")
            tk.Label(tarjeta, text=titulo, bg="#151F32", fg="#9DAFC8",
                     font=("Segoe UI", 9)).pack(anchor="w")
            valor = tk.Label(tarjeta, text="0", bg="#151F32", fg="#E5EFFD",
                             font=("Segoe UI", 24, "bold"))
            valor.pack(anchor="w", pady=(1, 0))
            self.indicadores[clave] = valor

        guia = tk.Frame(frame, bg="#151F32", highlightbackground="#293A54",
                        highlightthickness=1, padx=18, pady=14)
        guia.pack(fill="x", padx=26, pady=(0, 12))
        tk.Label(guia, text="Flujo de trabajo", bg="#151F32", fg="#E5EFFD",
                 font=("Segoe UI", 15, "bold")).pack(anchor="w")
        tk.Label(guia, text="Configura la información y genera horarios en tres etapas.",
                 bg="#151F32", fg="#9DAFC8", font=("Segoe UI", 9)).pack(anchor="w", pady=(2, 9))
        pasos = [
            ("01", "Registrar información", "Carreras, materias, docentes, aulas y estudiantes.", "Registros", None),
            ("02", "Preparar asignaciones", "Relaciona materias y docentes; define la disponibilidad.", "Asignaciones", 0),
            ("03", "Generar horarios", "Organiza horarios por semestre, paralelo y jornada.", "Asignaciones", 1),
        ]
        for numero, titulo, descripcion, destino, etapa in pasos:
            fila = tk.Frame(guia, bg="#10192B", padx=12, pady=8)
            fila.pack(fill="x", pady=3)
            tk.Label(fila, text=numero, bg="#233550", fg="#55D6FF", font=("Segoe UI", 11, "bold"),
                     padx=8, pady=6).pack(side="left", padx=(0, 12))
            tk.Button(fila, text="Abrir  ›", command=lambda n=destino, p=etapa: self._ir_a_asignaciones(p) if p is not None else self._mostrar_pagina(n),
                      bg="#245FC8", fg="white", activebackground="#3477E4", padx=14, pady=6).pack(side="right")
            texto = tk.Frame(fila, bg="#10192B")
            texto.pack(side="left", fill="x", expand=True)
            tk.Label(texto, text=titulo, bg="#10192B", fg="#E5EFFD", font=("Segoe UI", 10, "bold")).pack(anchor="w")
            leyenda = tk.Label(texto, text=descripcion, bg="#10192B", fg="#9DAFC8", font=("Segoe UI", 9), justify="left")
            leyenda.pack(anchor="w")
            texto.bind("<Configure>", lambda e, w=leyenda: w.configure(wraplength=max(150, e.width-8)))
        accesos = tk.Frame(frame, bg="#0B1120")
        accesos.pack(fill="x", padx=26, pady=(0, 12))
        ttk.Button(accesos, text="Consultar horarios", command=lambda: self._ir_a_asignaciones(2)).pack(side="left", padx=(0, 8))
        ttk.Button(accesos, text="Historial de cambios", command=lambda: self._mostrar_pagina("Historial")).pack(side="left")
        demo = tk.Frame(frame, bg="#151F32", highlightbackground="#293A54", highlightthickness=1, padx=16, pady=12)
        demo.pack(fill="x", padx=26, pady=(0, 20))
        ttk.Button(demo, text="Cargar datos de demostración", command=self._cargar_datos_demo).pack(side="right")
        tk.Label(demo, text="Entorno de demostración", bg="#151F32", fg="#55D6FF", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        aviso = tk.Label(demo, text="Carga la malla TI, aulas, franjas y personas ficticias sin asignaciones. Conserva los datos existentes.", bg="#151F32", fg="#9DAFC8", font=("Segoe UI", 9), justify="left")
        aviso.pack(anchor="w")
        demo.bind("<Configure>", lambda e: aviso.configure(wraplength=max(140, e.width-300)))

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
                frame, bg="#151F32", highlightbackground="#293A54",
                highlightthickness=1, padx=18, pady=14
            )
            tarjeta.pack(fill="x", padx=24, pady=7)
            tk.Label(
                tarjeta, text=titulo, bg="#151F32", fg="#E5EFFD",
                font=("Segoe UI", 11, "bold")
            ).pack(anchor="w")
            tk.Label(
                tarjeta, text=descripcion, bg="#151F32", fg="#9DAFC8",
                font=("Segoe UI", 9)
            ).pack(anchor="w", pady=(2, 8))
            fila = tk.Frame(tarjeta, bg="#151F32")
            fila.pack(fill="x")
            for destino, texto in opciones:
                tk.Button(
                    fila, text=texto,
                    command=lambda n=destino: self._mostrar_pagina(n),
                    bg="#233550", fg="#E5EFFD", activebackground="#324B6E",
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
        acciones = tk.Frame(frame, bg="#0B1120")
        acciones.pack(fill="x", padx=22, pady=(0, 10))
        tk.Button(
            acciones, text="+ Registrar",
            command=lambda n=nombre: self._formulario(n),
            bg="#245FC8", fg="white", relief="flat",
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
        if nombre == "Materias":
            tk.Button(
                acciones, text="Vincular a carrera", command=self._abrir_vinculacion_materias,
                relief="flat", padx=14, pady=8, cursor="hand2"
            ).pack(side="left", padx=4)
        if nombre == "Estudiantes":
            tk.Button(
                acciones, text="Asignar carrera", command=self._inscribir_carrera,
                relief="flat", padx=14, pady=8, cursor="hand2"
            ).pack(side="left", padx=4)
            tk.Button(
                acciones, text="Matricular arrastre", command=self._abrir_matricula_arrastre,
                bg="#A66B18", fg="white", activebackground="#875512",
                activeforeground="white", relief="flat", padx=14, pady=8, cursor="hand2"
            ).pack(side="left", padx=4)
        if nombre == "Horarios":
            tk.Button(
                acciones, text="Liberar franja",
                command=self._liberar_horario, relief="flat",
                padx=14, pady=8, cursor="hand2"
            ).pack(side="left", padx=4)

        tabla_frame = tk.Frame(frame, bg="#151F32", padx=10, pady=10)
        tabla_frame.pack(fill="both", expand=True, padx=22, pady=(0, 20))
        columnas = CAMPOS[nombre]
        if nombre == "Horarios":
            columnas += ("estado", "materia", "profesor", "aula")
        tabla = ttk.Treeview(tabla_frame, columns=columnas,
                             show="headings", height=15)
        for campo in columnas:
            tabla.heading(campo, text=campo.replace("_", " ").title())
            tabla.column(campo, width=100 if nombre == "Horarios" else 150, minwidth=90, anchor="center")
        if nombre == "Horarios":
            tabla.column("materia", width=230)
            tabla.column("profesor", width=140)
        scroll = ttk.Scrollbar(tabla_frame, orient="vertical", command=tabla.yview)
        barra_x = ttk.Scrollbar(tabla_frame, orient="horizontal", command=tabla.xview)
        tabla.configure(yscrollcommand=scroll.set, xscrollcommand=barra_x.set)
        tabla.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        barra_x.grid(row=1, column=0, sticky="ew")
        tabla_frame.rowconfigure(0, weight=1)
        tabla_frame.columnconfigure(0, weight=1)
        tabla.tag_configure("par", background="#151F32")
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
        return (objeto.id_estudiante, objeto.cedula, objeto.nombre, objeto.apellido, objeto.nivel if objeto.nivel is not None else "Sin asignar")

    def _refrescar(self, nombre):
        tabla = self.vistas[nombre]["tabla"]
        tabla.delete(*tabla.get_children())
        objetos = self._coleccion(nombre)
        if nombre == "Horarios":
            # Primero las clases asignadas, luego las franjas libres.
            objetos = sorted(objetos, key=lambda h: h.estado != "Asignado")
        for i, obj in enumerate(objetos):
            tabla.insert("", "end", values=self._valores(nombre, obj), tags=("par",) if i % 2 else ())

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
        if nombre == "Estudiantes":
            campos = tuple(c for c in campos if c != "nivel")
        ventana = tk.Toplevel(self, bg="#151F32")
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
            elif campo == "horas_semanales":
                entrada.insert(0, str(Materia.HORAS_SEMANALES_POR_DEFECTO))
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
                if nombre == "Materias":
                    horas = float(datos["horas_semanales"])
                    if not horas.is_integer() or not 2 <= horas <= 40 or horas % 2:
                        raise ValueError("Las horas semanales deben ser un entero par entre 2 y 40.")
                    if objeto and int(datos["nivel"]) != objeto.nivel and any(
                            objeto in carrera.consultar_materias() for carrera in self.carreras):
                        raise ValueError("No se puede cambiar el semestre de una materia vinculada a una carrera.")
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
                        objeto.actualizar(nombre=datos["nombre"], apellido=datos["apellido"])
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
                        nuevo = Estudiante(int(datos["id_estudiante"]), datos["cedula"], datos["nombre"], datos["apellido"])
                    self._coleccion(nombre).append(nuevo)
                    clase, metodo = type(nuevo), "__init__"
                self._registrar_cambio("Actualización" if objeto else "Registro",
                                       nombre[:-1], objeto or nuevo, clase, metodo,
                                       "Datos modificados desde la interfaz")
                self._refrescar(nombre)
                self._refrescar_relaciones()
                ventana.destroy()
            except (ValueError, TypeError) as error:
                messagebox.showerror("Revisar datos", str(error), parent=ventana)

        ttk.Button(contenedor, text="Guardar cambios", command=guardar, style="Primary.TButton").grid(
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
        self.sistema.desvincular_registro_academico(objeto, self.carreras, self.grupos, self.reservas, self.estudiantes)
        self._coleccion(nombre).remove(objeto)
        if isinstance(objeto, Estudiante):
            for grupo in self.grupos:
                grupo.retirar_estudiante(objeto)
            for materia in objeto.materias:
                objeto.retirar_materia(materia)
        clase = type(objeto)
        self._registrar_cambio("Eliminación", nombre[:-1], objeto, AuloraApp, "_eliminar",
                               "Eliminación del registro de la colección")
        self._refrescar(nombre)
        self._refrescar_relaciones()

    def _motivo_en_uso(self, objeto):
        """Evita eliminar registros que dejarían referencias rotas."""
        motivo_academico = self.sistema.motivo_eliminacion_academica(objeto, self.grupos, self.reservas, self.estudiantes)
        if motivo_academico:
            return motivo_academico
        if any(objeto is r.materia or objeto is r.profesor or objeto is r.grupo.carrera for r in self.reservas):
            return "Quita primero las reservas relacionadas."
        if isinstance(objeto, Estudiante) and objeto.tutorias:
            return "Libera primero las tutorías del estudiante."
        if isinstance(objeto, Horario) and objeto.estado == "Asignado":
            return "El horario está asignado. Primero libéralo."
        if isinstance(objeto, Carrera) and any(e.carrera is objeto for e in self.estudiantes):
            return "La carrera tiene estudiantes."
        if isinstance(objeto, Materia) and (objeto.horarios or objeto.estudiantes):
            return "La materia tiene horarios o estudiantes matriculados."
        if isinstance(objeto, Profesor) and (
                objeto.horarios_asignados or any(m.profesor is objeto for m in self.materias + [m for g in self.grupos for m in g.materias])):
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
        if isinstance(horario, HorarioTutoria):
            self.horarios.remove(horario)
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
                pagina, bg="#0B1120", highlightthickness=0, borderwidth=0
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
            canvas.bind("<Map>", lambda _e: canvas.after_idle(
                lambda: canvas.itemconfigure(ventana_canvas, width=max(1, canvas.winfo_width()))))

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
            caja = tk.Frame(parent, bg="#151F32", highlightbackground="#293A54",
                            highlightthickness=1, padx=18, pady=15)
            caja.pack(fill="x", pady=7)
            tk.Label(caja, text=titulo, bg="#151F32", fg="#55D6FF",
                     font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 5))
            etiqueta = tk.Label(caja, text=descripcion, bg="#151F32", fg="#9DAFC8",
                                font=("Segoe UI", 10), justify="left", anchor="w", wraplength=620)
            etiqueta.pack(fill="x", pady=(0, 10))
            caja.bind("<Configure>", lambda e: etiqueta.configure(wraplength=max(220, e.width-40)))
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
            foreground="#9DAFC8", wraplength=690, justify="left"
        ).pack(anchor="w", pady=(0, 8))

        relacion = seccion(
            preparar, "A. Carreras y materias",
            "Selecciona una carrera y un semestre para consultar sus materias. "
            "Para vincular nuevas materias, utiliza Registros → Materias."
        )
        self.cmb_carrera = self._combo(relacion, "Carrera")
        self.cmb_carrera.bind("<<ComboboxSelected>>", self._cambiar_contexto_academico)
        ttk.Label(relacion, text="Semestre:").pack(anchor="w", pady=(7, 3))
        self.cmb_nivel_carrera = ttk.Combobox(relacion, state="readonly", width=16,
            values=[f"{n}° semestre" for n in range(1, 9)])
        self.cmb_nivel_carrera.set("1° semestre")
        self.cmb_nivel_carrera.pack(anchor="w")
        self.cmb_nivel_carrera.bind("<<ComboboxSelected>>", self._cambiar_contexto_academico)
        self.resumen_materias_carrera = ttk.Label(relacion, text="", style="Sub.TLabel")
        self.resumen_materias_carrera.pack(anchor="w", pady=(10, 5))
        lista_frame_carrera = ttk.Frame(relacion)
        lista_frame_carrera.pack(fill="x")
        self.lista_materias_carrera = ttk.Treeview(
            lista_frame_carrera, columns=("codigo", "materia"),
            show="headings", selectmode="none", height=6, takefocus=False
        )
        self.lista_materias_carrera.heading("codigo", text="Código")
        self.lista_materias_carrera.heading("materia", text="Materia")
        self.lista_materias_carrera.column("codigo", width=125, minwidth=90, stretch=False, anchor="w")
        self.lista_materias_carrera.column("materia", width=360, minwidth=100, anchor="w")
        self.lista_materias_carrera.tag_configure("par", background="#151F32")
        barra_lista_carrera = ttk.Scrollbar(lista_frame_carrera, orient="vertical",
            command=self.lista_materias_carrera.yview)
        self.lista_materias_carrera.configure(yscrollcommand=barra_lista_carrera.set)
        self.lista_materias_carrera.pack(side="left", fill="x", expand=True)
        barra_lista_carrera.pack(side="right", fill="y")

        docentes = seccion(
            preparar, "B. Docentes",
            "Usa la carrera de la sección A. Selecciona semestre, paralelo y docente; marca las materias que impartirá. Se muestra el responsable actual."
        )
        self.contexto_docentes = ttk.Label(docentes, text="", style="Sub.TLabel")
        self.contexto_docentes.pack(anchor="w", pady=(0, 5))
        self.cmb_profesor = self._combo(docentes, "Profesor")
        ttk.Label(docentes, text="Semestre:").pack(anchor="w", pady=(7, 3))
        self.cmb_nivel_prof = ttk.Combobox(docentes, state="readonly", width=12,
            values=[f"{n}° semestre" for n in range(1, 9)])
        self.cmb_nivel_prof.set("1° semestre")
        self.cmb_nivel_prof.pack(anchor="w")
        self.cmb_nivel_prof.bind("<<ComboboxSelected>>", self._actualizar_paralelos_docentes)
        self.cmb_paralelo_prof = self._combo(docentes, "Alcance de la asignación")
        self.cmb_paralelo_prof.bind("<<ComboboxSelected>>", self._filtrar_materias_prof)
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
            preparar, "C. Disponibilidad y bloques de clase",
            "Elige el paralelo y la materia. Solo se muestran bloques completos de dos horas "
            "sin cruces con el docente, los estudiantes ni otras clases del paralelo."
        )
        self.cmb_grupo_bloque = self._combo(disponibilidad, "Paralelo")
        self.cmb_grupo_bloque.bind("<<ComboboxSelected>>", self._cambiar_grupo_bloques)
        self.cmb_materia_bloque = self._combo(disponibilidad, "Materia")
        self.cmb_materia_bloque.bind("<<ComboboxSelected>>", self._actualizar_bloques)
        self.info_bloques = ttk.Label(disponibilidad, text="", wraplength=640)
        self.info_bloques.pack(anchor="w", pady=5)
        ttk.Button(disponibilidad, text="Ajustar horas semanales de esta materia", command=self._configurar_horas_bloque).pack(anchor="w", pady=(0, 4))
        self.cmb_bloque = self._combo(disponibilidad, "Bloque libre (2 horas)")
        ttk.Button(disponibilidad, text="Reservar bloque", command=self._reservar_bloque,
                   style="Primary.TButton").pack(anchor="w", pady=6)
        ttk.Label(disponibilidad, text="Reservas del paralelo (antes de generar)").pack(anchor="w", pady=(8, 4))
        marco_reservas = ttk.Frame(disponibilidad)
        marco_reservas.pack(fill="x")
        self.tabla_reservas = ttk.Treeview(marco_reservas, columns=("materia", "docente", "bloque"),
                                          show="headings", height=5, selectmode="browse")
        for c, nombre, ancho in (("materia", "Materia", 235), ("docente", "Docente", 160), ("bloque", "Bloque", 190)):
            self.tabla_reservas.heading(c, text=nombre)
            self.tabla_reservas.column(c, width=ancho, minwidth=90)
        barra_reservas = ttk.Scrollbar(marco_reservas, orient="vertical", command=self.tabla_reservas.yview)
        self.tabla_reservas.configure(yscrollcommand=barra_reservas.set)
        barra_reservas.pack(side="right", fill="y")
        self.tabla_reservas.pack(side="left", fill="both", expand=True)
        def rueda_reservas(evento):
            self.tabla_reservas.yview_scroll(-1 if evento.delta > 0 else 1, "units")
            return "break"
        self.tabla_reservas.bind("<MouseWheel>", rueda_reservas)
        self.tabla_reservas.bind("<Button-4>", lambda e: (self.tabla_reservas.yview_scroll(-1, "units"), "break")[1])
        self.tabla_reservas.bind("<Button-5>", lambda e: (self.tabla_reservas.yview_scroll(1, "units"), "break")[1])
        ttk.Button(disponibilidad, text="Quitar reserva seleccionada", command=self._quitar_reserva).pack(anchor="w", pady=6)

        inscripcion = seccion(preparar, "D. Confirmar semestre del estudiante",
            "Selecciona un estudiante registrado y confirma su carrera, semestre y paralelo. "
            "Esta información determina las materias y el docente de sus tutorías.")
        self.cmb_estudiante_nivel = self._combo(inscripcion, "Estudiante")
        self.cmb_estudiante_nivel.bind("<<ComboboxSelected>>", self._cargar_contexto_estudiante)
        self.cmb_carrera_est = self._combo(inscripcion, "Carrera")
        self.cmb_nivel_est = self._combo(inscripcion, "Semestre")
        self.cmb_nivel_est["values"] = [f"{n}° semestre" for n in range(1, 9)]
        self.cmb_paralelo_est = self._combo(inscripcion, "Paralelo · jornada")
        self.cmb_paralelo_est["values"] = [f"{p} · {j}" for p, j in GrupoAcademico.JORNADAS.items()]
        self.info_inscripcion = ttk.Label(inscripcion, text="Selecciona un estudiante.", wraplength=650)
        self.info_inscripcion.pack(anchor="w", pady=5)
        ttk.Button(inscripcion, text="Confirmar semestre y paralelo", command=self._confirmar_semestre,
                   style="Primary.TButton").pack(anchor="w", pady=6)

        # ETAPA 2: generación automática como acción principal.
        tk.Label(
            generar, text="Generación automática",
            font=("Segoe UI", 14, "bold")
        ).pack(anchor="w", pady=(2, 4))
        tk.Label(
            generar,
            text=("Genera las clases a partir de los bloques reservados en Preparar información. "
                  "El sistema elige las aulas compatibles y conserva las horas elegidas."),
            foreground="#9DAFC8", wraplength=800, justify="left"
        ).pack(anchor="w", pady=(0, 12))

        grupo = seccion(
            generar, "Generación automática del grupo",
            "Comprueba las reservas de dos horas del paralelo. Las materias incompletas "
            "quedarán pendientes; no se inventarán franjas ni se cambiarán las horas."
        )
        self.cmb_grupo = self._combo(grupo, "Semestre · paralelo · jornada")
        self.cmb_grupo.bind("<<ComboboxSelected>>", self._actualizar_resumen_generacion)
        self.resumen_generacion = ttk.Label(grupo, text="", wraplength=650, justify="left")
        self.resumen_generacion.pack(anchor="w", pady=5)
        self.tabla_generacion = ttk.Treeview(grupo, columns=("materia", "horas", "estado"), show="headings", height=6)
        for c, t, w in (("materia", "Materia", 270), ("horas", "Horas preparadas / requeridas", 180), ("estado", "Estado", 160)):
            self.tabla_generacion.heading(c, text=t)
            self.tabla_generacion.column(c, width=w, minwidth=80)
        self.tabla_generacion.pack(fill="x", pady=5)

        tk.Button(
            grupo, text="Generar horario del paralelo",
            command=self._generar_horario_automatico,
            bg="#245FC8", fg="white", activebackground="#3477E4",
            activeforeground="white", relief="flat", padx=16, pady=10,
            font=("Segoe UI", 10, "bold"), cursor="hand2"
        ).pack(anchor="w", pady=(8, 2))


        clases = seccion(generar, "Horarios generados del paralelo",
            "Selecciona una clase y bórrala si necesitas reprogramarla. Se liberará su bloque, docente y aula.")
        marco_clases = ttk.Frame(clases)
        marco_clases.pack(fill="x", pady=5)
        self.tabla_clases_generadas = ttk.Treeview(marco_clases,
            columns=("materia", "dia", "bloque", "docente", "aula"),
            show="headings", height=6, selectmode="browse")
        for c, t, w in (("materia", "Materia", 235), ("dia", "Día", 90),
                         ("bloque", "Bloque", 115), ("docente", "Docente", 150), ("aula", "Aula", 85)):
            self.tabla_clases_generadas.heading(c, text=t)
            self.tabla_clases_generadas.column(c, width=w, minwidth=65)
        barra_clases = ttk.Scrollbar(marco_clases, orient="vertical", command=self.tabla_clases_generadas.yview)
        self.tabla_clases_generadas.configure(yscrollcommand=barra_clases.set)
        self.tabla_clases_generadas.pack(side="left", fill="both", expand=True)
        barra_clases.pack(side="right", fill="y")
        def rueda_clases(evento):
            self.tabla_clases_generadas.yview_scroll(int(-evento.delta / 120), "units")
            return "break"
        self.tabla_clases_generadas.bind("<MouseWheel>", rueda_clases)
        self.btn_borrar_clase = ttk.Button(clases, text="Borrar horario seleccionado",
            command=self._borrar_clase_generada, state="disabled")
        self.btn_borrar_clase.pack(anchor="w", pady=(3, 6))
        self.tabla_clases_generadas.bind("<<TreeviewSelect>>", lambda _e:
            self.btn_borrar_clase.configure(state="normal" if self.tabla_clases_generadas.selection() else "disabled"))

        manual = seccion(generar, "Opciones manuales",
            "Asigna tutorías en la última hora de la jornada. Solo aparecen horas sin cruces y aulas exclusivas disponibles.")
        self.cmb_estudiante_t = self._combo(manual, "Estudiante")
        self.cmb_estudiante_t.bind("<<ComboboxSelected>>", self._materias_tutoria)
        self.info_estudiante_t = ttk.Label(manual, text="Selecciona un estudiante.", wraplength=650)
        self.info_estudiante_t.pack(anchor="w", pady=4)
        self.cmb_materia_t = self._combo(manual, "Materia del semestre confirmado")
        self.cmb_profesor_t = self._combo(manual, "Docente responsable de la materia")
        self.cmb_materia_t.bind("<<ComboboxSelected>>", self._docentes_tutoria)
        self.cmb_profesor_t.bind("<<ComboboxSelected>>", self._horarios_tutoria)
        self.cmb_horario_t = self._combo(manual, "Hora libre (1 hora)")
        self.cmb_horario_t.bind("<<ComboboxSelected>>", self._aulas_tutoria)
        self.info_bloques_t = ttk.Label(manual, text="", wraplength=650)
        self.info_bloques_t.pack(anchor="w", pady=3)
        self.cmb_aula_t = self._combo(manual, "Aula exclusiva de tutoría disponible")
        ttk.Button(manual, text="Asignar tutoría", command=self._asignar_tutoria, style="Primary.TButton").pack(anchor="w", pady=8)


        # ETAPA 3: tres consultas independientes, sin mezclar agendas.
        tk.Label(consultar, text="Consultar horario semanal", font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(4, 5))

        consulta_grupo = seccion(
            consultar, "A. Horario por semestre y paralelo",
            "Muestra el horario común del grupo completo. Elige carrera, semestre y paralelo."
        )
        self.cmb_nivel_consulta = self._combo(consulta_grupo, "Semestre")
        self.cmb_nivel_consulta.configure(values=[f"{n}° semestre" for n in range(1, 9)])
        self.cmb_nivel_consulta.set("1° semestre")
        self.cmb_nivel_consulta.bind("<<ComboboxSelected>>", self._actualizar_grupos_consulta)
        self.cmb_grupo_consulta = self._combo(consulta_grupo, "Paralelo")
        self.cmb_grupo_consulta.bind("<<ComboboxSelected>>", self._actualizar_consulta)
        ttk.Button(
            consulta_grupo, text="Ver horario del paralelo",
            command=self._ver_horario_grupo_desde_consulta, style="Primary.TButton"
        ).pack(anchor="w", pady=6)

        consulta = seccion(
            consultar, "B. Horario individual del estudiante",
            "Muestra únicamente las materias matriculadas por el estudiante, incluidas las repetidas o de arrastre."
        )
        self.cmb_estudiante_consulta = self._combo(consulta, "Estudiante")
        self.cmb_estudiante_consulta.bind("<<ComboboxSelected>>", self._actualizar_consulta)
        ttk.Button(
            consulta, text="Ver horario individual completo",
            command=self._ver_horario_desde_consulta
        ).pack(anchor="w", pady=6)

        consulta_docente = seccion(
            consultar, "C. Horario del docente",
            "Consulta las clases asignadas al docente, identificando el semestre y paralelo."
        )
        self.cmb_profesor_consulta = self._combo(consulta_docente, "Docente")
        self.cmb_profesor_consulta.bind("<<ComboboxSelected>>", self._actualizar_consulta)
        ttk.Button(
            consulta_docente, text="Ver horario del docente",
            command=self._ver_horario_profesor_desde_consulta
        ).pack(anchor="w", pady=6)

        for combo in (self.cmb_estudiante_consulta, self.cmb_profesor_consulta,
                      self.cmb_grupo_consulta):
            for evento_rueda in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                combo.bind(evento_rueda, lambda e, c=consultar.master: self._desplazar_consulta(e, c))

        vista = seccion(consultar, "Vista previa semanal", "La vista cambia según el tipo de consulta seleccionado.")
        self.resumen_consulta = ttk.Label(vista, text="Selecciona un paralelo, estudiante o docente.")
        self.resumen_consulta.pack(anchor="w", pady=(0, 6))
        self.preview_consulta = tk.Frame(vista, bg="#151F32")
        self.preview_consulta.pack(fill="x", expand=True)

        self.relaciones_info = tk.Label(
            frame, text="", bg="#0B1120", fg="#9DAFC8", justify="left"
        )
        self.relaciones_info.pack(anchor="w", padx=24, pady=(2, 8))

    @staticmethod
    def _resumen_arrastres(e):
        niveles = sorted({m.nivel for m in e.materias_arrastre})
        if not niveles:
            return " · SIN ARRASTRE"
        return " · ARRASTRA: " + ", ".join(f"{n}° semestre" for n in niveles)

    @classmethod
    def _etiqueta_estudiante_consulta(cls, e):
        contexto = f"{e.nivel}° {e.paralelo}" if e.nivel is not None else "Sin semestre"
        materias = len(e.materias_arrastre)
        marca = f" · {materias} MATERIA(S) PENDIENTE(S)" if materias else ""
        return f"{e.cedula} - {e.nombre} {e.apellido} · {contexto}{marca}{cls._resumen_arrastres(e)}"

    @classmethod
    def _etiqueta_estudiante(cls, e):
        contexto = f"{e.nivel}° {e.paralelo}" if e.nivel is not None else "Sin semestre"
        return f"{e.cedula} - {e.nombre} {e.apellido} · {contexto}{cls._resumen_arrastres(e)}"

    def _cargar_contexto_estudiante(self, _evento=None):
        e = self._objeto_combo(self.cmb_estudiante_nivel, self.estudiantes, self._etiqueta_estudiante)
        g = self.sistema.grupo_estudiante(e, self.grupos)
        self.cmb_carrera_est.set(f"{e.carrera.codigo} - {e.carrera.nombre}" if e and e.carrera else "")
        self.cmb_nivel_est.set(f"{e.nivel}° semestre" if e and e.nivel is not None else "")
        self.cmb_paralelo_est.set(f"{e.paralelo} · {GrupoAcademico.JORNADAS[e.paralelo]}" if e and e.paralelo in GrupoAcademico.JORNADAS else "")
        self.info_inscripcion.config(text=f"Confirmado: {g.nombre}" if g else "Sin semestre confirmado en un paralelo." if e else "Selecciona un estudiante.")

    def _confirmar_semestre(self):
        e = self._objeto_combo(self.cmb_estudiante_nivel, self.estudiantes, self._etiqueta_estudiante)
        c = self._objeto_combo(self.cmb_carrera_est, self.carreras, lambda o: f"{o.codigo} - {o.nombre}")
        try:
            nivel = int(self.cmb_nivel_est.get().split("°")[0])
            paralelo = self.cmb_paralelo_est.get().split(" · ")[0]
            g = self.sistema.confirmar_semestre(
                e, c, nivel, paralelo, self.grupos, self.reservas,
                diferir_matricula=True
            )
        except ValueError as error:
            messagebox.showwarning("Confirmar semestre", str(error))
            return
        self._registrar_cambio("Confirmación", "Estudiante-Paralelo", f"{e.nombre} {e.apellido} → {g.nombre}",
                               SistemaAulora, "confirmar_semestre", "Contexto académico confirmado")
        self.cmb_estudiante_nivel.set(self._etiqueta_estudiante(e))
        self._refrescar_todo()
        messagebox.showinfo("Semestre confirmado", g.nombre)

    def _estudiante_tutoria(self):
        return self._objeto_combo(self.cmb_estudiante_t, self.estudiantes, self._etiqueta_estudiante)

    def _materias_tutoria(self, _evento=None):
        estudiante = self._estudiante_tutoria()
        grupo = self.sistema.grupo_estudiante(estudiante, self.grupos)
        self.info_estudiante_t.config(text=grupo.nombre if grupo else
            "Confirma el semestre del estudiante en Preparar información → D." if estudiante else "Selecciona un estudiante.")
        self._mapa_materias_t = {f"{m.codigo} - {m.nombre}": m for m in self.sistema.materias_tutoria(estudiante, self.grupos)}
        self.cmb_materia_t["values"] = list(self._mapa_materias_t)
        if self.cmb_materia_t.get() not in self._mapa_materias_t:
            self.cmb_materia_t.set("")
        self._docentes_tutoria()

    def _docentes_tutoria(self, _evento=None):
        estudiante = self._estudiante_tutoria()
        materia = self._mapa_materias_t.get(self.cmb_materia_t.get())
        self._mapa_docentes_t = {f"{p.nombre} {p.apellido}": p for p in self.sistema.docentes_tutoria(estudiante, materia, self.grupos)}
        self.cmb_profesor_t["values"] = list(self._mapa_docentes_t)
        self.cmb_profesor_t.set(next(iter(self._mapa_docentes_t), ""))
        self._horarios_tutoria()

    def _contexto_tutoria(self):
        return (self._estudiante_tutoria(), self._mapa_materias_t.get(self.cmb_materia_t.get()),
                self._mapa_docentes_t.get(self.cmb_profesor_t.get()))

    def _horarios_tutoria(self, _evento=None):
        estudiante, materia, profesor = self._contexto_tutoria()
        self._mapa_horarios_t = {f"{h.dia_semana} {h.hora_inicio} - {h.hora_fin}": h for h in
            self.sistema.horarios_tutoria(estudiante, materia, profesor, self.horarios, self.aulas, self.reservas, self.grupos)}
        self.cmb_horario_t["values"] = list(self._mapa_horarios_t)
        self.cmb_horario_t.set("")
        self.info_bloques_t.config(text=f"{len(self._mapa_horarios_t)} horas de tutoría libres de conflictos. Confirma la disponibilidad del docente al asignar." if profesor else "Selecciona una materia con docente asignado.")
        self._aulas_tutoria()

    def _confirmar_disponibilidad_tutoria(self):
        e, m, p = self._contexto_tutoria()
        opciones = {f"{h.dia_semana} {h.hora_inicio} - {h.hora_fin}": h for h in
            self.sistema.bloques_tutoria_por_confirmar(e, m, p, self.horarios, self.aulas, self.reservas, self.grupos)}
        if not opciones:
            messagebox.showinfo("Disponibilidad", "No hay otras horas libres por confirmar para esta selección.")
            return
        ventana = tk.Toplevel(self, bg="#151F32")
        ventana.title("Confirmar disponibilidad para tutoría")
        ventana.transient(self)
        ventana.grab_set()
        panel = ttk.Frame(ventana, padding=18)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text="Confirma una hora libre solo si el docente acepta atender la tutoría.", wraplength=440).pack(anchor="w")
        combo = self._combo(panel, "Bloque libre por confirmar")
        combo["values"] = list(opciones)
        def confirmar():
            h = opciones.get(combo.get())
            if h is None:
                return
            try:
                self.sistema.confirmar_disponibilidad_tutoria(e, m, p, h, self.horarios, self.aulas, self.reservas, self.grupos)
            except ValueError as error:
                messagebox.showwarning("Disponibilidad", str(error), parent=ventana)
                return
            self._registrar_cambio("Disponibilidad", "Docente", f"{p.nombre} {p.apellido} · {combo.get()}", SistemaAulora,
                "confirmar_disponibilidad_tutoria", "Disponibilidad para tutoría confirmada")
            ventana.destroy()
            self._horarios_tutoria()
        ttk.Button(panel, text="Confirmar disponibilidad", command=confirmar, style="Primary.TButton").pack(anchor="w", pady=6)

    def _aulas_tutoria(self, _evento=None):
        estudiante, materia, profesor = self._contexto_tutoria()
        horario = self._mapa_horarios_t.get(self.cmb_horario_t.get())
        self._mapa_aulas_t = {f"{a.codigo} - {a.nombre}": a for a in
            self.sistema.aulas_tutoria(estudiante, materia, profesor, horario, self.aulas, self.reservas, self.grupos)}
        self.cmb_aula_t["values"] = list(self._mapa_aulas_t)
        self.cmb_aula_t.set("")

    def _asignar_tutoria(self):
        estudiante, materia, profesor = self._contexto_tutoria()
        horario = self._mapa_horarios_t.get(self.cmb_horario_t.get())
        aula = self._mapa_aulas_t.get(self.cmb_aula_t.get())
        if not all((estudiante, materia, profesor, horario, aula)):
            messagebox.showinfo("Tutoría", "Selecciona todos los campos.")
            return
        if not profesor.consultar_disponibilidad(horario) and not messagebox.askyesno(
                "Confirmar disponibilidad", f"¿{profesor.nombre} {profesor.apellido} acepta atender la tutoría el {horario.dia_semana} de {horario.hora_inicio} a {horario.hora_fin}?"):
            return
        try:
            clase = self.sistema.asignar_tutoria(estudiante, materia, profesor, horario, aula, self.horarios, self.aulas, self.reservas, self.grupos)
        except ValueError as error:
            messagebox.showwarning("Tutoría", str(error))
            self._horarios_tutoria()
            return
        self._registrar_cambio("Tutoría", "Horario", f"{estudiante.nombre} {estudiante.apellido} · {clase}", SistemaAulora, "asignar_tutoria", "Tutoría individual")
        self._refrescar_todo()
        messagebox.showinfo("Tutoría", "Tutoría asignada correctamente.")

    @staticmethod
    def _desplazar_consulta(evento, canvas):
        """Desplaza la consulta sin activar el cambio nativo de TCombobox."""
        if getattr(evento, "num", None) in (4, 5):
            pasos = -1 if evento.num == 4 else 1
        else:
            delta = evento.delta
            pasos = (-1 if delta > 0 else 1) * max(1, abs(delta) // 120) if delta else 0
        if pasos:
            canvas.yview_scroll(pasos, "units")
        return "break"

    def _actualizar_grupos_consulta(self, _evento=None):
        nivel = int(self.cmb_nivel_consulta.get().split("°")[0]) if self.cmb_nivel_consulta.get() else 1
        carrera = self._carrera_actual()
        grupos = sorted(
            (g for g in self.grupos if g.carrera is carrera and g.nivel == nivel),
            key=lambda g: g.paralelo
        )
        opciones = [g.nombre for g in grupos]
        self.cmb_grupo_consulta["values"] = opciones
        if self.cmb_grupo_consulta.get() not in opciones:
            self.cmb_grupo_consulta.set(opciones[0] if opciones else "")
        self._actualizar_consulta()

    def _grupo_seleccionado_consulta(self):
        return next((g for g in self.grupos if g.nombre == self.cmb_grupo_consulta.get()
                     and g.nivel == int(self.cmb_nivel_consulta.get().split("°")[0])), None)

    def _actualizar_consulta(self, evento=None):
        estudiante = self._objeto_combo(
            self.cmb_estudiante_consulta, self.estudiantes,
            self._etiqueta_estudiante_consulta
        )
        profesor = self._objeto_combo(
            self.cmb_profesor_consulta, self.profesores,
            lambda o: f"{o.nombre} {o.apellido}"
        )
        grupo = self._grupo_seleccionado_consulta()
        if evento is not None:
            if evento.widget is self.cmb_estudiante_consulta and estudiante:
                self.cmb_profesor_consulta.set("")
            elif evento.widget is self.cmb_profesor_consulta and profesor:
                self.cmb_estudiante_consulta.set("")
        if estudiante:
            clases = estudiante.consultar_horario()
            repitidas = len(estudiante.materias_arrastre)
            encabezado = (
                f"{estudiante.nombre} {estudiante.apellido}: {len(clases)} clases · "
                f"{sum(h.duracion_horas for h in clases):g} horas · "
                f"{repitidas} materia(s) repetida(s)"
            )
            detalle = lambda h: (
                f"{h.profesor.nombre} {h.profesor.apellido} · "
                + (
                    f"REPETIDA / ARRASTRE · {h.materia.nivel}° semestre"
                    if h.materia in estudiante.materias_arrastre else "Regular"
                )
            )
            # El alumno puede combinar su jornada regular con arrastres de otras jornadas.
            jornada = None
        elif profesor:
            clases = profesor.horarios_asignados
            encabezado = f"{profesor.nombre} {profesor.apellido}: {len(clases)} clases · {sum(h.duracion_horas for h in clases):g} horas"
            detalle = self._detalle_clase_docente
            jornada = None
        elif grupo:
            clases = [h for h in grupo.horarios if h.estado == "Asignado" and h.materia]
            encabezado = f"{grupo.nombre}: {len(clases)} clases comunes · {len(grupo.estudiantes)} estudiantes · {grupo.jornada}"
            detalle = lambda h: f"{h.profesor.nombre} {h.profesor.apellido} · Aula {h.aula.codigo if h.aula else 'Sin aula'}"
            jornada = grupo.jornada
        else:
            clases, encabezado, detalle, jornada = [], "Selecciona un paralelo, estudiante o docente.", self._detalle_clase_docente, None
        self.resumen_consulta.config(text=encabezado)
        for hijo in self.preview_consulta.winfo_children():
            hijo.destroy()
        if estudiante or profesor or grupo:
            self._dibujar_calendario(
                self.preview_consulta, clases=clases, detalle_clase=detalle,
                mensaje_vacio="Todavía no hay horarios asignados.",
                jornada=jornada, compacto=True
            )

    def _ver_horario_profesor_desde_consulta(self):
        profesor = self._objeto_combo(
            self.cmb_profesor_consulta, self.profesores,
            lambda o: f"{o.nombre} {o.apellido}"
        )
        if profesor is None:
            messagebox.showwarning("Falta docente", "Selecciona un profesor.")
            return
        self._mostrar_horario_semanal(
            persona=profesor, clases=profesor.horarios_asignados,
            descripcion=f"Docente: {profesor.nombre} {profesor.apellido}   ·   Especialidad: {profesor.especialidad}",
            titulo="HORARIO SEMANAL DEL DOCENTE",
            detalle_clase=self._detalle_clase_docente,
            mensaje_vacio="Este docente todavía no tiene clases asignadas.",
        )

    def _detalle_clase_docente(self, horario):
        """Identifica el paralelo o el estudiante de la tutoría para la vista docente."""
        if isinstance(horario, HorarioTutoria):
            return f"Estudiante: {horario.estudiante.nombre} {horario.estudiante.apellido}"
        grupo = next((g for g in self.grupos if horario.materia in g.materias), None)
        if grupo is not None:
            return f"{grupo.nivel}° · Paralelo {grupo.paralelo} · {grupo.jornada}"
        return f"{horario.materia.nivel}° semestre"

    def _ver_horario_grupo_desde_consulta(self):
        grupo = self._grupo_seleccionado_consulta()
        if grupo is None:
            messagebox.showwarning("Falta paralelo", "Selecciona semestre y paralelo.")
            return
        clases = [h for h in grupo.horarios if h.estado == "Asignado" and h.materia]
        self._mostrar_horario_semanal(
            persona=type("GrupoVista", (), {"nombre": grupo.nombre, "apellido": ""})(),
            clases=clases,
            descripcion=f"Carrera: {grupo.carrera.nombre} · Semestre: {grupo.nivel}° · Paralelo: {grupo.paralelo} · Jornada: {grupo.jornada} · Estudiantes: {len(grupo.estudiantes)}",
            titulo="HORARIO COMÚN DEL PARALELO",
            detalle_clase=lambda h: f"{h.materia.nombre} · {h.profesor.nombre} {h.profesor.apellido} · Aula {h.aula.codigo if h.aula else 'Sin aula'}",
            mensaje_vacio="Este paralelo todavía no tiene clases generadas.",
            jornada=grupo.jornada
        )

    def _ver_horario_desde_consulta(self):
        estudiante = self._objeto_combo(
            self.cmb_estudiante_consulta, self.estudiantes,
            self._etiqueta_estudiante_consulta
        )
        if estudiante is None:
            messagebox.showwarning("Falta estudiante", "Selecciona al estudiante que deseas consultar.")
            return
        self._mostrar_horario_semanal(
            persona=estudiante, clases=estudiante.consultar_horario(),
            descripcion=(
                f"Estudiante: {estudiante.nombre} {estudiante.apellido} · "
                f"Semestre: {estudiante.nivel}° · Paralelo: {estudiante.paralelo} · "
                f"Materias repetidas: {len(estudiante.materias_arrastre)} · "
                f"Semestres de arrastre: {', '.join(str(n) + '°' for n in sorted({m.nivel for m in estudiante.materias_arrastre})) or 'Ninguno'}"
            ),
            titulo="HORARIO INDIVIDUAL DEL ESTUDIANTE",
            detalle_clase=lambda h: (
                f"{h.materia.nombre} · {h.profesor.nombre} {h.profesor.apellido} · "
                + ("REPETIDA / ARRASTRE" if h.materia in estudiante.materias_arrastre else "Regular")
            ),
            mensaje_vacio="Este estudiante todavía no tiene clases asignadas.",
            jornada=None
        )

    def _preparar_demo_repetidores(self, estudiantes_nuevos):
        """Crea un caso regular y otro con una materia reprobada de arrastre."""
        carrera = next((c for c in self.carreras if c.codigo == "TI-ULEAM"), None)
        if carrera is None:
            return "No se encontró la carrera de demostración TI-ULEAM."

        primero = next((g for g in self.grupos
                        if g.carrera is carrera and g.nivel == 1 and g.paralelo == "A"), None)
        segundo = next((g for g in self.grupos
                        if g.carrera is carrera and g.nivel == 2 and g.paralelo == "A"), None)
        if primero is None or segundo is None:
            return "Faltan los paralelos demo 1° A o 2° A."

        # Reutiliza los dos primeros estudiantes demo si ya existían de una carga anterior.
        # Usar registros ficticios identificables y estables; nunca convertir
        # estudiantes reales del usuario en casos de demostración.
        demo_ids = ("0999999997", "0999999998")
        nombres_demo = (("Sofía", "Vera"), ("Juan", "Flores"))
        for indice, cedula in enumerate(demo_ids):
            if not any(e.cedula == cedula for e in self.estudiantes):
                siguiente = max((e.id_estudiante for e in self.estudiantes), default=0) + 1
                nombre, apellido = nombres_demo[indice]
                self.estudiantes.append(Estudiante(siguiente, cedula, nombre, apellido))
        regular = next(e for e in self.estudiantes if e.cedula == demo_ids[0])
        repetidor = next(e for e in self.estudiantes if e.cedula == demo_ids[1])

        try:
            if regular.nivel is None:
                self.sistema.confirmar_semestre(
                    regular, carrera, 1, "A", self.grupos, self.reservas,
                    diferir_matricula=True
                )
            elif regular.nivel != 1 or regular.carrera is not carrera:
                return f"{regular.nombre} ya tiene otro semestre confirmado; no se modificó."

            # Una materia común del primer semestre, con horario y docente reales.
            materia = next((m for m in primero.materias
                            if m.horarios and m.profesor), None)
            if materia is None:
                materia = next((m for m in primero.materias
                                if m.profesor and m.horas_semanales), None)
            if materia is None:
                materia = next((m for m in primero.materias if m.horas_semanales), None)
                docente = next((p for p in self.profesores if p.especialidad), None)
                if materia is None or docente is None:
                    return "Asigna un docente y horas a una materia de primero para preparar el ejemplo."
                materia.asignar_profesor(docente)

            if not materia.horarios:
                if not materia.profesor.disponibilidad:
                    for dia in ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes"):
                        materia.profesor.agregar_disponibilidad(dia, "07:00", "12:00")
                resultado = self.sistema.generar_horario_estudiante(
                    regular, [materia], self._franjas_de_jornada("Matutina"), self.aulas
                )
                if resultado["pendientes"]:
                    return "No se pudo generar la clase de demostración: " + resultado["pendientes"][0][1]
            elif materia not in regular.materias:
                if not regular.asignar_materia(materia):
                    return "No se pudo matricular al estudiante regular en la materia común."

            if repetidor.nivel is None:
                self.sistema.confirmar_semestre(
                    repetidor, carrera, 2, "A", self.grupos, self.reservas,
                    diferir_matricula=True
                )
            elif repetidor.nivel != 2 or repetidor.carrera is not carrera:
                return f"{repetidor.nombre} ya tiene otro semestre confirmado; no se modificó."

            if materia not in repetidor.materias_arrastre:
                if materia in repetidor.materias:
                    repetidor.retirar_materia(materia)
                historial = repetidor.historial_academico.get(materia.codigo)
                if not historial or historial.get("resultado") != "Reprobada":
                    if materia in repetidor.materias:
                        repetidor.retirar_materia(materia)
                    repetidor.registrar_resultado_academico(materia, "Reprobada", 5.5)
                repetidor.asignar_materia_arrastre(materia)

            self._sincronizar_horarios()
            self._guardar()
            if materia not in repetidor.materias_arrastre:
                return "No se pudo confirmar la matrícula de arrastre de Juan Flores."
            return (
                f"Ejemplo listo: {regular.nombre} {regular.apellido} cursa 1° A sin arrastre; "
                f"{repetidor.nombre} {repetidor.apellido} cursa 2° A y arrastra "
                f"{materia.nombre} de 1° semestre."
            )
        except (ValueError, StopIteration) as error:
            return "No se completó el ejemplo de arrastre: " + str(error)

    def _cargar_datos_demo(self):
        """Carga recursos de prueba y personas sin asignaciones académicas."""
        if not messagebox.askyesno(
            "Cargar datos de demostración",
            "Se agregarán los recursos de demostración faltantes: carrera TI, "
            "malla curricular, paralelos vacíos, aulas y franjas base. También se "
            "agregarán hasta 30 docentes y 30 estudiantes sin asignaciones.\n\n"
            "No se reemplazarán los datos existentes ni se duplicarán personas. "
            "¿Continuar?"
        ):
            return
        recursos = self.sistema.cargar_recursos_demo(
            self.carreras, self.materias, self.aulas, self.horarios, self.grupos)
        profesores, estudiantes = self.sistema.generar_personas_demo(self.profesores, self.estudiantes)
        if not profesores and not estudiantes and not any(recursos.values()):
            # Los recursos pueden existir ya; siempre asegurar los dos casos demo
            # dedicados, sin reutilizar cédulas de estudiantes reales/antiguos.
            pass
        self.profesores.extend(profesores)
        self.estudiantes.extend(estudiantes)
        detalle = f"{len(profesores)} docentes y {len(estudiantes)} estudiantes nuevos; " + ", ".join(
            f"{cantidad} {nombre}" for nombre, cantidad in recursos.items())
        casos_repeticion = self._preparar_demo_repetidores(estudiantes)
        detalle += "\n" + casos_repeticion
        self._registrar_cambio("Carga de demostración", "Entorno", detalle,
                               ServicioEntornoDemo, "cargar",
                               "Recursos de prueba y personas nuevas sin asignaciones académicas")
        self._refrescar_todo()
        messagebox.showinfo(
            "Entorno de demostración",
            detalle + "\n\nConsulta los casos desde Asignaciones → Consultar horario. "
            "El estudiante repetidor debe mostrar la materia de primero como REPETIDA / ARRASTRE."
        )

    def _combo(self, parent, etiqueta):
        fila = ttk.Frame(parent)
        fila.pack(fill="x", pady=5)
        ttk.Label(fila, text=etiqueta, font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))
        combo = ttk.Combobox(fila, state="readonly", width=34)
        combo.pack(fill="x")
        return combo

    def _objeto_combo(self, combo, lista, formato):
        valor = combo.get()
        return next((o for o in lista if formato(o) == valor), None)

    def _refrescar_relaciones(self):
        def llenar(combo, lista, formato):
            if hasattr(self, combo):
                getattr(self, combo)["values"] = [formato(o) for o in lista]
        llenar("cmb_carrera", self.carreras, lambda o: f"{o.codigo} - {o.nombre}")
        if hasattr(self, "cmb_carrera"):
            valores = self.cmb_carrera["values"]
            if self.cmb_carrera.get() not in valores:
                if valores:
                    self.cmb_carrera.current(0)
                else:
                    self.cmb_carrera.set("")
        self._filtrar_grupos_contexto()
        if hasattr(self, "lista_materias_carrera"):
            self._filtrar_materias_carrera()
        llenar("cmb_profesor", self.profesores, lambda o: f"{o.nombre} {o.apellido}")
        if hasattr(self, "lista_materias_prof"):
            self._actualizar_paralelos_docentes()
        llenar("cmb_estudiante_consulta", self.estudiantes, lambda o: self._etiqueta_estudiante_consulta(o))
        llenar("cmb_profesor_consulta", self.profesores, lambda o: f"{o.nombre} {o.apellido}")
        if hasattr(self, "cmb_nivel_consulta"):
            self._actualizar_grupos_consulta()
        self._cambiar_grupo_bloques()
        self._actualizar_resumen_generacion()
        llenar("cmb_estudiante_t", self.estudiantes, self._etiqueta_estudiante)
        llenar("cmb_estudiante_nivel", self.estudiantes, self._etiqueta_estudiante)
        llenar("cmb_carrera_est", self.carreras, lambda o: f"{o.codigo} - {o.nombre}")
        for combo in (self.cmb_estudiante_t, self.cmb_estudiante_nivel):
            if combo.get() not in combo["values"]:
                combo.set("")
        self._cargar_contexto_estudiante()
        self._materias_tutoria()
        self._actualizar_consulta()
        if hasattr(self, "relaciones_info"):
            self.relaciones_info.config(text=f"Carreras: {len(self.carreras)}   Materias: {len(self.materias)}   Profesores: {len(self.profesores)}   Aulas: {len(self.aulas)}   Estudiantes: {len(self.estudiantes)}   Horarios: {len(self.horarios)}")

    def _materias_del_semestre(self, combo):
        """Devuelve las materias del semestre elegido."""
        nivel = int(combo.get().split("°")[0]) if combo.get() else 1
        return [materia for materia in self.materias if materia.nivel == nivel]

    def _filtrar_materias_carrera(self, _evento=None):
        tabla = self.lista_materias_carrera
        tabla.delete(*tabla.get_children())
        carrera = self._objeto_combo(self.cmb_carrera, self.carreras,
                                      lambda o: f"{o.codigo} - {o.nombre}")
        if carrera is None:
            self.resumen_materias_carrera.config(text="Selecciona una carrera para consultar sus materias.")
            return
        nivel = int(self.cmb_nivel_carrera.get().split("°")[0])
        materias = [m for m in carrera.consultar_materias() if m.nivel == nivel]
        self.resumen_materias_carrera.config(text=(
            f"{len(materias)} materia(s) en el semestre seleccionado · Solo consulta"
            if materias else "No hay materias vinculadas a esta carrera en este semestre."
        ))
        for i, materia in enumerate(materias):
            tabla.insert("", "end", values=(materia.codigo, materia.nombre),
                         tags=("par",) if i % 2 == 0 else ())

    def _carrera_actual(self):
        return self._objeto_combo(self.cmb_carrera, self.carreras,
                                  lambda o: f"{o.codigo} - {o.nombre}")

    def _cambiar_contexto_academico(self, _evento=None):
        self._filtrar_materias_carrera()
        self.cmb_nivel_prof.set(self.cmb_nivel_carrera.get())
        self._actualizar_paralelos_docentes()
        self._filtrar_grupos_contexto()
        self._cambiar_grupo_bloques()
        self._actualizar_resumen_generacion()

    def _filtrar_grupos_contexto(self):
        carrera = self._carrera_actual()
        nivel = int(self.cmb_nivel_carrera.get().split("°")[0])
        opciones = [g.nombre for g in self.grupos
                    if g.carrera is carrera and g.nivel == nivel]
        for combo in (self.cmb_grupo_bloque, self.cmb_grupo):
            combo["values"] = opciones
            if combo.get() not in opciones:
                combo.set(opciones[0] if opciones else "")

    def _grupo_bloques(self):
        return next((g for g in self.grupos if g.nombre == self.cmb_grupo_bloque.get()), None)

    def _materia_bloques(self):
        grupo = self._grupo_bloques()
        return next((m for m in grupo.materias if f"{m.codigo} - {m.nombre}" == self.cmb_materia_bloque.get()), None) if grupo else None

    def _cambiar_grupo_bloques(self, _evento=None):
        grupo = self._grupo_bloques()
        opciones = [f"{m.codigo} - {m.nombre}" for m in grupo.materias] if grupo else []
        self.cmb_materia_bloque["values"] = opciones
        if self.cmb_materia_bloque.get() not in opciones:
            self.cmb_materia_bloque.set(opciones[0] if opciones else "")
        if grupo:
            self.cmb_grupo.set(grupo.nombre)
        self._actualizar_bloques()
        self._actualizar_resumen_generacion()

    def _actualizar_bloques(self, _evento=None):
        grupo, materia = self._grupo_bloques(), self._materia_bloques()
        self._opciones_bloques = {f"{h.dia_semana} {h.hora_inicio} - {h.hora_fin}": h
                                 for h in self.sistema.bloques_disponibles(grupo, materia, self.horarios, self.reservas)}
        self.cmb_bloque["values"] = list(self._opciones_bloques)
        self.cmb_bloque.set("")
        self._reservas_visibles = [r for r in self.reservas if r.grupo is grupo]
        self.tabla_reservas.delete(*self.tabla_reservas.get_children())
        for i, r in enumerate(self._reservas_visibles):
            h = r.horario
            self.tabla_reservas.insert("", "end", iid=str(i), values=(r.materia.nombre,
                f"{r.profesor.nombre} {r.profesor.apellido}" if r.profesor else "Sin docente",
                f"{h.dia_semana} {h.hora_inicio} - {h.hora_fin}"))
        if not materia:
            texto = "Selecciona carrera, semestre y paralelo con materias registradas."
        elif not materia.profesor:
            texto = "Asigna primero un docente en la sección B."
        elif not materia.horas_semanales or materia.horas_semanales % 2:
            texto = "Configura horas semanales pares para usar bloques de dos horas."
        else:
            horas = materia.horas_programadas + 2 * sum(r.materia is materia for r in self.reservas)
            texto = f"Docente: {materia.profesor.nombre} {materia.profesor.apellido} · {horas:g}/{materia.horas_semanales} horas preparadas · {len(self._opciones_bloques)} bloques libres"
        self.info_bloques.config(text=texto)

    def _configurar_horas_bloque(self):
        grupo, materia = self._grupo_bloques(), self._materia_bloques()
        if not materia:
            return
        horas = simpledialog.askinteger("Horas semanales", "Introduce las horas oficiales semanales de esta materia del paralelo (número par).", initialvalue=materia.horas_semanales or Materia.HORAS_SEMANALES_POR_DEFECTO, minvalue=2, maxvalue=40, parent=self)
        if horas is None:
            return
        try:
            self.sistema.configurar_horas_bloque(grupo, materia, horas, self.reservas)
        except ValueError as error:
            messagebox.showwarning("Horas semanales", str(error))
            return
        self._guardar()
        self._actualizar_bloques()
        self._actualizar_resumen_generacion()

    def _reservar_bloque(self):
        grupo, materia = self._grupo_bloques(), self._materia_bloques()
        horario = self._opciones_bloques.get(self.cmb_bloque.get())
        if horario is None:
            messagebox.showinfo("Bloque", "Selecciona un bloque de dos horas disponible.")
            return
        try:
            self.sistema.reservar_bloque(grupo, materia, horario, self.horarios, self.reservas)
        except ValueError as error:
            messagebox.showwarning("Reserva", str(error))
            self._actualizar_bloques()
            return
        self._guardar()
        self._actualizar_bloques()
        self._actualizar_resumen_generacion()
        self._horarios_tutoria()

    def _quitar_reserva(self):
        seleccion = self.tabla_reservas.selection()
        if not seleccion:
            return
        self.reservas.remove(self._reservas_visibles[int(seleccion[0])])
        self._guardar()
        self._actualizar_bloques()
        self._actualizar_resumen_generacion()
        self._horarios_tutoria()

    def _actualizar_resumen_generacion(self, _evento=None):
        grupo = next((g for g in self.grupos if g.nombre == self.cmb_grupo.get()), None)
        self.tabla_generacion.delete(*self.tabla_generacion.get_children())
        self.resumen_generacion.config(text=grupo.nombre if grupo else "Selecciona un paralelo en Preparar información.")
        if grupo:
            for m in grupo.materias:
                horas = m.horas_programadas + 2 * sum(r.materia is m for r in self.reservas)
                requerido = m.horas_semanales
                estado = ("Sin docente" if not m.profesor else "Revisar horas" if not requerido or requerido % 2 else
                          "Listo" if horas == requerido else "Faltan bloques" if horas < requerido else "Sobran bloques")
                self.tabla_generacion.insert("", "end", values=(m.nombre, f"{horas:g} / {requerido or '—'}", estado))
        self._actualizar_clases_generadas(grupo)

    def _actualizar_clases_generadas(self, grupo):
        self.tabla_clases_generadas.delete(*self.tabla_clases_generadas.get_children())
        self._clases_generadas_visibles = {}
        self.btn_borrar_clase.configure(state="disabled")
        if grupo is None:
            return
        for i, h in enumerate(sorted(grupo.horarios, key=lambda h: (DIAS.index(h.dia_semana), h.hora_inicio))):
            if h.estado != "Asignado":
                continue
            clave = str(i)
            self._clases_generadas_visibles[clave] = h
            self.tabla_clases_generadas.insert("", "end", iid=clave, values=(h.materia.nombre,
                h.dia_semana, f"{h.hora_inicio} - {h.hora_fin}",
                f"{h.profesor.nombre} {h.profesor.apellido}", h.aula.codigo))

    def _borrar_clase_generada(self):
        grupo = next((g for g in self.grupos if g.nombre == self.cmb_grupo.get()), None)
        seleccion = self.tabla_clases_generadas.selection()
        horario = self._clases_generadas_visibles.get(seleccion[0]) if seleccion else None
        if horario is None or grupo is None:
            return
        detalle = str(horario)
        if not messagebox.askyesno("Borrar horario", f"¿Borrar esta clase del paralelo?\n\n{detalle}\n\nPodrás reservar otro bloque en Preparar información.", parent=self):
            return
        try:
            self.sistema.borrar_clase_generada(grupo, horario)
        except ValueError as error:
            messagebox.showwarning("Borrar horario", str(error), parent=self)
            self._actualizar_resumen_generacion()
            return
        self._registrar_cambio("Liberación de clase", "Horario", detalle, SistemaAulora,
                               "borrar_clase_generada", grupo.nombre)
        self._refrescar("Horarios")
        self._actualizar_bloques()
        self._actualizar_resumen_generacion()
        self._horarios_tutoria()
        self._actualizar_consulta()
        self._refrescar_inicio()

    def _actualizar_paralelos_docentes(self, _evento=None):
        carrera = self._carrera_actual()
        nivel = int(self.cmb_nivel_prof.get().split("°")[0])
        grupos = [g for g in self.grupos if g.carrera is carrera and g.nivel == nivel]
        opciones = ["Todos los paralelos"] + sorted({g.paralelo for g in grupos})
        self.cmb_paralelo_prof["values"] = opciones
        if self.cmb_paralelo_prof.get() not in opciones:
            self.cmb_paralelo_prof.set(opciones[0])
        self.contexto_docentes.config(text=f"Carrera: {carrera.nombre}" if carrera else "Selecciona una carrera en la sección A.")
        self._filtrar_materias_prof()

    def _filtrar_materias_prof(self, _evento=None):
        self.lista_materias_prof.delete(0, "end")
        carrera = self._carrera_actual()
        nivel = int(self.cmb_nivel_prof.get().split("°")[0])
        paralelo = self.cmb_paralelo_prof.get()
        self._opciones_docentes = self.sistema.consultar_materias_docentes(
            carrera, nivel, self.grupos, paralelo)
        for materia, responsables in self._opciones_docentes:
            self.lista_materias_prof.insert("end", f"{materia.codigo} - {materia.nombre} | {responsables}")

    def _abrir_vinculacion_materias(self):
        """Conserva la vinculación de materias desde su pantalla de registros."""
        if not self.carreras or not self.materias:
            messagebox.showinfo("Faltan registros", "Registra primero una carrera y sus materias.")
            return
        ventana = tk.Toplevel(self, bg="#151F32")
        ventana.title("Vincular materias a una carrera")
        ventana.geometry("760x510")
        ventana.minsize(540, 380)
        ventana.transient(self)
        ventana.grab_set()
        panel = ttk.Frame(ventana, padding=20)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text="Vincular materias a una carrera",
                  font=("Segoe UI", 15, "bold")).pack(anchor="w", pady=(0, 5))
        ttk.Label(panel, text="Selecciona la carrera, el semestre y las materias que deseas vincular.",
                  style="Sub.TLabel", wraplength=510).pack(anchor="w")
        combo_carrera = self._combo(panel, "Carrera")
        combo_carrera["values"] = [f"{c.codigo} - {c.nombre}" for c in self.carreras]
        combo_carrera.current(0)
        combo_nivel = self._combo(panel, "Semestre")
        combo_nivel["values"] = [f"{n}° semestre" for n in range(1, 9)]
        combo_nivel.current(0)
        ttk.Label(panel, text="Materias sin vincular a esta carrera (Ctrl o Shift para varias):").pack(anchor="w", pady=(8, 4))
        marco = ttk.Frame(panel)
        marco.pack(fill="both", expand=True)
        lista = tk.Listbox(marco, selectmode=tk.EXTENDED, exportselection=False, height=6)
        barra = ttk.Scrollbar(marco, orient="vertical", command=lista.yview)
        lista.configure(yscrollcommand=barra.set)
        lista.pack(side="left", fill="both", expand=True)
        barra.pack(side="right", fill="y")
        opciones = []

        def carrera_actual():
            return self._objeto_combo(combo_carrera, self.carreras,
                                      lambda o: f"{o.codigo} - {o.nombre}")

        def actualizar(_evento=None):
            carrera = carrera_actual()
            opciones[:] = [m for m in self._materias_del_semestre(combo_nivel)
                           if carrera is not None and m not in carrera.consultar_materias()]
            lista.delete(0, "end")
            for materia in opciones:
                lista.insert("end", f"{materia.codigo} - {materia.nombre}")

        def guardar():
            carrera = carrera_actual()
            nuevas = [opciones[i] for i in lista.curselection()]
            if carrera is None or not nuevas:
                messagebox.showwarning("Faltan datos", "Selecciona una carrera y al menos una materia.", parent=ventana)
                return
            if not messagebox.askyesno("Confirmar vinculación",
                f"¿Vincular {len(nuevas)} materias a {carrera.nombre}?", parent=ventana):
                return
            try:
                self.sistema.vincular_materias(carrera, nuevas, self.grupos, self.materias)
            except ValueError as error:
                messagebox.showwarning("Vinculación", str(error), parent=ventana)
                return
            nombres = ", ".join(m.nombre for m in nuevas)
            self._registrar_cambio("Vinculación grupal", "Carrera-Materias",
                f"{carrera.nombre}: {nombres}", Carrera, "agregar_materia",
                f"Se vincularon {len(nuevas)} materias a la carrera")
            self._refrescar_relaciones()
            actualizar()
            messagebox.showinfo("Vinculación completada",
                f"Se vincularon {len(nuevas)} materias a {carrera.nombre}.", parent=ventana)

        combo_carrera.bind("<<ComboboxSelected>>", actualizar)
        combo_nivel.bind("<<ComboboxSelected>>", actualizar)
        ttk.Button(panel, text="Vincular materias seleccionadas", command=guardar,
                   style="Primary.TButton").pack(anchor="w", pady=(12, 0))
        actualizar()

    @staticmethod
    def _franja(horario):
        return f"{horario.dia_semana} {horario.hora_inicio}-{horario.hora_fin} (#{horario.id_horario})"

    def _abrir_matricula_arrastre(self):
        """Registra una materia reprobada y la matricula desde cualquier jornada."""
        estudiante = self._seleccion("Estudiantes")
        if estudiante is None:
            return
        if estudiante.carrera is None or estudiante.nivel is None:
            messagebox.showwarning(
                "Falta contexto académico",
                "Primero asigna la carrera y confirma el semestre y paralelo del estudiante."
            )
            return

        # Una opción por copia de materia: permite elegir el paralelo/jornada
        # real donde se imparte, no solo el registro maestro de la malla.
        opciones = {}
        for grupo in self.grupos:
            if grupo.carrera is not estudiante.carrera or grupo.nivel >= estudiante.nivel:
                continue
            for materia in grupo.materias:
                if not materia.horarios or materia.profesor is None:
                    continue
                etiqueta = (
                    f"{materia.nivel}° semestre · Paralelo {grupo.paralelo} · "
                    f"{grupo.jornada} · {materia.codigo} - {materia.nombre}"
                )
                opciones[etiqueta] = (materia, grupo)

        if not opciones:
            messagebox.showwarning(
                "Sin materias disponibles",
                "No hay materias de semestres anteriores con horario y docente asignados. "
                "Genera primero el horario del paralelo que imparte la materia."
            )
            return

        ventana = tk.Toplevel(self, bg="#151F32")
        ventana.title("Matricular materia de arrastre")
        ventana.geometry("700x410")
        ventana.minsize(590, 360)
        ventana.transient(self)
        ventana.grab_set()
        panel = ttk.Frame(ventana, padding=20)
        panel.pack(fill="both", expand=True)

        ttk.Label(panel, text="Matrícula de materia pendiente",
                  font=("Segoe UI", 15, "bold")).pack(anchor="w")
        ttk.Label(
            panel,
            text=(
                f"Estudiante: {estudiante.nombre} {estudiante.apellido} · "
                f"Cursa {estudiante.nivel}° semestre, paralelo {estudiante.paralelo}.\n"
                "Selecciona la materia reprobada y el paralelo/jornada donde se ofrece."
            ),
            style="Sub.TLabel", wraplength=620, justify="left"
        ).pack(anchor="w", pady=(6, 14))

        combo_materia = self._combo(panel, "Materia pendiente · semestre · paralelo · jornada")
        combo_materia["values"] = list(opciones)
        combo_materia.current(0)

        ttk.Label(panel, text="Calificación anterior (0 a 10)").pack(anchor="w", pady=(10, 3))
        entrada_nota = ttk.Entry(panel, width=14)
        entrada_nota.insert(0, "5.5")
        entrada_nota.pack(anchor="w")

        info = ttk.Label(
            panel,
            text="La materia se marcará como reprobada y se agregará solo al horario individual.",
            style="Sub.TLabel", wraplength=620
        )
        info.pack(anchor="w", pady=(12, 8))

        def guardar():
            seleccion = opciones.get(combo_materia.get())
            if seleccion is None:
                messagebox.showwarning("Falta materia", "Selecciona una materia disponible.", parent=ventana)
                return
            materia, grupo_origen = seleccion
            try:
                nota = float(entrada_nota.get().strip())
                if not 0 <= nota <= 10:
                    raise ValueError("La calificación debe estar entre 0 y 10.")
                historial = estudiante.historial_academico.get(materia.codigo)
                if historial and historial.get("resultado") == "Aprobada":
                    raise ValueError("Esta materia figura como aprobada en el historial.")
                if materia in estudiante.materias_arrastre:
                    raise ValueError("El estudiante ya tiene esta materia como arrastre.")
                if historial is None or historial.get("resultado") != "Reprobada":
                    estudiante.registrar_resultado_academico(materia, "Reprobada", nota)
                estudiante.asignar_materia_arrastre(materia)
            except (ValueError, TypeError) as error:
                messagebox.showerror("No se pudo matricular", str(error), parent=ventana)
                return

            detalle = (
                f"{estudiante.nombre} {estudiante.apellido} · "
                f"{materia.nombre} ({materia.nivel}° semestre) · "
                f"impartida en {grupo_origen.paralelo}/{grupo_origen.jornada} · "
                f"nota anterior {nota:g}/10"
            )
            self._registrar_cambio(
                "Matrícula de arrastre", "Estudiante-Materia",
                detalle, Estudiante, "asignar_materia_arrastre",
                "Materia reprobada matriculada en el horario individual; no modifica el horario común del paralelo."
            )
            self._refrescar_todo()
            ventana.destroy()
            messagebox.showinfo(
                "Arrastre matriculado",
                f"{materia.nombre} de {materia.nivel}° semestre se agregó al horario individual de "
                f"{estudiante.nombre}.\nOrigen: paralelo {grupo_origen.paralelo}, {grupo_origen.jornada}."
            )

        ttk.Button(panel, text="Registrar reprobación y matricular arrastre",
                   command=guardar, style="Primary.TButton").pack(anchor="w", pady=(8, 0))

    def _inscribir_carrera(self):
        """Asigna una carrera al estudiante seleccionado, sin inscripción masiva."""
        estudiante = self._seleccion("Estudiantes")
        if estudiante is None:
            return
        if estudiante.carrera is not None:
            messagebox.showinfo("Carrera asignada", f"El estudiante ya pertenece a {estudiante.carrera.nombre}.")
            return
        if not self.carreras:
            messagebox.showwarning("Sin carreras", "Primero registra una carrera.")
            return
        ventana = tk.Toplevel(self, bg="#151F32")
        ventana.title("Asignar carrera")
        ventana.transient(self)
        ventana.grab_set()
        marco = ttk.Frame(ventana, padding=18)
        marco.pack(fill="both", expand=True)
        ttk.Label(marco, text=f"Estudiante: {estudiante.nombre} {estudiante.apellido}").pack(anchor="w", pady=(0, 8))
        opciones = {f"{c.codigo} - {c.nombre}": c for c in self.carreras}
        combo = self._combo(marco, "Carrera")
        combo["values"] = list(opciones)

        def guardar():
            carrera = opciones.get(combo.get())
            if carrera is None:
                messagebox.showwarning("Falta carrera", "Selecciona una carrera.", parent=ventana)
                return
            try:
                estudiante.asignar_carrera(carrera)
            except ValueError as error:
                messagebox.showerror("No se pudo inscribir", str(error), parent=ventana)
                return
            self._registrar_cambio("Inscripción", "Estudiante-Carrera", f"{estudiante.nombre} → {carrera.nombre}",
                                   Estudiante, "asignar_carrera", "El estudiante pertenece a la carrera")
            self._refrescar_relaciones()
            ventana.destroy()
            messagebox.showinfo("Inscripción completada", f"{estudiante.nombre} pertenece a {carrera.nombre}.")

        ttk.Button(marco, text="Asignar carrera", command=guardar).pack(anchor="w", pady=(10, 0))

    def _ver_horario(self):
        """Muestra el horario semanal del estudiante en una cuadrícula visual."""
        estudiante = self._objeto_combo(
            self.cmb_estudiante_consulta, self.estudiantes,
            lambda o: f"{o.cedula} - {o.nombre} {o.apellido}"
        )
        if estudiante is None:
            messagebox.showwarning("Falta estudiante", "Selecciona un estudiante.")
            return

        self._mostrar_horario_semanal(
            persona=estudiante, clases=estudiante.consultar_horario(),
            descripcion=(f"Estudiante: {estudiante.nombre} {estudiante.apellido}   ·   "
                         f"Nivel: {estudiante.nivel or 'Sin asignar'}   ·   "
                         f"Paralelo: {estudiante.paralelo or 'Sin asignar'}   ·   "
                         f"Jornada: {estudiante.jornada or 'Sin asignar'}"),
            titulo="HORARIO ACADÉMICO SEMANAL",
            detalle_clase=lambda h: f"{h.profesor.nombre} {h.profesor.apellido}",
            mensaje_vacio="Este estudiante todavía no tiene clases asignadas.",
            jornada=estudiante.jornada,
        )

    def _mostrar_horario_semanal(self, *, persona, clases, descripcion, titulo,
                                 detalle_clase, mensaje_vacio, jornada=None):
        """Vista compartida de calendario semanal; no modifica las asignaciones."""
        ventana = tk.Toplevel(self, bg="#151F32")
        ventana.title(f"Horario de {persona.nombre} {persona.apellido}")
        ventana.geometry("1140x700")
        ventana.minsize(900, 560)

        cabecera = tk.Frame(ventana, bg="#151F32", padx=16, pady=14)
        cabecera.pack(fill="x")
        tk.Label(
            cabecera, text=titulo, bg="#151F32", fg="white",
            font=("Segoe UI", 19, "bold")
        ).pack(anchor="w")
        tk.Label(
            cabecera,
            text=descripcion,
            bg="#151F32", fg="#D7E3F5", font=("Segoe UI", 10)
        ).pack(anchor="w", pady=(6, 0))

        self._dibujar_calendario(ventana, clases=clases, detalle_clase=detalle_clase,
            mensaje_vacio=mensaje_vacio, jornada=jornada)

    def _dibujar_calendario(self, ventana, *, clases, detalle_clase, mensaje_vacio,
                           jornada=None, compacto=False):
        """Componente visual común para la consulta semanal y su vista previa."""
        clases = sorted(
            clases,
            key=lambda h: (DIAS.index(h.dia_semana), h.hora_inicio)
        )
        dias = list(DIAS[:5])
        if any(h.dia_semana == DIAS[5] for h in clases):
            dias.append(DIAS[5])

        tk.Label(
            ventana, text="Distribución de clases por día y franja", bg="#151F32", fg="white",
            font=("Segoe UI", 11, "bold")
        ).pack(anchor="w", padx=16, pady=(2, 8))

        if not clases and not jornada:
            tk.Label(
                ventana, text=mensaje_vacio,
                bg="#151F32", fg="#9DAFC8", font=("Segoe UI", 10)
            ).pack(anchor="w", padx=16, pady=10)
            return

        franjas_base = {
            "Matutina": (("07:00", "09:00"), ("09:00", "11:00"), ("11:00", "12:00")),
            "Vespertina": (("13:00", "15:00"), ("15:00", "17:00"), ("17:00", "18:00")),
            "Nocturna": (("18:00", "20:00"), ("20:00", "22:00"), ("22:00", "23:00")),
        }
        # Para docentes, mostrar todas las jornadas en las que tienen actividad.
        # En el estudiante se mantiene exactamente la jornada confirmada.
        if jornada is not None:
            jornadas_visibles = (jornada,)
        else:
            jornadas_visibles = tuple(nombre for nombre, bloques in franjas_base.items()
                if any(h.hora_inicio < bloques[-1][1] and h.hora_fin > bloques[0][0]
                       for h in clases))
        franjas = sorted({bloque for nombre in jornadas_visibles
                          for bloque in franjas_base.get(nombre, ())} |
                         {(h.hora_inicio, h.hora_fin) for h in clases})

        exterior = tk.Frame(ventana, bg="#151F32", padx=14, pady=6)
        exterior.pack(fill="both", expand=not compacto)
        canvas = tk.Canvas(exterior, bg="#151F32", highlightthickness=0, borderwidth=0)
        barra_y = ttk.Scrollbar(exterior, orient="vertical", command=canvas.yview)
        barra_x = ttk.Scrollbar(exterior, orient="horizontal", command=canvas.xview)
        canvas.configure(yscrollcommand=barra_y.set, xscrollcommand=barra_x.set)
        if not compacto:
            barra_y.pack(side="right", fill="y")
        barra_x.pack(side="bottom", fill="x")
        canvas.pack(side="left", fill="both", expand=True)

        tablero = tk.Frame(canvas, bg="#151F32")
        ventana_canvas = canvas.create_window((0, 0), window=tablero, anchor="nw")

        def ajustar_region(_evento=None):
            canvas.configure(scrollregion=canvas.bbox("all"))
            if compacto:
                canvas.configure(height=tablero.winfo_reqheight())

        def ajustar_ancho(evento):
            canvas.itemconfigure(ventana_canvas, width=max(evento.width, tablero.winfo_reqwidth()))

        tablero.bind("<Configure>", ajustar_region)
        canvas.bind("<Configure>", ajustar_ancho)

        colores = {
            "cabecera": "#233A5D",
            "hora": "#0F203A",
            "vacio": "#132542",
            "borde": "#31537D",
            "clase": "#1F5B91",
            "tutoria": "#0F766E",
        }

        def celda(parent, fila, columna, texto, *, fondo, fg="white", ancho=20, alto=2,
                  negrita=False, wrap=170, justify="center", padx=1, pady=1):
            parent.grid_rowconfigure(fila, minsize=alto * 21)
            marco = tk.Frame(parent, bg=colores["borde"], bd=0, highlightthickness=0)
            marco.grid(row=fila, column=columna, sticky="nsew", padx=padx, pady=pady)
            lbl = tk.Label(
                marco, text=texto, bg=fondo, fg=fg,
                font=("Segoe UI", 9, "bold" if negrita else "normal"),
                width=min(ancho, 15) if compacto else ancho, wraplength=min(wrap, 140) if compacto else wrap, justify=justify,
                padx=8, pady=8
            )
            lbl.pack(fill="both", expand=True)
            return lbl

        celda(tablero, 0, 0, "HORA", fondo=colores["cabecera"], negrita=True, ancho=12, wrap=90)
        for idx, dia in enumerate(dias, start=1):
            celda(tablero, 0, idx, dia.upper(), fondo=colores["cabecera"], negrita=True, ancho=22, wrap=150)

        for col in range(len(dias) + 1):
            tablero.grid_columnconfigure(col, weight=1 if col else 0, uniform="horario" if col else "")

        for fila_idx, (inicio, fin) in enumerate(franjas, start=1):
            celda(tablero, fila_idx, 0, f"{inicio}\n{fin}", fondo=colores["hora"], negrita=True, ancho=12, alto=4, wrap=90)
            for col_idx, dia in enumerate(dias, start=1):
                clase = next(
                    (h for h in clases if (h.dia_semana, h.hora_inicio, h.hora_fin) == (dia, inicio, fin)),
                    None
                )
                if clase:
                    es_tutoria = isinstance(clase, HorarioTutoria)
                    titulo = f"{'TUTORÍA' if es_tutoria else clase.materia.codigo}"
                    subtitulo = clase.materia.nombre
                    detalle = detalle_clase(clase)
                    aula = f"Aula: {clase.aula.codigo}"
                    texto = f"{titulo}\n{subtitulo}\n{detalle}\n{aula}"
                    fondo = colores["tutoria"] if es_tutoria else colores["clase"]
                    celda(tablero, fila_idx, col_idx, texto, fondo=fondo, ancho=22, alto=5, wrap=190)
                else:
                    celda(tablero, fila_idx, col_idx, "", fondo=colores["vacio"], fg="#8DA6C9", ancho=22, alto=5, wrap=170)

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
        profesor = self._objeto_combo(self.cmb_profesor, self.profesores,
                                     lambda o: f"{o.nombre} {o.apellido}")
        indices = self.lista_materias_prof.curselection()
        carrera = self._carrera_actual()
        if carrera is None or profesor is None or not indices:
            messagebox.showwarning("Faltan datos", "Selecciona carrera, docente y materias.")
            return
        nivel = int(self.cmb_nivel_prof.get().split("°")[0])
        paralelo = self.cmb_paralelo_prof.get()
        codigos = [self._opciones_docentes[i][0].codigo for i in indices]
        if not messagebox.askyesno("Confirmar asignación",
                f"¿Asignar {len(codigos)} materia(s) a {profesor.nombre} {profesor.apellido}?\nAlcance: {paralelo}"):
            return
        try:
            cantidad = self.sistema.asignar_docente(carrera, nivel, self.grupos,
                                                  paralelo, codigos, profesor, self.reservas)
        except ValueError as error:
            messagebox.showwarning("Asignación rechazada", str(error))
            return
        self._registrar_cambio("Asignación docente", "Materias-Profesor",
            f"{profesor.nombre} {profesor.apellido}: {', '.join(codigos)}",
            SistemaAulora, "asignar_docente", f"{cantidad} registros actualizados · {paralelo}")
        self._refrescar_relaciones()
        messagebox.showinfo("Asignación completada", "Docente asignado correctamente.")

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

        ventana = tk.Toplevel(self, bg="#151F32")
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
                    actual, dia.get(), inicio.get().strip(), fin.get().strip(), docente, espacio,
                    grupo=grupo, reservas=self.reservas)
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

        # Generación automática integral: programa todas las materias del grupo
        # desde las franjas disponibles, respetando la agenda individual previa
        # (incluidos los arrastres) de cada estudiante.
        resultado = self.sistema.generar_horario_grupo(
            grupo, self.horarios, self.aulas
        )
        for materia, horario, aula in resultado["asignados"]:
            self._registrar_cambio(
                "Generación automática por paralelo", "Horario",
                f"{grupo.nombre} | {materia.nombre} | {horario} | {aula.nombre}",
                SistemaAulora, "generar_horario_grupo",
                f"Horario grupal para {len(grupo.estudiantes)} estudiantes; "
                "se consideraron materias regulares y conflictos individuales de arrastre."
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
        materias_del_grupo = len(grupo.materias)
        materias_con_clase = len({materia.codigo for materia, _, _ in resultado["asignados"]})
        estudiantes_con_arrastre = sum(bool(e.materias_arrastre) for e in grupo.estudiantes)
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
            f"Materias del paralelo: {materias_del_grupo}\n"
            f"Materias con horario: {materias_con_clase}\n"
            f"Estudiantes con arrastre: {estudiantes_con_arrastre}\n"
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
            resultado = self.sistema.generar_horario_grupo(grupo, self.horarios, self.aulas)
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
        self._encabezado_pagina(frame, "Registro de cambios",
            "Consulta las operaciones realizadas. Selecciona un registro para ver su detalle.")
        acciones = ttk.Frame(frame, padding=10)
        acciones.pack(fill="x", padx=22, pady=(0, 10))
        self.resumen_historial = ttk.Label(acciones, text="0 operaciones")
        self.resumen_historial.pack(side="left")
        self.btn_limpiar_historial = ttk.Button(acciones, text="Limpiar historial", command=self._limpiar_historial)
        self.btn_limpiar_historial.pack(side="right")
        tabla_frame = tk.Frame(frame, bg="#151F32", padx=10, pady=10)
        tabla_frame.pack(fill="both", expand=True, padx=22, pady=(0, 10))
        cols = ("accion", "entidad", "registro")
        self.tabla_historial = ttk.Treeview(tabla_frame, columns=cols, show="headings", selectmode="browse")
        for c, titulo, ancho in zip(cols, ("Acción", "Entidad", "Registro"), (155, 160, 420)):
            self.tabla_historial.heading(c, text=titulo)
            self.tabla_historial.column(c, width=ancho, minwidth=100, anchor="w")
        self.tabla_historial.tag_configure("par", background="#192B45")
        barra_y = ttk.Scrollbar(tabla_frame, orient="vertical", command=self.tabla_historial.yview)
        barra_x = ttk.Scrollbar(tabla_frame, orient="horizontal", command=self.tabla_historial.xview)
        self.tabla_historial.configure(yscrollcommand=barra_y.set, xscrollcommand=barra_x.set)
        self.tabla_historial.grid(row=0, column=0, sticky="nsew")
        barra_y.grid(row=0, column=1, sticky="ns")
        barra_x.grid(row=1, column=0, sticky="ew")
        tabla_frame.rowconfigure(0, weight=1)
        tabla_frame.columnconfigure(0, weight=1)
        detalle = ttk.LabelFrame(frame, text="Detalle del registro", padding=12)
        detalle.pack(fill="x", padx=22, pady=(0, 20))
        self.detalle_historial = tk.Text(detalle, height=7, wrap="word", bg="#10192B", fg="#D7E3F5", relief="flat", padx=8, pady=8, state="disabled")
        barra_detalle = ttk.Scrollbar(detalle, orient="vertical", command=self.detalle_historial.yview)
        self.detalle_historial.configure(yscrollcommand=barra_detalle.set)
        barra_detalle.pack(side="right", fill="y")
        self.detalle_historial.pack(side="left", fill="both", expand=True)
        self.tabla_historial.bind("<<TreeviewSelect>>", self._detalle_historial_seleccionado)

    def _detalle_historial_seleccionado(self, _evento=None):
        seleccion = self.tabla_historial.selection()
        item = self.historial[int(seleccion[0])] if seleccion else None
        texto = "Selecciona una operación para consultar su información completa."
        if item:
            texto = "\n".join(f"{etiqueta}: {item.get(clave, '')}" for clave, etiqueta in
                    (("accion", "Acción"), ("entidad", "Entidad"), ("registro", "Registro"),
                     ("archivo", "Archivo"), ("lineas", "Líneas"), ("detalle", "Detalle")))
        self.detalle_historial.configure(state="normal")
        self.detalle_historial.delete("1.0", "end")
        self.detalle_historial.insert("1.0", texto)
        self.detalle_historial.configure(state="disabled")

    def _limpiar_historial(self):
        if not self.historial or not messagebox.askyesno("Limpiar historial",
                "¿Eliminar todos los registros de cambios? No se eliminarán estudiantes, docentes, horarios ni otros datos académicos."):
            return
        anteriores = list(self.historial)
        self.historial.clear()
        try:
            self._guardar()
        except OSError as error:
            self.historial.extend(anteriores)
            messagebox.showerror("No se pudo guardar", str(error))
        self._refrescar_historial()

    def _refrescar_historial(self):
        if not hasattr(self, "tabla_historial"):
            return
        self.tabla_historial.delete(*self.tabla_historial.get_children())
        for i, item in enumerate(self.historial):
            self.tabla_historial.insert("", "end", iid=str(i), values=tuple(item.get(k, "") for k in
                ("accion", "entidad", "registro")), tags=("par",) if i % 2 == 0 else ())
        self.resumen_historial.configure(text=f"{len(self.historial)} operaciones registradas")
        self.btn_limpiar_historial.configure(state="normal" if self.historial else "disabled")
        self._detalle_historial_seleccionado()


if __name__ == "__main__":
    AuloraApp().mainloop()
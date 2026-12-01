"""Interfaz gráfica para la sustentación del analizador de Lua (Grupo 5).

Permite elegir el algoritmo de cada integrante, verlo, cambiarlo en el editor
y correr el análisis léxico, sintáctico, semántico o las tres fases seguidas.
El análisis usa lo que está en el editor, no hace falta guardar el archivo.

Uso:  python src/interfaz.py
"""
import re
import tkinter as tk
import traceback
from datetime import datetime
from itertools import count
from pathlib import Path
from tkinter import messagebox, ttk

from lexer import lexer
from parser import analizar as analizar_sintactico
from semantico import analizar as analizar_semantico


BASE_DIR = Path(__file__).resolve().parent
ALGORITMOS = BASE_DIR / "pruebas" / "algoritmos"
RESULTADOS = BASE_DIR / "pruebas" / "resultados"

# Nombre visible -> (texto que aparece en sus archivos, usuario de GitHub)
INTEGRANTES = {
    "Marlo Valle": ("marlo", "marsalvatore28"),
    "Anthony Santana": ("anthony", "antivsan796"),
    "Shirley Aragón": ("shirley", "ShirleyAar"),
    "Paula Bastidas": ("paula", "politopoli"),
}
TODOS = "Todos los integrantes"

TIPOS = ("Léxico", "Sintáctico", "Semántico", "Completo (3 fases)")

# Errores de ejemplo que se agregan al final del código para practicar.
ERRORES_EJEMPLO = {
    "Léxico: carácter no reconocido (@)": "local precio = 10 @",
    "Léxico: cadena sin cerrar": 'local saludo = "Hola',
    "Sintáctico: falta el nombre de la variable": "local = 5",
    "Sintáctico: falta el 'then'": "if 1 < 2 print(1) end",
    "Semántico: cadena que no es número (regla 6)": 'local nota = "diez" + 5',
    "Semántico: break fuera de un bucle (regla 7)": "break",
    "Semántico: variable no declarada (regla 1)": "print(variableNoDeclarada)",
    "Semántico: paso del for igual a cero (regla 8)": "for i = 1, 10, 0 do end",
    "Semántico: llamar algo que no es función (regla 2)": "local t = 5\nt()",
    "Semántico: aritmética con boolean (regla 4)": "local r = 1 + true",
}

EJEMPLO = '''-- Prueba rápida de Lua
local nombre = "Paula"
local edad = 21
local total = edad + 5

print("Hola " .. nombre)
print(total)
'''

RE_LINEA = re.compile(r"l[ií]nea\s+(\d+)", re.IGNORECASE)
RE_COLUMNA = re.compile(r"posici[oó]n\s+(\d+)", re.IGNORECASE)

COLOR = {
    "fondo": "#f4f6fb", "cabecera": "#19172d", "acento": "#6658d3",
    "editor": "#171626", "texto_editor": "#e8e6f3", "numeros": "#6f6c8a",
    "linea_error": "#5a1f2e", "ok": "#187443", "error": "#b42318",
}


# ---------------------------------------------------------------- análisis
def fase_lexica(codigo):
    lexer.lineno = 1
    lexer.errors = []
    lexer.input(codigo)
    tokens = []
    while True:
        token = lexer.token()
        if token is None:
            break
        tokens.append(f"Token: {token.type:<12} Valor: {str(token.value):<18} "
                      f"Línea: {token.lineno}")
    return tokens, list(lexer.errors)


def solo_sintacticos(errores):
    return [e for e in errores if not e.lower().startswith("error léxico")]


def guardar_log(fase, usuario, lineas):
    RESULTADOS.mkdir(exist_ok=True)
    ahora = datetime.now()
    for intento in count():
        hora = ahora.strftime("%d-%m-%Y-%Hh%M")
        if intento:
            hora = ahora.strftime("%d-%m-%Y-%Hh%M%S%f") + str(intento)
        ruta = RESULTADOS / f"{fase}-{usuario}-{hora}.txt"
        try:
            with ruta.open("x", encoding="utf-8") as log:
                log.write("\n".join(lineas) + "\n")
            return ruta
        except FileExistsError:
            continue


# ---------------------------------------------------------------- widgets
class NumerosLinea(tk.Canvas):
    """Columna con los números de línea del editor."""

    def __init__(self, master, editor, fuente):
        super().__init__(master, width=46, bg="#100f1c", highlightthickness=0)
        self.editor = editor
        self.fuente = fuente
        self.lineas_error = set()

    def redibujar(self, *_):
        self.delete("all")
        indice = self.editor.index("@0,0")
        ancho = int(self["width"])
        while True:
            info = self.editor.dlineinfo(indice)
            if info is None:
                break
            numero = int(indice.split(".")[0])
            color = "#ff8a8a" if numero in self.lineas_error else COLOR["numeros"]
            self.create_text(ancho - 8, info[1], anchor="ne", text=str(numero),
                             fill=color, font=self.fuente)
            siguiente = self.editor.index(f"{indice}+1line")
            if siguiente == indice:
                break
            indice = siguiente


class InterfazLua:
    def __init__(self, root):
        self.root = root
        self.root.title("Analizador de Lua | Grupo 5")
        self.root.geometry("1320x800")
        self.root.minsize(980, 620)
        self.root.configure(bg=COLOR["fondo"])

        self.archivo_actual = None
        self.texto_original = EJEMPLO
        self.tam_fuente = 12

        self.estilos()
        self.cabecera()
        self.controles()
        self.cuerpo()
        self.atajos()

        self.cambiar_integrante()
        self.poner_codigo(EJEMPLO, None)

    # ------------------------------------------------------------ armado
    def estilos(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TCombobox", padding=6)
        style.configure("TButton", padding=7, font=("Segoe UI", 10))
        style.configure("TCheckbutton", background=COLOR["fondo"], font=("Segoe UI", 9))
        style.configure("Run.TButton", background=COLOR["acento"], foreground="white",
                        font=("Segoe UI", 11, "bold"), padding=(16, 8))
        style.map("Run.TButton", background=[("active", "#5144b8")])

    def cabecera(self):
        header = tk.Frame(self.root, bg=COLOR["cabecera"], padx=24, pady=14)
        header.pack(fill="x")
        tk.Label(header, text="LUA  /  GRUPO 5", bg=COLOR["cabecera"], fg="#a99fff",
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tk.Label(header, text="Entorno de pruebas del analizador",
                 bg=COLOR["cabecera"], fg="white",
                 font=("Segoe UI", 19, "bold")).pack(anchor="w", pady=(3, 0))
        tk.Label(header,
                 text="1) Elige integrante y algoritmo   2) Cambia el código   "
                      "3) Elige el análisis y presiona Analizar (F5)",
                 bg=COLOR["cabecera"], fg="#c8c5dc",
                 font=("Segoe UI", 10)).pack(anchor="w", pady=(3, 0))

    def etiqueta(self, padre, texto):
        tk.Label(padre, text=texto, bg=COLOR["fondo"], fg="#55536b",
                 font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 8))

    def controles(self):
        fila1 = tk.Frame(self.root, bg=COLOR["fondo"], padx=22, pady=10)
        fila1.pack(fill="x")

        self.etiqueta(fila1, "INTEGRANTE")
        self.integrante = tk.StringVar(value="Marlo Valle")
        combo = ttk.Combobox(fila1, textvariable=self.integrante, state="readonly",
                             width=20, values=(*INTEGRANTES, TODOS))
        combo.pack(side="left", padx=(0, 16))
        combo.bind("<<ComboboxSelected>>", lambda _e: self.cambiar_integrante())

        self.etiqueta(fila1, "ALGORITMO")
        self.algoritmo = tk.StringVar()
        self.combo_algoritmo = ttk.Combobox(fila1, textvariable=self.algoritmo,
                                            state="readonly", width=40)
        self.combo_algoritmo.pack(side="left", padx=(0, 8))
        self.combo_algoritmo.bind("<<ComboboxSelected>>", lambda _e: self.abrir_algoritmo())

        ttk.Button(fila1, text="Restaurar original",
                   command=self.restaurar).pack(side="left", padx=4)
        ttk.Button(fila1, text="Guardar en archivo",
                   command=self.guardar_archivo).pack(side="left", padx=4)

        ttk.Button(fila1, text="A+", width=3,
                   command=lambda: self.zoom(1)).pack(side="right", padx=(4, 0))
        ttk.Button(fila1, text="A−", width=3,
                   command=lambda: self.zoom(-1)).pack(side="right")

        fila2 = tk.Frame(self.root, bg=COLOR["fondo"], padx=22, pady=0)
        fila2.pack(fill="x", pady=(0, 10))

        self.etiqueta(fila2, "TIPO DE ANÁLISIS")
        self.tipo = tk.StringVar(value="Léxico")
        ttk.Combobox(fila2, textvariable=self.tipo, state="readonly", width=20,
                     values=TIPOS).pack(side="left", padx=(0, 16))

        self.boton_ejemplos = ttk.Menubutton(fila2, text="Insertar error de ejemplo ▾")
        menu = tk.Menu(self.boton_ejemplos, tearoff=False, font=("Segoe UI", 10))
        for nombre, linea in ERRORES_EJEMPLO.items():
            menu.add_command(label=f"{nombre}     →  {linea.splitlines()[0]}",
                             command=lambda l=linea: self.insertar_error(l))
        self.boton_ejemplos["menu"] = menu
        self.boton_ejemplos.pack(side="left", padx=(0, 8))

        ttk.Button(fila2, text="Código de ejemplo",
                   command=lambda: self.poner_codigo(EJEMPLO, None)).pack(side="left", padx=4)
        ttk.Button(fila2, text="Limpiar", command=self.limpiar).pack(side="left", padx=4)

        self.guardar_logs = tk.BooleanVar(value=True)
        ttk.Checkbutton(fila2, text="Guardar log en pruebas/resultados",
                        variable=self.guardar_logs).pack(side="left", padx=(14, 0))

        ttk.Button(fila2, text="▶  Analizar  (F5)", style="Run.TButton",
                   command=self.analizar).pack(side="right")

    def cuerpo(self):
        # El pie va primero con side="bottom" para que nunca quede cortado.
        tk.Label(self.root, text="Python + PLY  •  Analizador léxico, sintáctico y semántico"
                                 "  •  F5 analizar  •  Ctrl+Z deshacer  •  Ctrl+R restaurar",
                 bg=COLOR["fondo"], fg="#77748b",
                 font=("Segoe UI", 9)).pack(side="bottom", pady=(6, 8))
        body = tk.PanedWindow(self.root, orient="horizontal", bg=COLOR["fondo"],
                              sashwidth=8, bd=0)
        body.pack(fill="both", expand=True, padx=22)

        izquierda = tk.Frame(body, bg="white", highlightbackground="#deddea",
                             highlightthickness=1)
        derecha = tk.Frame(body, bg="white", highlightbackground="#deddea",
                           highlightthickness=1)
        body.add(izquierda, stretch="always", minsize=420)
        body.add(derecha, stretch="always", minsize=340)

        # --- editor
        cab = tk.Frame(izquierda, bg="white")
        cab.pack(fill="x", padx=14, pady=(10, 6))
        self.titulo_editor = tk.Label(cab, text="CÓDIGO FUENTE", bg="white",
                                      fg="#29263d", font=("Segoe UI", 10, "bold"))
        self.titulo_editor.pack(side="left")
        self.aviso_cambios = tk.Label(cab, text="", bg="white", fg="#b06a00",
                                      font=("Segoe UI", 9, "bold"))
        self.aviso_cambios.pack(side="right")

        self.posicion = tk.Label(izquierda, text="Línea 1, columna 1", bg="white",
                                 fg="#89869b", font=("Segoe UI", 9))
        self.posicion.pack(side="bottom", anchor="e", padx=14, pady=(2, 8))
        barra_x = ttk.Scrollbar(izquierda, orient="horizontal")
        barra_x.pack(side="bottom", fill="x", padx=12)

        marco = tk.Frame(izquierda, bg=COLOR["editor"])
        marco.pack(fill="both", expand=True, padx=12)
        self.fuente_editor = ("Consolas", self.tam_fuente)
        self.editor = tk.Text(marco, wrap="none", undo=True, font=self.fuente_editor,
                              bg=COLOR["editor"], fg=COLOR["texto_editor"],
                              insertbackground="white", padx=10, pady=8, relief="flat",
                              selectbackground="#5144b8", tabs=("1c",))
        self.numeros = NumerosLinea(marco, self.editor, self.fuente_editor)
        barra_y = ttk.Scrollbar(marco, orient="vertical", command=self.editor.yview)
        barra_x.configure(command=self.editor.xview)

        def al_desplazar(*args):
            barra_y.set(*args)
            self.numeros.redibujar()

        self.editor.configure(yscrollcommand=al_desplazar, xscrollcommand=barra_x.set)
        self.numeros.pack(side="left", fill="y")
        barra_y.pack(side="right", fill="y")
        self.editor.pack(side="left", fill="both", expand=True)
        self.editor.tag_configure("linea_error", background=COLOR["linea_error"])
        self.editor.tag_configure("marcada", background="#3b3470")

        for evento in ("<KeyRelease>", "<ButtonRelease-1>", "<Configure>"):
            self.editor.bind(evento, self.al_editar, add="+")

        # --- resultados
        tk.Label(derecha, text="RESULTADOS", bg="white", fg="#29263d",
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=14, pady=(10, 2))
        tk.Label(derecha, text="Haz clic en un error para ir a su línea",
                 bg="white", fg="#89869b", font=("Segoe UI", 9)).pack(anchor="w", padx=14)
        self.estado = tk.Label(derecha, text="LISTO PARA PROBAR", bg="#eeeafd",
                               fg="#5144b8", anchor="w", padx=12, pady=8,
                               font=("Segoe UI", 10, "bold"))
        self.estado.pack(fill="x", padx=12, pady=8)

        marco_salida = tk.Frame(derecha, bg="white")
        marco_salida.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.salida = tk.Text(marco_salida, wrap="word", font=("Consolas", self.tam_fuente - 1),
                              bg="#fafaff", fg="#28263a", padx=12, pady=10,
                              relief="flat", state="disabled", cursor="arrow")
        barra_s = ttk.Scrollbar(marco_salida, orient="vertical", command=self.salida.yview)
        self.salida.configure(yscrollcommand=barra_s.set)
        barra_s.pack(side="right", fill="y")
        self.salida.pack(side="left", fill="both", expand=True)

        self.salida.tag_configure("titulo", font=("Segoe UI", 10, "bold"),
                                  foreground="#3d3a5c", spacing1=8, spacing3=4)
        self.salida.tag_configure("ok", foreground=COLOR["ok"])
        self.salida.tag_configure("error", foreground=COLOR["error"])
        self.salida.tag_configure("nota", foreground="#77748b")
        self.salida.tag_configure("token", foreground="#4a4766")
        self.salida.tag_bind("error", "<Button-1>", self.ir_a_error)
        self.salida.tag_bind("error", "<Enter>",
                             lambda _e: self.salida.config(cursor="hand2"))
        self.salida.tag_bind("error", "<Leave>",
                             lambda _e: self.salida.config(cursor="arrow"))


    def atajos(self):
        self.root.bind("<F5>", lambda _e: self.analizar())
        self.root.bind("<Control-Return>", lambda _e: self.analizar())
        self.root.bind("<Control-r>", lambda _e: self.restaurar())
        self.root.bind("<Control-plus>", lambda _e: self.zoom(1))
        self.root.bind("<Control-equal>", lambda _e: self.zoom(1))
        self.root.bind("<Control-minus>", lambda _e: self.zoom(-1))

    # ------------------------------------------------------------ archivos
    def archivos_de(self, integrante):
        archivos = sorted(p.name for p in ALGORITMOS.glob("*.lua"))
        if integrante == TODOS:
            return archivos
        clave = INTEGRANTES[integrante][0]
        return [a for a in archivos if clave in a.lower()]

    def usuario(self):
        integrante = self.integrante.get()
        if integrante in INTEGRANTES:
            return INTEGRANTES[integrante][1]
        if self.archivo_actual:
            for clave, usuario in INTEGRANTES.values():
                if clave in self.archivo_actual.name.lower():
                    return usuario
        return "interfaz"

    def cambiar_integrante(self):
        archivos = self.archivos_de(self.integrante.get())
        self.combo_algoritmo["values"] = archivos
        self.algoritmo.set("")
        if not archivos:
            self.mostrar([("No hay algoritmos de este integrante.", "nota")])

    def hay_cambios(self):
        return self.editor.get("1.0", "end-1c") != self.texto_original

    def abrir_algoritmo(self):
        nombre = self.algoritmo.get()
        if not nombre:
            return
        if self.hay_cambios() and not messagebox.askyesno(
                "Cambios sin guardar",
                "El código del editor tiene cambios. ¿Abrir otro algoritmo de todas formas?"):
            self.algoritmo.set(self.archivo_actual.name if self.archivo_actual else "")
            return
        ruta = ALGORITMOS / nombre
        self.poner_codigo(ruta.read_text(encoding="utf-8"), ruta)

        nombre_min = nombre.lower()
        if "semantic" in nombre_min:
            self.tipo.set("Semántico")
        elif "sintactic" in nombre_min:
            self.tipo.set("Sintáctico")
        else:
            self.tipo.set("Léxico")
        self.mostrar([(f"Algoritmo cargado: {nombre}", "titulo"),
                      (f"Análisis sugerido: {self.tipo.get()}. Presiona «Analizar» (F5).",
                       "nota")])
        self.poner_estado("LISTO PARA PROBAR", "#eeeafd", "#5144b8")

    def poner_codigo(self, texto, ruta):
        self.archivo_actual = ruta
        self.texto_original = texto
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", texto)
        self.editor.edit_reset()
        self.editor.mark_set("insert", "1.0")
        self.editor.see("1.0")
        self.titulo_editor.config(
            text=f"CÓDIGO FUENTE  ·  {ruta.name}" if ruta else "CÓDIGO FUENTE  ·  (código libre)")
        self.marcar_errores([])
        self.al_editar()

    def restaurar(self):
        if self.archivo_actual:
            texto = self.archivo_actual.read_text(encoding="utf-8")
        else:
            texto = self.texto_original
        self.poner_codigo(texto, self.archivo_actual)
        self.mostrar([("Código restaurado como estaba en el archivo.", "nota")])
        self.poner_estado("LISTO PARA PROBAR", "#eeeafd", "#5144b8")

    def guardar_archivo(self):
        if not self.archivo_actual:
            messagebox.showinfo("Guardar", "Primero abre un algoritmo de la lista.")
            return
        if not messagebox.askyesno(
                "Guardar en archivo",
                f"¿Sobrescribir {self.archivo_actual.name} con el código del editor?\n\n"
                "No hace falta para analizar: el análisis usa lo que ves en el editor.\n"
                "Para deshacerlo después: git checkout -- src/pruebas/algoritmos/"):
            return
        texto = self.editor.get("1.0", "end-1c")
        self.archivo_actual.write_text(texto, encoding="utf-8")
        self.texto_original = texto
        self.al_editar()

    def limpiar(self):
        self.poner_codigo("", None)
        self.algoritmo.set("")
        self.mostrar([])
        self.poner_estado("LISTO PARA PROBAR", "#eeeafd", "#5144b8")

    def insertar_error(self, linea):
        texto = self.editor.get("1.0", "end-1c")
        if texto and not texto.endswith("\n"):
            self.editor.insert("end-1c", "\n")
        inicio = int(self.editor.index("end-1c").split(".")[0])
        self.editor.insert("end-1c", linea + "\n")
        fin = inicio + linea.count("\n")
        self.editor.tag_remove("marcada", "1.0", "end")
        self.editor.tag_add("marcada", f"{inicio}.0", f"{fin}.end+1c")
        self.editor.see(f"{fin}.0")
        self.al_editar()
        self.mostrar([(f"Se agregó en la línea {inicio}:", "titulo"), (linea, "token"),
                      ("Presiona «Analizar» (F5) para ver el error.", "nota")])

    # ------------------------------------------------------------ editor
    def al_editar(self, _evento=None):
        linea, columna = self.editor.index("insert").split(".")
        self.posicion.config(text=f"Línea {linea}, columna {int(columna) + 1}")
        if self.hay_cambios():
            self.aviso_cambios.config(text="● modificado")
        else:
            self.aviso_cambios.config(text="")
        self.numeros.redibujar()

    def zoom(self, paso):
        self.tam_fuente = max(8, min(28, self.tam_fuente + paso))
        self.fuente_editor = ("Consolas", self.tam_fuente)
        self.editor.config(font=self.fuente_editor)
        self.salida.config(font=("Consolas", self.tam_fuente - 1))
        self.numeros.fuente = self.fuente_editor
        self.numeros.config(width=max(46, self.tam_fuente * 4))
        self.root.after(10, self.numeros.redibujar)

    def marcar_errores(self, errores):
        self.editor.tag_remove("linea_error", "1.0", "end")
        lineas = set()
        for error in errores:
            encontrada = RE_LINEA.search(error)
            if encontrada:
                lineas.add(int(encontrada.group(1)))
        for linea in lineas:
            self.editor.tag_add("linea_error", f"{linea}.0", f"{linea}.end+1c")
        self.numeros.lineas_error = lineas
        self.numeros.redibujar()

    def ir_a_error(self, evento):
        indice = self.salida.index(f"@{evento.x},{evento.y}")
        texto = self.salida.get(f"{indice} linestart", f"{indice} lineend")
        linea = RE_LINEA.search(texto)
        if not linea:
            return
        columna = RE_COLUMNA.search(texto)
        col = int(columna.group(1)) - 1 if columna else 0
        destino = f"{linea.group(1)}.{col}"
        self.editor.mark_set("insert", destino)
        self.editor.see(destino)
        self.editor.focus_set()
        self.al_editar()

    # ------------------------------------------------------------ salida
    def mostrar(self, partes):
        self.salida.config(state="normal")
        self.salida.delete("1.0", "end")
        for texto, estilo in partes:
            self.salida.insert("end", texto + "\n", estilo)
        self.salida.config(state="disabled")
        self.salida.see("1.0")

    def poner_estado(self, texto, fondo, color):
        self.estado.config(text=texto, bg=fondo, fg=color)

    @staticmethod
    def lista_errores(errores, sin_errores):
        if not errores:
            return [(sin_errores, "ok")]
        return [(e, "error") for e in errores]

    # ------------------------------------------------------------ análisis
    def analizar(self):
        codigo = self.editor.get("1.0", "end-1c")
        self.editor.tag_remove("marcada", "1.0", "end")
        if not codigo.strip():
            self.mostrar([("Escribe, pega o abre un código Lua antes de analizar.", "nota")])
            self.poner_estado("SIN CÓDIGO", "#fff1d8", "#946200")
            return

        tipo = self.tipo.get()
        nombre = self.archivo_actual.name if self.archivo_actual else "codigo_libre.lua"
        encabezado = f"Archivo: {nombre}" + (" (modificado)" if self.hay_cambios() else "")
        partes = [(encabezado, "nota")]
        todos_errores = []
        logs = []

        try:
            if tipo in ("Léxico", "Completo (3 fases)"):
                tokens, errores = fase_lexica(codigo)
                todos_errores += errores
                partes += [(f"ANÁLISIS LÉXICO  ·  {len(tokens)} tokens  ·  "
                            f"{len(errores)} error(es)", "titulo")]
                partes += self.lista_errores(errores, "No se encontraron errores léxicos.")
                if tipo == "Léxico":
                    partes += [("TOKENS RECONOCIDOS", "titulo")]
                    partes += [(t, "token") for t in tokens] or [("(ninguno)", "nota")]
                logs.append(("lexico", [encabezado, *tokens, "",
                                        *(errores or ["No se encontraron errores lexicos."])]))

            if tipo == "Sintáctico":
                errores = analizar_sintactico(codigo)
                todos_errores += errores
                partes += [("ANÁLISIS SINTÁCTICO", "titulo")]
                partes += self.lista_errores(errores, "No se encontraron errores sintácticos.")
                logs.append(("sintactico", [encabezado, *(errores or
                             ["No se encontraron errores sintacticos."])]))

            if tipo == "Completo (3 fases)":
                errores = solo_sintacticos(analizar_sintactico(codigo))
                todos_errores += errores
                partes += [("ANÁLISIS SINTÁCTICO", "titulo")]
                partes += self.lista_errores(errores, "No se encontraron errores sintácticos.")
                logs.append(("sintactico", [encabezado, *(errores or
                             ["No se encontraron errores sintacticos."])]))

            if tipo == "Semántico" or (tipo == "Completo (3 fases)" and not todos_errores):
                errores = analizar_semantico(codigo)
                todos_errores += errores
                partes += [("ANÁLISIS SEMÁNTICO", "titulo")]
                partes += self.lista_errores(errores, "No se encontraron errores semánticos.")
                if tipo == "Semántico" and errores and not any(
                        "sem" in e.lower()[:16] for e in errores):
                    partes += [("El semántico no corre si hay errores léxicos o "
                                "sintácticos: no hay un árbol confiable.", "nota")]
                logs.append(("semantico", [encabezado, "Analisis semantico del programa.",
                                           *(errores or ["No se encontraron errores semanticos."])]))
            elif tipo == "Completo (3 fases)":
                partes += [("ANÁLISIS SEMÁNTICO", "titulo"),
                           ("No se ejecuta: primero corrige los errores léxicos o "
                            "sintácticos (no hay un árbol confiable).", "nota")]

            if self.guardar_logs.get():
                rutas = [guardar_log(fase, self.usuario(), lineas) for fase, lineas in logs]
                partes += [("", "nota")]
                partes += [(f"Log generado: {r.relative_to(BASE_DIR.parent)}", "nota")
                           for r in rutas]

            self.mostrar(partes)
            self.marcar_errores(todos_errores)
            if todos_errores:
                self.poner_estado(f"{tipo.upper()}  •  {len(todos_errores)} ERROR(ES) ENCONTRADO(S)",
                                  "#ffe9e8", COLOR["error"])
            else:
                self.poner_estado(f"{tipo.upper()}  •  SIN ERRORES", "#e4f6eb", COLOR["ok"])

        except Exception as error:
            self.mostrar([("No se pudo completar el análisis.", "titulo"),
                          (f"{type(error).__name__}: {error}", "error"),
                          (traceback.format_exc(), "nota")])
            self.poner_estado("ERROR AL EJECUTAR", "#ffe9e8", COLOR["error"])


if __name__ == "__main__":
    ventana = tk.Tk()
    InterfazLua(ventana)
    ventana.mainloop()

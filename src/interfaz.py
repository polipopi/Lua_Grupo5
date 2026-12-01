import tkinter as tk
from tkinter import ttk
from pathlib import Path

from lexer import lexer
from parser import analizar as analizar_sintactico
from semantico import analizar as analizar_semantico


EJEMPLO = '''-- Prueba rápida de Lua
local nombre = "Paula"
local edad = 21
local total = edad + 5

print("Hola " .. nombre)
print(total)
'''


class InterfazLua:
    def __init__(self, root):
        self.root = root
        self.root.title("Analizador de Lua | Grupo 5")
        self.root.geometry("1100x720")
        self.root.minsize(850, 600)
        self.root.configure(bg="#f4f6fb")

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TCombobox", padding=7)
        style.configure("TButton", padding=8, font=("Segoe UI", 10))
        style.configure("Run.TButton", background="#6658d3", foreground="white",
                        font=("Segoe UI", 10, "bold"))
        style.map("Run.TButton", background=[("active", "#5144b8")])

        header = tk.Frame(root, bg="#19172d", padx=24, pady=18)
        header.pack(fill="x")
        tk.Label(header, text="LUA  /  GRUPO 5", bg="#19172d", fg="#a99fff",
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tk.Label(header, text="Entorno de pruebas del analizador",
                 bg="#19172d", fg="white",
                 font=("Segoe UI", 21, "bold")).pack(anchor="w", pady=(5, 0))
        tk.Label(header, text="Escribe o pega tu código y revisa los resultados.",
                 bg="#19172d", fg="#c8c5dc",
                 font=("Segoe UI", 10)).pack(anchor="w", pady=(4, 0))

        controls = tk.Frame(root, bg="#f4f6fb", padx=22, pady=14)
        controls.pack(fill="x")
        tk.Label(controls, text="TIPO DE ANÁLISIS", bg="#f4f6fb", fg="#55536b",
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        self.tipo = tk.StringVar(value="Semántico")
        self.selector = ttk.Combobox(
            controls, textvariable=self.tipo, state="readonly", width=18,
            values=("Léxico", "Sintáctico", "Semántico")
        )
        self.selector.pack(side="left", padx=(12, 18))
        ttk.Button(controls, text="Cargar ejemplo", command=self.cargar_ejemplo).pack(side="left")
        ttk.Button(controls, text="Limpiar", command=self.limpiar).pack(side="left", padx=8)
        ttk.Button(controls, text="Analizar código", style="Run.TButton",
                   command=self.analizar).pack(side="right")

        body = tk.Frame(root, bg="#f4f6fb", padx=22, pady=(0, 20))
        body.pack(fill="both", expand=True)
        left = tk.Frame(body, bg="white", highlightbackground="#deddea",
                        highlightthickness=1)
        left.pack(side="left", fill="both", expand=True, padx=(0, 10))
        right = tk.Frame(body, bg="white", highlightbackground="#deddea",
                         highlightthickness=1)
        right.pack(side="left", fill="both", expand=True, padx=(10, 0))

        self.panel(left, "CÓDIGO FUENTE", "Pega aquí el código Lua")
        self.editor = tk.Text(left, wrap="none", undo=True, font=("Consolas", 11),
                              bg="#171626", fg="#e8e6f3", insertbackground="white",
                              padx=14, pady=14, relief="flat",
                              selectbackground="#5144b8")
        self.editor.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.editor.insert("1.0", EJEMPLO)

        self.panel(right, "RESULTADOS", "Salida del analizador")
        self.estado = tk.Label(right, text="LISTO PARA PROBAR", bg="#eeeafd",
                               fg="#5144b8", anchor="w", padx=12, pady=8,
                               font=("Segoe UI", 9, "bold"))
        self.estado.pack(fill="x", padx=12, pady=(0, 8))
        self.salida = tk.Text(right, wrap="word", font=("Consolas", 10),
                              bg="#fafaff", fg="#28263a", padx=14, pady=12,
                              relief="flat", state="disabled")
        self.salida.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        footer = tk.Label(root, text="Python + PLY  •  Analizador léxico, sintáctico y semántico",
                          bg="#f4f6fb", fg="#77748b", font=("Segoe UI", 9))
        footer.pack(pady=(0, 10))

    def panel(self, parent, titulo, subtitulo):
        tk.Label(parent, text=titulo, bg="white", fg="#29263d",
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=14, pady=(13, 2))
        tk.Label(parent, text=subtitulo, bg="white", fg="#89869b",
                 font=("Segoe UI", 9)).pack(anchor="w", padx=14, pady=(0, 10))

    def cargar_ejemplo(self):
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", EJEMPLO)
        self.mostrar("Ejemplo cargado. Selecciona el análisis y presiona «Analizar código».")

    def limpiar(self):
        self.editor.delete("1.0", "end")
        self.mostrar("")
        self.estado.config(text="LISTO PARA PROBAR", bg="#eeeafd", fg="#5144b8")

    def mostrar(self, texto):
        self.salida.config(state="normal")
        self.salida.delete("1.0", "end")
        self.salida.insert("1.0", texto)
        self.salida.config(state="disabled")

    def analizar(self):
        codigo = self.editor.get("1.0", "end-1c")
        if not codigo.strip():
            self.mostrar("Escribe o pega un código Lua antes de analizar.")
            self.estado.config(text="SIN CÓDIGO", bg="#fff1d8", fg="#946200")
            return

        tipo = self.tipo.get()
        try:
            if tipo == "Léxico":
                lexer.lineno = 1
                lexer.errors = []
                lexer.input(codigo)
                tokens = []
                while True:
                    token = lexer.token()
                    if token is None:
                        break
                    tokens.append(
                        f"Token: {token.type:<12} Valor: {str(token.value):<18} "
                        f"Línea: {token.lineno}"
                    )
                errores = list(lexer.errors)
                partes = ["TOKENS RECONOCIDOS", "=" * 48]
                partes.extend(tokens or ["No se reconocieron tokens."])
                partes.extend(["", "ERRORES LÉXICOS", "=" * 48])
                partes.extend(errores or ["No se encontraron errores léxicos."])
                resultado = "\n".join(partes)
                correcto = not errores

            elif tipo == "Sintáctico":
                errores = analizar_sintactico(codigo)
                resultado = "\n".join(errores) if errores else "No se encontraron errores sintácticos."
                correcto = not errores

            else:
                errores = analizar_semantico(codigo)
                resultado = "\n".join(errores) if errores else "No se encontraron errores semánticos."
                correcto = not errores

            self.mostrar(resultado)
            if correcto:
                self.estado.config(text=f"{tipo.upper()}  •  SIN ERRORES",
                                   bg="#e4f6eb", fg="#187443")
            else:
                self.estado.config(text=f"{tipo.upper()}  •  SE ENCONTRARON ERRORES",
                                   bg="#ffe9e8", fg="#b42318")

        except Exception as error:
            self.mostrar(f"No se pudo completar el análisis.\n\n{type(error).__name__}: {error}")
            self.estado.config(text="ERROR AL EJECUTAR", bg="#ffe9e8", fg="#b42318")


if __name__ == "__main__":
    ventana = tk.Tk()
    app = InterfazLua(ventana)
    ventana.mainloop()

# -*- coding: utf-8 -*-
import os, shutil, sys
import tkinter as tk
from tkinter import ttk, messagebox
from . import audio, banco, config, historial
from .runner import Runner, VozWorker
from .resultados_ui import Resultados, Historial
from .escritura_ui import Escritura, EscrituraLibre, ResultadosEscritura
from datetime import date, datetime
FUENTE = "Segoe UI"


class App(tk.Tk):
    def __init__(self, simular=False):
        try:
            import ctypes; ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
        super().__init__()
        self.title("Linguaskill General · Simulador de práctica")
        w = min(1100, self.winfo_screenwidth() - 60); h = min(780, self.winfo_screenheight() - 110)
        self.geometry("%dx%d+30+20" % (w, h)); self.minsize(min(900, w), min(600, h))
        self.aj = config.ajustes(); self.simular = simular or bool(os.environ.get("SPEAKING_SIM"))
        st = ttk.Style(self)
        try: st.theme_use("vista")
        except tk.TclError: st.theme_use("clam")
        st.configure("TButton", font=(FUENTE, 10), padding=5)
        st.configure("Big.TButton", font=(FUENTE, 11, "bold"), padding=8)
        self.voz = VozWorker(self.aj)
        self.cont = ttk.Frame(self); self.cont.pack(fill="both", expand=True)
        self.actual = None; self.area = "speaking"
        self.protocol("WM_DELETE_WINDOW", self._cerrar)
        self.inicio()

    def _poner(self, frame):
        if self.actual is not None:
            if isinstance(self.actual, (Runner, Escritura)): self.actual._detener_todo()
            self.actual.destroy()
        self.actual = frame; frame.pack(fill="both", expand=True)

    def _cerrar(self):
        if isinstance(self.actual, (Runner, Escritura)) and not messagebox.askyesno("Salir", "Hay un test en curso. ¿Salir igualmente?"):
            return
        if isinstance(self.actual, (Runner, Escritura)): self.actual._detener_todo()
        self.destroy()

    # ---------------------------------------------------------- navegación
    def inicio(self, area=None):
        if area: self.area = area
        if isinstance(self.actual, (Runner, Escritura)): self.actual._detener_todo()
        self._poner(Inicio(self))

    def escribir(self, modo, test, tareas, libre=None):
        self._poner(Escritura(self, modo, test, tareas, libre))

    def escritura_libre(self): self._poner(EscrituraLibre(self))

    def mostrar_resultados_escritura(self, carpeta):
        self._poner(ResultadosEscritura(self, carpeta))

    def iniciar(self, modo, test, partes, borrar=None):
        if borrar: self.borrar_carpeta(borrar)
        self._poner(Runner(self, modo, test, partes, self.aj))

    def mostrar_resultados(self, carpeta, analizar):
        self._poner(Resultados(self, carpeta, analizar))

    def historial(self): self._poner(Historial(self))

    def borrar_carpeta(self, nombre):
        shutil.rmtree(config.RESULTADOS / nombre, ignore_errors=True)
        h = [e for e in historial.cargar() if e["carpeta"] != nombre]; historial.guardar(h)


class Inicio(ttk.Frame):
    def __init__(self, app):
        super().__init__(app.cont); self.app = app; self.area = app.area
        self.columnconfigure(0, weight=1); self.rowconfigure(2, weight=1)
        cab = ttk.Frame(self); cab.grid(row=0, column=0, sticky="ew", padx=20, pady=(14, 0))
        ttk.Label(cab, text="Linguaskill General", font=(FUENTE, 20, "bold")).pack(side="left")
        self.v_area = tk.StringVar(value=self.area)
        for val, txt in (("speaking", "🎤 Speaking"), ("writing", "✍ Writing")):
            ttk.Radiobutton(cab, text=txt, value=val, variable=self.v_area, style="Toolbutton",
                            command=lambda: self.app.inicio(self.v_area.get())).pack(side="left", padx=(14 if val == "speaking" else 2, 0))
        ttk.Button(cab, text="⚙ Ajustes", command=self.ajustes).pack(side="right")
        ttk.Button(cab, text="📈 Historial y progreso", command=app.historial).pack(side="right", padx=6)
        ttk.Label(self, text=self._subtitulo(), foreground="#555").grid(row=1, column=0, sticky="w", padx=20, pady=(2, 8))
        zona = ttk.Frame(self); zona.grid(row=2, column=0, sticky="nsew", padx=20)
        zona.columnconfigure(0, weight=3); zona.columnconfigure(1, weight=1); zona.rowconfigure(0, weight=1)
        self._lista_tests(zona)
        if self.area == "speaking": self._panel_speaking(zona)
        else: self._panel_writing(zona)
        pie = ttk.Label(self, foreground="#777", font=(FUENTE, 9), text=self._pie())
        pie.grid(row=3, column=0, sticky="w", padx=20, pady=8)

    def _subtitulo(self):
        txt = ("Modo examen = sin pausa, sin plantillas, sin ver nada que no veas en el examen real."
               if self.area == "speaking" else
               "Examen = email (≥50 palabras, 25 %) + essay (≥250 palabras, 75 %) en 55 min. Práctica = una tarea con plantilla y modelo.")
        f = (self.app.aj.get("fecha_examen") or "").strip()
        try:
            d = (date.fromisoformat(f) - date.today()).days
            txt = "Examen: %s (%s) · %s" % (f, "faltan %d días" % d if d >= 0 else "ya pasó", txt)
        except ValueError:
            pass
        return txt

    def _lista_tests(self, zona):
        wr = self.area == "writing"
        n_tests = banco.n_tests_escritura() if wr else banco.n_tests()
        g = ttk.LabelFrame(zona, text="Tests completos (modo examen, %s)" % ("55 min" if wr else "~12 min"))
        g.grid(row=0, column=0, sticky="nsew", padx=(0, 12)); g.columnconfigure(0, weight=1); g.rowconfigure(0, weight=1)
        cv = tk.Canvas(g, highlightthickness=0); sb = ttk.Scrollbar(g, command=cv.yview)
        cv.configure(yscrollcommand=sb.set); cv.grid(row=0, column=0, sticky="nsew"); sb.grid(row=0, column=1, sticky="ns")
        inner = ttk.Frame(cv); win = cv.create_window(0, 0, window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        cv.bind("<Configure>", lambda e: cv.itemconfigure(win, width=e.width))
        cv.bind_all("<MouseWheel>", lambda e: cv.yview_scroll(int(-e.delta / 120), "units") if cv.winfo_exists() else None)
        hechos = historial.tests_hechos(self.area)
        for c in range(3): inner.columnconfigure(c, weight=1)
        for n in range(1, n_tests + 1):
            f = tk.Frame(inner, bd=1, relief="solid", bg="#F0FDF4" if n in hechos else "white", padx=8, pady=6)
            f.grid(row=(n - 1) // 3, column=(n - 1) % 3, padx=6, pady=5, sticky="nsew")
            tk.Label(f, text="Test %d" % n, font=(FUENTE, 13, "bold"), bg=f["bg"]).pack(anchor="w")
            e = hechos.get(n)
            if e and wr:
                r = e.get("resumen") or {}
                txt = "✔ %s\nemail %s · essay %s palabras%s" % (
                    historial.etiqueta_fecha(e), r.get("email", {}).get("palabras", "–"), r.get("essay", {}).get("palabras", "–"),
                    (" · nota IA %s" % e["nota_ia"]) if e.get("nota_ia") else "")
            elif e:
                m = historial.media_test(e.get("resumen") or {})
                txt = "✔ %s\n%d wpm · %d pausas%s" % (historial.etiqueta_fecha(e), m["wpm"], m["pausas"],
                                                    (" · nota IA %s" % e["nota_ia"]) if e.get("nota_ia") else "")
            else:
                txt = "Sin hacer"
            tk.Label(f, text=txt, font=(FUENTE, 9), fg="#444", bg=f["bg"], justify="left", wraplength=190).pack(anchor="w")
            ttk.Button(f, text="Repetir" if e else "Empezar", command=lambda n=n: self.empezar_test(n)).pack(anchor="w", pady=(4, 0))

    def _panel_speaking(self, zona):
        p = ttk.LabelFrame(zona, text="Practicar una parte suelta"); p.grid(row=0, column=1, sticky="new")
        ttk.Label(p, text="Con pausa, repetición,\nplantillas, audio y modelo.", foreground="#555").pack(anchor="w", padx=10, pady=(8, 4))
        ttk.Label(p, text="Ejercicio (Test nº):").pack(anchor="w", padx=10)
        self.v_n = tk.IntVar(value=1)
        ttk.Spinbox(p, from_=1, to=banco.n_tests(), textvariable=self.v_n, width=5).pack(anchor="w", padx=10, pady=(0, 8))
        for parte in banco.PARTES:
            ttk.Button(p, text=banco.NOMBRES[parte], command=lambda q=parte: self.practicar(q)).pack(fill="x", padx=10, pady=2)
        ttk.Label(p, text="").pack()

    def _panel_writing(self, zona):
        p = ttk.LabelFrame(zona, text="Practicar una tarea suelta"); p.grid(row=0, column=1, sticky="new")
        ttk.Label(p, text="Con plantilla, cuenta atrás\nopcional, pausa y modelo.", foreground="#555").pack(anchor="w", padx=10, pady=(8, 4))
        ttk.Label(p, text="Ejercicio (Test nº):").pack(anchor="w", padx=10)
        self.v_n = tk.IntVar(value=1)
        ttk.Spinbox(p, from_=1, to=banco.n_tests_escritura(), textvariable=self.v_n, width=5).pack(anchor="w", padx=10, pady=(0, 8))
        for k in banco.TAREAS_W:
            ttk.Button(p, text=banco.NOMBRES_W[k], command=lambda q=k: self.app.escribir("practica", self.v_n.get(), [q])).pack(fill="x", padx=10, pady=2)
        ttk.Separator(p).pack(fill="x", padx=10, pady=10)
        ttk.Label(p, text="Tu propio enunciado\n(libro, otra fuente…)", foreground="#555").pack(anchor="w", padx=10)
        ttk.Button(p, text="✍ Tarea libre", command=self.app.escritura_libre).pack(fill="x", padx=10, pady=(4, 12))

    def _pie(self):
        from .analisis import modelo_descargado
        m = self.app.aj["modelo_whisper"]
        if self.area == "writing":
            return "Banco: %s" % banco.cargar_escritura()["fuente"]
        return ("Banco: %s · Modelo Whisper '%s': %s · Voz: %s%s" % (
            banco.cargar()["fuente"], m, "descargado" if modelo_descargado(m) else "se descargará en la primera transcripción",
            self.app.aj["tts"], " · MODO SIMULADO (sin micrófono)" if self.app.simular else ""))

    def empezar_test(self, n):
        if self.area == "writing":
            if messagebox.askyesno("Modo examen", "Test %d de Writing: email + essay en 55 minutos con un único contador, sin pausa ni plantillas.\n\n¿Empezar?" % n):
                self.app.escribir("examen", n, list(banco.TAREAS_W))
            return
        if messagebox.askyesno("Modo examen", "Test %d completo: sin pausa y con temporizadores reales (≈12 min).\n\nEstate en un sitio tranquilo con el micrófono listo. ¿Empezar?" % n):
            self.app.iniciar("examen", n, list(banco.PARTES))

    def practicar(self, parte):
        self.app.iniciar("practica", self.v_n.get(), [parte])

    def ajustes(self):
        v = tk.Toplevel(self); v.title("Ajustes"); v.transient(self); v.grab_set()
        a = self.app.aj; vars_ = {}
        ttk.Label(v, text="Modelo Whisper (small = más rápido, medium = más preciso)").grid(row=0, column=0, padx=10, pady=(10, 2), sticky="w")
        vars_["modelo_whisper"] = tk.StringVar(value=a["modelo_whisper"])
        ttk.Combobox(v, textvariable=vars_["modelo_whisper"], values=["small", "medium"], state="readonly").grid(row=1, column=0, padx=10, sticky="ew")
        ttk.Label(v, text="Voz de los audios").grid(row=2, column=0, padx=10, pady=(10, 2), sticky="w")
        vars_["tts"] = tk.StringVar(value=a["tts"])
        ttk.Combobox(v, textvariable=vars_["tts"], values=["auto", "local", "edge"], state="readonly").grid(row=3, column=0, padx=10, sticky="ew")
        ttk.Label(v, text="auto = voz neuronal si hay internet (solo se envía el texto del ejercicio), si no voz local.\nlocal = siempre sin internet.", foreground="#666").grid(row=4, column=0, padx=10, sticky="w")
        ttk.Label(v, text="Micrófono").grid(row=5, column=0, padx=10, pady=(10, 2), sticky="w")
        devs = ["(por defecto de Windows)"]
        try:
            import sounddevice as sd
            devs += ["%d: %s" % (i, d["name"]) for i, d in enumerate(sd.query_devices()) if d["max_input_channels"] > 0]
        except Exception: pass
        cur = a.get("dispositivo_entrada"); vars_["mic"] = tk.StringVar(value=devs[0])
        for d in devs:
            if cur is not None and d.startswith("%s:" % cur): vars_["mic"].set(d)
        ttk.Combobox(v, textvariable=vars_["mic"], values=devs, state="readonly", width=50).grid(row=6, column=0, padx=10, sticky="ew")
        ttk.Label(v, text="Fecha del examen (AAAA-MM-DD, opcional)").grid(row=8, column=0, padx=10, pady=(10, 2), sticky="w")
        vars_["fecha"] = tk.StringVar(value=a.get("fecha_examen", ""))
        ttk.Entry(v, textvariable=vars_["fecha"]).grid(row=9, column=0, padx=10, sticky="ew")
        def ok():
            a["fecha_examen"] = vars_["fecha"].get().strip()
            a["modelo_whisper"] = vars_["modelo_whisper"].get(); a["tts"] = vars_["tts"].get()
            m = vars_["mic"].get(); a["dispositivo_entrada"] = int(m.split(":")[0]) if ":" in m else None
            config.guardar_ajustes({k: a[k] for k in config.DEFECTO}); v.destroy(); self.app.inicio()
        ttk.Button(v, text="Guardar", command=ok).grid(row=10, column=0, pady=12)


def main():
    App(simular="--simular" in sys.argv).mainloop()

# -*- coding: utf-8 -*-
"""Pantallas del módulo Writing: escribir (examen / práctica / libre), configurar tarea libre y resultados."""
import json, time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime
from . import banco, historial, plantillas
from . import escritura_exportar as exp
from .escritura_analisis import analizar, fmt_tiempo
from .config import RESULTADOS

FUENTE = "Segoe UI"
NARANJA, VERDE, ROJO, GRIS = "#F28C28", "#2E9E4F", "#DC2626", "#E5E7EB"
AUTOGUARDADO = 30          # segundos (se multiplica por la escala de tiempos en pruebas)


def _mmss(seg):
    seg = max(0, int(seg + 0.999)); return "%d:%02d" % (seg // 60, seg % 60)


class Escritura(ttk.Frame):
    """modo: examen (email + essay, un solo contador de 55 min) | practica (tarea suelta) | libre."""

    def __init__(self, app, modo, test, tareas, libre=None):
        super().__init__(app.cont)
        self.app, self.modo, self.test, self.libre = app, modo, test, libre
        self.esc = app.aj.get("escala_tiempos", 1.0)
        self.examen = modo == "examen"
        ahora = datetime.now(); base = ahora.strftime("%Y-%m-%d_%H%M")
        if modo == "libre": self.carpeta = "%s_WritingLibre_%s" % (base, libre["tipo"])
        elif self.examen: self.carpeta = "%s_Writing%02d" % (base, test)
        else: self.carpeta = "%s_Writing%02d_%s" % (base, test, tareas[0])
        (RESULTADOS / self.carpeta).mkdir(parents=True, exist_ok=True)
        self.fecha = ahora.isoformat(timespec="seconds")
        self.T = {}
        if libre:
            self.T["libre"] = dict(tipo=libre["tipo"], enunciado=libre["enunciado"].strip(), ejercicio=None, modo_tarea="libre")
        else:
            for k in tareas:
                ej = banco.tarea_escritura(k, test)
                self.T[k] = dict(tipo=k, enunciado=exp.enunciado(k, ej), ejercicio=ej, modo_tarea=modo)
        self.claves = list(self.T)
        self.act = self.claves[0]
        self.t_task = {k: 0.0 for k in self.claves}; self.total = 0.0
        self.pausado = False; self.terminado = False; self.avisado15 = False
        self.ultimo = time.monotonic(); self.ult_guardado = self.ultimo
        self.textos = {}; self.v_cuenta = tk.BooleanVar(value=True)
        self._ui()
        self.mostrar(self.act)
        self._job = self.after(200, self._tick)

    # ------------------------------------------------------------ interfaz
    def _ui(self):
        self.columnconfigure(0, weight=1); self.rowconfigure(1, weight=1)
        cab = ttk.Frame(self); cab.grid(row=0, column=0, sticky="ew", padx=20, pady=(12, 0))
        self.l_tarea = ttk.Label(cab, text="", font=(FUENTE, 15, "bold")); self.l_tarea.pack(side="left")
        self.tabs = {}
        if len(self.claves) > 1:
            for k in self.claves:
                b = ttk.Button(cab, text=banco.NOMBRES_W[k], command=lambda k=k: self.mostrar(k)); b.pack(side="left", padx=(12, 0))
                self.tabs[k] = b
        etiqueta = {"examen": "EXAMEN · Test %d", "practica": "PRÁCTICA · Test %d", "libre": "TAREA LIBRE"}[self.modo]
        ttk.Label(cab, text=etiqueta % self.test if "%d" in etiqueta else etiqueta, foreground="#666").pack(side="right", padx=(12, 0))
        self.l_cuenta = ttk.Label(cab, text="", font=(FUENTE, 24, "bold")); self.l_cuenta.pack(side="right")
        cen = ttk.Frame(self); cen.grid(row=1, column=0, sticky="nsew", padx=20, pady=8)
        cen.columnconfigure(0, weight=1); cen.rowconfigure(1, weight=1)
        self.t_enun = tk.Text(cen, wrap="word", height=8, font=(FUENTE, 12), relief="solid", bd=1, padx=12, pady=8,
                              state="disabled", bg="#F8FAFC")
        self.t_enun.grid(row=0, column=0, sticky="ew")
        self.zona = ttk.Frame(cen); self.zona.grid(row=1, column=0, sticky="nsew", pady=(8, 0))
        self.zona.columnconfigure(0, weight=1); self.zona.rowconfigure(0, weight=1)
        for k in self.claves:
            t = tk.Text(self.zona, wrap="word", font=("Calibri", 13), relief="solid", bd=1, padx=12, pady=10, undo=True)
            t.grid(row=0, column=0, sticky="nsew"); t.grid_remove(); self.textos[k] = t
        if self.modo == "practica":
            self.f_pl = ttk.LabelFrame(cen, text="Plantilla (solo práctica)"); self.f_pl.grid(row=0, column=1, rowspan=2, sticky="nsew", padx=(10, 0))
            cen.columnconfigure(1, weight=0)
            self.t_pl = tk.Text(self.f_pl, wrap="word", width=34, font=(FUENTE, 10), state="disabled", bg="#FFFBEB", relief="flat")
            self.t_pl.pack(fill="both", expand=True, padx=4, pady=4)
        inf = ttk.Frame(self); inf.grid(row=2, column=0, sticky="ew", padx=20)
        inf.columnconfigure(0, weight=1)
        self.barra = tk.Canvas(inf, height=14, bg=GRIS, highlightthickness=0); self.barra.grid(row=0, column=0, sticky="ew")
        self.l_stats = tk.Label(inf, text="", font=(FUENTE, 12, "bold"), anchor="w"); self.l_stats.grid(row=1, column=0, sticky="w")
        self.l_aviso = ttk.Label(inf, text="", foreground="#B45309", font=(FUENTE, 11)); self.l_aviso.grid(row=2, column=0, sticky="w")
        bot = ttk.Frame(self); bot.grid(row=3, column=0, sticky="ew", padx=20, pady=(4, 12))
        if self.examen:
            ttk.Button(bot, text="Abandonar", command=self.abandonar).pack(side="right")
            ttk.Button(bot, text="✔ Entregar test", style="Big.TButton", command=self.entregar).pack(side="right", padx=8)
        else:
            if self.modo == "practica":
                ttk.Checkbutton(bot, text="Cuenta atrás (15 min email / 40 min essay)", variable=self.v_cuenta).pack(side="left")
                self.v_pl = tk.BooleanVar(value=True)
                ttk.Checkbutton(bot, text="Plantilla", variable=self.v_pl, command=self._toggle_pl).pack(side="left", padx=(12, 0))
            self.b_pausa = ttk.Button(bot, text="⏸ Pausa", command=self.toggle_pausa); self.b_pausa.pack(side="left", padx=8)
            ttk.Button(bot, text="✖ Salir", command=self.abandonar).pack(side="right")
            ttk.Button(bot, text="✔ Terminar", style="Big.TButton", command=self.entregar).pack(side="right", padx=8)
        self.barra.bind("<Configure>", lambda e: self._barra())

    def _toggle_pl(self):
        (self.f_pl.grid if self.v_pl.get() else self.f_pl.grid_remove)()

    def mostrar(self, k):
        self.textos[self.act].grid_remove(); self.act = k; self.textos[k].grid()
        if not self.pausado: self.textos[k].config(state="normal"); self.textos[k].focus_set()
        t = self.T[k]
        self.l_tarea.config(text=banco.NOMBRES_W[k] if k in banco.NOMBRES_W else "Tarea libre · %s" % t["tipo"])
        self.t_enun.config(state="normal"); self.t_enun.delete("1.0", "end")
        self.t_enun.insert("1.0", t["enunciado"]); self.t_enun.config(state="disabled")
        for kk, b in self.tabs.items(): b.state(["pressed"] if kk == k else ["!pressed"])
        if self.modo == "practica":
            p = plantillas.cargar()[t["tipo"]]
            self.t_pl.config(state="normal"); self.t_pl.delete("1.0", "end")
            self.t_pl.insert("1.0", "ABRIR\n%s\n\nCONECTORES\n%s\n\nCERRAR\n%s\n\nOJO\n%s" % (p["apertura"], p["conectores"], p["cierre"], p["ojo"]))
            self.t_pl.config(state="disabled")
        self._stats()

    # ------------------------------------------------------------ tiempo
    def _limite_tarea(self):
        if self.examen: return None
        if self.modo == "libre":
            m = self.libre.get("minutos") or 0
            return m * 60 * self.esc if m else None
        return banco.MINUTOS_SUGERIDOS[self.act] * 60 * self.esc if self.v_cuenta.get() else None

    def _limite_total(self):
        return banco.MINUTOS_TOTAL * 60 * self.esc if self.examen else None

    def _tick(self):
        if self.terminado or not self.winfo_exists(): return
        ahora = time.monotonic(); dt = ahora - self.ultimo; self.ultimo = ahora
        if not self.pausado:
            self.total += dt; self.t_task[self.act] += dt
        lt = self._limite_total(); color = "#111"
        if lt is not None:
            rem = lt - self.total
            self.l_cuenta.config(text=_mmss(rem)); frac = self.total / lt
            if rem < 300 * self.esc: color = ROJO
            if self.total >= banco.MINUTOS_SUGERIDOS["email"] * 60 * self.esc and not self.avisado15:
                self.avisado15 = True
                self.l_aviso.config(text="⏱ Han pasado 15 min (tiempo sugerido para el email). Si no lo has hecho, pasa ya al essay.")
            if rem <= 0:
                self.l_aviso.config(text="⏱ Tiempo agotado: se entrega lo escrito."); self.terminar(auto=True); return
        else:
            lim = self._limite_tarea()
            if lim:
                rem = lim - self.t_task[self.act]; frac = self.t_task[self.act] / lim
                if rem < 0: self.l_cuenta.config(text="+" + _mmss(-rem)); color = ROJO
                else: self.l_cuenta.config(text=_mmss(rem))
                if rem < 0: self.l_aviso.config(text="Has superado el tiempo del examen para esta tarea (puedes seguir).")
            else:
                frac = None; self.l_cuenta.config(text=_mmss(self.t_task[self.act]))
        self.l_cuenta.config(foreground=color); self.frac = frac if frac is None else min(1.0, frac)
        self._barra(); self._stats()
        if ahora - self.ult_guardado >= AUTOGUARDADO * max(self.esc, 0.05):
            self.ult_guardado = ahora; self._autoguardar()
        self._job = self.after(200, self._tick)

    def _barra(self):
        c = self.barra; c.delete("all"); f = getattr(self, "frac", None)
        if f is not None:
            c.create_rectangle(0, 0, c.winfo_width() * f, c.winfo_height(), fill=ROJO if f > 0.9 else NARANJA, width=0)

    def _stats(self):
        t = self.textos[self.act].get("1.0", "end-1c")
        a = analizar(t, minimo=banco.MIN_PALABRAS[self.T[self.act]["tipo"]])
        ok = a["cumple_minimo"]
        txt = "Palabras: %d / mín. %d   ·   Párrafos: %d" % (a["palabras"], a["minimo"], a["parrafos"])
        if self.T[self.act]["tipo"] == "essay": txt += " (objetivo 4–5)"
        txt += "   ·   Frases: %d" % a["frases"]
        self.l_stats.config(text=txt, fg=VERDE if ok else ROJO)

    def toggle_pausa(self):
        self.pausado = not self.pausado
        self.b_pausa.config(text="▶ Reanudar" if self.pausado else "⏸ Pausa")
        for t in self.textos.values(): t.config(state="disabled" if self.pausado else "normal")

    # ------------------------------------------------------------ guardado
    def _autoguardar(self):
        d = RESULTADOS / self.carpeta
        for k, t in self.textos.items():
            (d / ("%s.txt" % k)).write_text(t.get("1.0", "end-1c"), encoding="utf-8")

    def _detener_todo(self):
        self.terminado = True
        try: self.after_cancel(self._job)
        except Exception: pass

    def abandonar(self):
        if messagebox.askyesno("Salir", "¿Salir sin terminar? Lo escrito queda en la carpeta resultados/%s (autoguardado), pero no se analizará." % self.carpeta):
            self._autoguardar(); self._detener_todo(); self.app.inicio()

    def entregar(self):
        if self.examen and not messagebox.askyesno("Entregar", "¿Entregar el test? Ya no podrás modificar los textos."): return
        self.terminar()

    def terminar(self, auto=False):
        if self.terminado: return
        self._autoguardar(); self._detener_todo()
        tareas = {}
        for k in self.claves:
            tipo = self.T[k]["tipo"]; txt = self.textos[k].get("1.0", "end-1c")
            seg = self.t_task[k]
            lim = None if self.examen else (
                (self.libre.get("minutos") or 0) * 60 if self.modo == "libre" else (banco.MINUTOS_SUGERIDOS[k] * 60 if self.v_cuenta.get() else None))
            tareas[k] = dict(self.T[k], texto=txt, limite=lim or None, segundos=round(seg / max(self.esc, 0.001)),
                             analisis=analizar(txt, seg / max(self.esc, 0.001), banco.MIN_PALABRAS[tipo]))
        res = {"fecha": self.fecha, "area": "writing", "test": self.test, "modo": self.modo,
               "total_segundos": round(self.total / max(self.esc, 0.001)),
               "limite_total": banco.MINUTOS_TOTAL * 60 if self.examen else None, "tareas": tareas}
        d = RESULTADOS / self.carpeta
        (d / "resultado.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        (d / nombre_md(res)).write_text(exp.a_md(res), encoding="utf-8")
        resumen = {k: {"palabras": t["analisis"]["palabras"], "parrafos": t["analisis"]["parrafos"],
                       "minutos": round(t["segundos"] / 60, 1)} for k, t in tareas.items()}
        historial.anadir({"carpeta": self.carpeta, "fecha": self.fecha, "area": "writing",
                          "tipo": {"examen": "test", "practica": "parte", "libre": "libre"}[self.modo],
                          "test": self.test, "partes": self.claves, "resumen": resumen, "nota_ia": None})
        self.app.mostrar_resultados_escritura(self.carpeta)


def nombre_md(res):
    return "correccion_Writing%02d.md" % res["test"] if res["modo"] == "examen" else "correccion.md"


# ================================================================ tarea libre
class EscrituraLibre(ttk.Frame):
    def __init__(self, app):
        super().__init__(app.cont); self.app = app
        self.columnconfigure(0, weight=1); self.rowconfigure(3, weight=1)
        ttk.Label(self, text="Tarea libre de Writing", font=(FUENTE, 18, "bold")).grid(row=0, column=0, sticky="w", padx=20, pady=(14, 2))
        ttk.Label(self, text="Escribe o pega el enunciado (por ejemplo de un libro impreso), elige el tipo de tarea y el tiempo. Al terminar se exporta con su prompt de corrección.",
                  foreground="#555").grid(row=1, column=0, sticky="w", padx=20)
        f = ttk.Frame(self); f.grid(row=2, column=0, sticky="ew", padx=20, pady=10)
        self.v_tipo = tk.StringVar(value="essay")
        ttk.Radiobutton(f, text="Email (mín. 50 palabras)", variable=self.v_tipo, value="email", command=self._tipo).pack(side="left")
        ttk.Radiobutton(f, text="Essay (mín. 250 palabras)", variable=self.v_tipo, value="essay", command=self._tipo).pack(side="left", padx=14)
        ttk.Label(f, text="Minutos (0 = sin límite):").pack(side="left", padx=(20, 4))
        self.v_min = tk.IntVar(value=40); ttk.Spinbox(f, from_=0, to=120, textvariable=self.v_min, width=5).pack(side="left")
        self.t = tk.Text(self, wrap="word", font=(FUENTE, 12), relief="solid", bd=1, padx=10, pady=8, height=12)
        self.t.grid(row=3, column=0, sticky="nsew", padx=20)
        b = ttk.Frame(self); b.grid(row=4, column=0, sticky="ew", padx=20, pady=12)
        ttk.Button(b, text="Volver", command=app.inicio).pack(side="left")
        ttk.Button(b, text="Empezar a escribir", style="Big.TButton", command=self.empezar).pack(side="right")
        self.t.focus_set()

    def _tipo(self): self.v_min.set(15 if self.v_tipo.get() == "email" else 40)

    def empezar(self):
        enun = self.t.get("1.0", "end").strip()
        if not enun: messagebox.showwarning("Enunciado", "Escribe o pega primero el enunciado."); return
        self.app.escribir("libre", 0, [], libre={"tipo": self.v_tipo.get(), "enunciado": enun, "minutos": self.v_min.get()})


# ================================================================ resultados
class ResultadosEscritura(ttk.Frame):
    def __init__(self, app, carpeta):
        super().__init__(app.cont)
        self.app, self.carpeta = app, carpeta
        self.dir = RESULTADOS / carpeta
        self.res = json.loads((self.dir / "resultado.json").read_text(encoding="utf-8"))
        self.entrada = next(e for e in historial.cargar() if e["carpeta"] == carpeta)
        self.modelo_visible = False; self.claves = list(self.res["tareas"])
        self._ui(); self.lista.selection_set(0); self._pintar()

    def _ui(self):
        r = self.res; fecha = datetime.fromisoformat(r["fecha"]).strftime("%d/%m/%Y %H:%M")
        self.columnconfigure(1, weight=1); self.rowconfigure(1, weight=1)
        nombre = "Tarea libre" if r["modo"] == "libre" else "Test %d" % r["test"]
        ttk.Label(self, text="Resultados Writing · %s · %s · %s" % (nombre, r["modo"], fecha),
                  font=(FUENTE, 16, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(12, 0))
        izq = ttk.Frame(self); izq.grid(row=1, column=0, sticky="ns", padx=(16, 8), pady=10)
        self.lista = tk.Listbox(izq, width=26, font=(FUENTE, 11), exportselection=False, activestyle="none")
        self.lista.pack(fill="y", expand=True); self.lista.bind("<<ListboxSelect>>", lambda e: self._pintar())
        for k in self.claves:
            self.lista.insert("end", banco.NOMBRES_W.get(k, "Tarea libre · " + r["tareas"][k]["tipo"]))
        der = ttk.Frame(self); der.grid(row=1, column=1, sticky="nsew", padx=(8, 16), pady=10)
        der.rowconfigure(0, weight=1); der.columnconfigure(0, weight=1)
        self.txt = tk.Text(der, wrap="word", font=(FUENTE, 11), padx=10, pady=8, state="disabled")
        sb = ttk.Scrollbar(der, command=self.txt.yview); self.txt.configure(yscrollcommand=sb.set)
        self.txt.grid(row=0, column=0, sticky="nsew"); sb.grid(row=0, column=1, sticky="ns")
        self.txt.tag_configure("h", font=(FUENTE, 12, "bold"), foreground="#1F2937")
        self.txt.tag_configure("mod", background="#ECFDF5")
        self.txt.tag_configure("mal", foreground="#B91C1C", font=(FUENTE, 11, "bold"))
        b1 = ttk.Frame(der); b1.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        if r["modo"] != "libre":
            ttk.Button(b1, text="Ver / ocultar texto modelo", command=self.toggle_modelo).pack(side="left")
        b2 = ttk.Frame(der); b2.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        ttk.Button(b2, text="📋 Copiar para la IA", command=self.copiar).pack(side="left")
        ttk.Button(b2, text="💾 Guardar como .md", command=self.guardar_md).pack(side="left", padx=6)
        ttk.Label(b2, text="Nota que me dio la IA:").pack(side="left", padx=(16, 4))
        self.v_nota = tk.StringVar(value=str(self.entrada.get("nota_ia") or ""))
        ttk.Entry(b2, textvariable=self.v_nota, width=5).pack(side="left")
        ttk.Button(b2, text="Guardar nota", command=self.guardar_nota).pack(side="left", padx=4)
        ttk.Button(b2, text="Inicio", command=self.app.inicio).pack(side="right")
        if r["modo"] == "practica":
            ttk.Button(b2, text="↺ Rehacer", command=lambda: self.app.escribir("practica", r["test"], self.claves)).pack(side="right", padx=6)

    def toggle_modelo(self): self.modelo_visible = not self.modelo_visible; self._pintar()

    def _pintar(self):
        s = self.lista.curselection()
        k = self.claves[s[0] if s else 0]; t = self.res["tareas"][k]; a = t["analisis"]
        w = self.txt; w.config(state="normal"); w.delete("1.0", "end")
        w.insert("end", "Enunciado\n", "h"); w.insert("end", t["enunciado"] + "\n\n")
        w.insert("end", "Datos medidos\n", "h")
        mal = "mal" if a["cumple_minimo"] is False else ""
        w.insert("end", "Palabras: %d (mínimo %d)\n" % (a["palabras"], a["minimo"]), mal)
        w.insert("end", "Párrafos: %d   ·   Frases: %d   ·   Media: %s palabras/frase\n" % (a["parrafos"], a["frases"], a["palabras_por_frase"]))
        w.insert("end", "Tiempo: %s%s\n" % (fmt_tiempo(a["segundos"]), (" de %s" % fmt_tiempo(t["limite"])) if t.get("limite") else ""))
        for cat, d in a["conectores"].items():
            w.insert("end", "Conectores (%s): %s\n" % (cat, ", ".join("%s ×%d" % kv for kv in d.items())))
        if a["palabras_vigiladas"]: w.insert("end", "Palabras comodín: " + ", ".join("%s ×%d" % kv for kv in a["palabras_vigiladas"].items()) + "\n", "mal")
        if a["palabras_repetidas"]: w.insert("end", "Palabras repetidas: " + ", ".join("%s ×%d" % kv for kv in a["palabras_repetidas"].items()) + "\n")
        prev = [e for e in historial.intentos_parte(self.res["test"], k, "writing") if e["fecha"] < self.res["fecha"] and e["carpeta"] != self.carpeta]
        if prev and self.res["modo"] != "libre":
            p = prev[-1]["resumen"][k]
            w.insert("end", "Vs. intento anterior (%s): palabras %+d · párrafos %+d\n" %
                     (historial.etiqueta_fecha(prev[-1]), a["palabras"] - p["palabras"], a["parrafos"] - p["parrafos"]), "h")
        w.insert("end", "\nMi texto\n", "h"); w.insert("end", (t["texto"].strip() or "(vacío)") + "\n")
        if self.modelo_visible and t.get("ejercicio"):
            w.insert("end", "\nTexto modelo\n", "h"); w.insert("end", t["ejercicio"]["modelo"] + "\n", "mod")
        w.config(state="disabled")

    def _md(self): return exp.a_md(self.res)

    def copiar(self):
        self.clipboard_clear(); self.clipboard_append(self._md()); self.update()
        messagebox.showinfo("Copiado", "Texto copiado al portapapeles. Pégalo en la IA que prefieras.")

    def guardar_md(self):
        f = filedialog.asksaveasfilename(defaultextension=".md", initialdir=str(self.dir), initialfile=nombre_md(self.res),
                                         filetypes=[("Markdown", "*.md")])
        if f: open(f, "w", encoding="utf-8").write(self._md())

    def guardar_nota(self):
        try: n = int(self.v_nota.get()); assert 100 <= n <= 220
        except Exception: messagebox.showwarning("Nota", "Escribe un número de la escala Cambridge (p. ej. 165)."); return
        historial.poner_nota(self.carpeta, n); messagebox.showinfo("Guardada", "Nota guardada: %d" % n)

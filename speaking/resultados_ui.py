# -*- coding: utf-8 -*-
import json, queue, threading, traceback
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime
from . import audio, banco, exportar, historial
from .analisis import analizar, fmt
from .config import RESULTADOS
FUENTE = "Segoe UI"


class Resultados(ttk.Frame):
    def __init__(self, app, carpeta, analizar_ahora):
        super().__init__(app.cont)
        self.app, self.carpeta = app, carpeta
        self.dir = RESULTADOS / carpeta
        self.res = json.loads((self.dir / "resultado.json").read_text(encoding="utf-8"))
        self.entrada = next(e for e in historial.cargar() if e["carpeta"] == carpeta)
        self.cola = queue.Queue(); self.hecho = not analizar_ahora
        self.sel = None; self.modelo_visible = False
        self._ui()
        if analizar_ahora: self._lanzar()
        else: self._llenar()
        self.after(100, self._poll)

    # ---------------------------------------------------------- UI
    def _ui(self):
        self.columnconfigure(1, weight=1); self.rowconfigure(1, weight=1)
        r = self.res; fecha = datetime.fromisoformat(r["fecha"]).strftime("%d/%m/%Y %H:%M")
        ttk.Label(self, text="Resultados · Test %d · %s · %s" % (r["test"], "examen" if r["modo"] == "examen" else "práctica", fecha),
                  font=(FUENTE, 16, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(12, 0))
        self.l_estado = ttk.Label(self, text="", foreground="#B45309"); self.l_estado.grid(row=0, column=1, sticky="e", padx=16)
        izq = ttk.Frame(self); izq.grid(row=1, column=0, sticky="ns", padx=(16, 8), pady=10)
        self.lista = tk.Listbox(izq, width=34, font=(FUENTE, 11), exportselection=False, activestyle="none")
        self.lista.pack(fill="y", expand=True); self.lista.bind("<<ListboxSelect>>", lambda e: self._elegir())
        self.items = []
        for parte, d in r["partes"].items():
            for i, resp in enumerate(d["respuestas"]):
                et = banco.NOMBRES[parte] + ("" if len(d["respuestas"]) == 1 else "  (pregunta %d)" % (i + 1))
                self.lista.insert("end", et); self.items.append((parte, i))
        der = ttk.Frame(self); der.grid(row=1, column=1, sticky="nsew", padx=(8, 16), pady=10)
        der.rowconfigure(0, weight=1); der.columnconfigure(0, weight=1)
        self.txt = tk.Text(der, wrap="word", font=(FUENTE, 11), padx=10, pady=8, state="disabled")
        sb = ttk.Scrollbar(der, command=self.txt.yview); self.txt.configure(yscrollcommand=sb.set)
        self.txt.grid(row=0, column=0, sticky="nsew"); sb.grid(row=0, column=1, sticky="ns")
        self.txt.tag_configure("h", font=(FUENTE, 12, "bold"), foreground="#1F2937")
        self.txt.tag_configure("pausa", foreground="#B91C1C", font=(FUENTE, 11, "bold"))
        self.txt.tag_configure("mod", background="#ECFDF5")
        b1 = ttk.Frame(der); b1.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        ttk.Button(b1, text="▶ Escuchar mi grabación", command=self.escuchar).pack(side="left")
        ttk.Button(b1, text="■ Parar", command=audio.detener_reproduccion).pack(side="left", padx=4)
        ttk.Button(b1, text="Ver / ocultar respuesta modelo de Arno", command=self.toggle_modelo).pack(side="left", padx=10)
        b2 = ttk.Frame(der); b2.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        ttk.Button(b2, text="📋 Copiar para la IA", command=self.copiar).pack(side="left")
        ttk.Button(b2, text="💾 Guardar como .md", command=self.guardar_md).pack(side="left", padx=6)
        ttk.Label(b2, text="Nota que me dio la IA:").pack(side="left", padx=(16, 4))
        self.v_nota = tk.StringVar(value=str(self.entrada.get("nota_ia") or ""))
        ttk.Entry(b2, textvariable=self.v_nota, width=5).pack(side="left")
        ttk.Button(b2, text="Guardar nota", command=self.guardar_nota).pack(side="left", padx=4)
        ttk.Button(b2, text="Inicio", command=self.app.inicio).pack(side="right")
        if self.res["modo"] != "examen":
            ttk.Button(b2, text="↺ Rehacer esta parte", command=self.rehacer).pack(side="right", padx=6)

    # ---------------------------------------------------------- análisis en segundo plano
    def _lanzar(self):
        self.l_estado.config(text="Transcribiendo en local… (no cierres la ventana)")
        threading.Thread(target=self._trabajo, daemon=True).start()

    def _trabajo(self):
        try:
            tot = sum(len(d["respuestas"]) for d in self.res["partes"].values()); n = 0
            for parte, d in self.res["partes"].items():
                for r in d["respuestas"]:
                    n += 1
                    self.cola.put(("msg", "Transcribiendo %d/%d (%s)… la primera vez se descarga el modelo en la carpeta 'modelos'." % (n, tot, banco.NOMBRES[parte])))
                    try:
                        r["analisis"] = analizar(self.dir / r["wav"], r["tiempo"], self.app.aj,
                                                 progreso=lambda m: self.cola.put(("msg", m)))
                    except Exception as e:
                        r["analisis"] = None; r["error"] = "%s" % e
                        self.cola.put(("msg", "⚠ Error transcribiendo: %s" % e))
                    (self.dir / "resultado.json").write_text(json.dumps(self.res, ensure_ascii=False, indent=1), encoding="utf-8")
            self.cola.put(("fin", None))
        except Exception:
            self.cola.put(("msg", "⚠ " + traceback.format_exc(limit=2)))

    def _poll(self):
        try:
            while True:
                t, v = self.cola.get_nowait()
                if t == "msg": self.l_estado.config(text=v)
                else: self._terminado()
        except queue.Empty:
            pass
        if self.winfo_exists(): self.after(150, self._poll)

    def _terminado(self):
        self.hecho = True
        resumen = historial.resumen_de(self.res)
        historial.actualizar(self.carpeta, resumen=resumen)
        self.entrada = next(e for e in historial.cargar() if e["carpeta"] == self.carpeta)
        if self.res["modo"] == "examen":
            (self.dir / ("correccion_Test%02d.md" % self.res["test"])).write_text(exportar.test_a_md(self.res), encoding="utf-8")
        self.l_estado.config(text="✔ Análisis terminado", foreground="#047857")
        self._llenar()

    def _llenar(self):
        if self.items:
            self.lista.selection_set(0); self._elegir()

    # ---------------------------------------------------------- detalle
    def _elegir(self):
        s = self.lista.curselection()
        if not s: return
        self.sel = self.items[s[0]]; self._pintar()

    def toggle_modelo(self):
        self.modelo_visible = not self.modelo_visible; self._pintar()

    def _pintar(self):
        parte, i = self.sel; d = self.res["partes"][parte]; r = d["respuestas"][i]; a = r.get("analisis")
        t = self.txt; t.config(state="normal"); t.delete("1.0", "end")
        t.insert("end", banco.NOMBRES[parte] + "\n", "h")
        if r.get("pregunta"): t.insert("end", "Pregunta: " + r["pregunta"] + "\n")
        t.insert("end", "\n" + exportar.enunciado(parte, d["ejercicio"]).split("\n\nTexto del audio")[0] + "\n\n")
        if not a:
            t.insert("end", "Todavía sin análisis…" if not self.hecho else "No hay análisis (error: %s)" % r.get("error", "?"))
        else:
            t.insert("end", "Métricas\n", "h")
            t.insert("end", "Tiempo hablado: %s s de %d s (%s%%)   ·   Palabras: %d   ·   Palabras/min: %d\n" %
                     (fmt(a["duracion_hablada"]), a["tiempo_disponible"], a["uso_tiempo_pct"], a["palabras"], a["wpm"]))
            t.insert("end", "Pausas largas (>1,5 s): %d %s\n" % (a["n_pausas"],
                     "(" + ", ".join("%s s en el seg. %s" % (fmt(p["duracion"]), fmt(p["inicio"])) for p in a["pausas"]) + ")" if a["pausas"] else ""))
            t.insert("end", "Muletillas: %s\n" % (", ".join("%s ×%d" % kv for kv in a["muletillas"].items()) or "ninguna"))
            self._comparar(parte, a)
            t.insert("end", "\nTranscripción con marcas de pausa\n", "h")
            import re
            for trozo in re.split(r"(\[pausa [\d,]+ s\])", a["transcripcion"] or "(no se detectó voz)"):
                t.insert("end", trozo, "pausa" if trozo.startswith("[pausa") else "")
        if self.modelo_visible:
            t.insert("end", "\n\nRespuesta modelo (Arno / banco)\n", "h")
            ej = d["ejercicio"]
            m = ej["modelos"][i] if parte == "p2_2" and ej.get("modelos") else ej.get("modelo", "")
            t.insert("end", m + "\n", "mod")
            if parte == "p2_1":
                t.insert("end", "\nTexto del audio\n", "h"); t.insert("end", ej["texto_audio"] + "\n", "mod")
            if parte == "p2_2":
                t.insert("end", "\nPregunta escuchada: " + ej["preguntas"][i] + "\n", "mod")
        t.config(state="disabled")

    def _comparar(self, parte, a):
        previos = [e for e in historial.intentos_parte(self.res["test"], parte)
                   if e["fecha"] < self.res["fecha"] and e["carpeta"] != self.carpeta]
        if not previos: return
        e = previos[-1]; ra = historial.cargar_resultado(e)
        try:
            pa = ra["partes"][parte]["respuestas"][self.sel[1]]["analisis"]
        except Exception:
            return
        if not pa: return
        def d(k): v = a[k] - pa[k]; return "%+d" % v
        self.txt.insert("end", "\nComparación con el intento anterior (%s):  palabras %s · wpm %s · pausas %s · muletillas %s · uso del tiempo %s pp\n" %
                        (historial.etiqueta_fecha(e), d("palabras"), d("wpm"), d("n_pausas"), d("n_muletillas"), d("uso_tiempo_pct")), "h")

    # ---------------------------------------------------------- acciones
    def escuchar(self):
        if not self.sel: return
        parte, i = self.sel; f = self.dir / self.res["partes"][parte]["respuestas"][i]["wav"]
        audio.detener_reproduccion()
        threading.Thread(target=lambda: audio.reproducir(f), daemon=True).start()

    def _md(self):
        return exportar.test_a_md(self.res)

    def copiar(self):
        self.clipboard_clear(); self.clipboard_append(self._md()); self.update()
        messagebox.showinfo("Copiado", "Texto copiado al portapapeles. Pégalo en la IA que prefieras.")

    def guardar_md(self):
        f = filedialog.asksaveasfilename(defaultextension=".md", initialdir=str(self.dir),
                                         initialfile="correccion_Test%02d.md" % self.res["test"], filetypes=[("Markdown", "*.md")])
        if f:
            open(f, "w", encoding="utf-8").write(self._md())

    def guardar_nota(self):
        try: n = int(self.v_nota.get()); assert 100 <= n <= 220
        except Exception: messagebox.showwarning("Nota", "Escribe un número de la escala Cambridge (p. ej. 158)."); return
        historial.poner_nota(self.carpeta, n); messagebox.showinfo("Guardada", "Nota guardada: %d" % n)

    def rehacer(self):
        self.app.iniciar("practica", self.res["test"], list(self.res["partes"]))


# ---------------------------------------------------------------- historial
class Historial(ttk.Frame):
    def __init__(self, app):
        super().__init__(app.cont); self.app = app
        self.columnconfigure(0, weight=1); self.rowconfigure(2, weight=1)
        ttk.Label(self, text="Historial y progreso", font=(FUENTE, 16, "bold")).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 4))
        top = ttk.Frame(self); top.grid(row=1, column=0, sticky="ew", padx=16)
        self.v_area = tk.StringVar(value=app.area)
        for val, txt in (("speaking", "Speaking"), ("writing", "Writing")):
            ttk.Radiobutton(top, text=txt, value=val, variable=self.v_area, style="Toolbutton", command=self._cambia_area).pack(side="left", padx=(0, 4))
        self.v_pr = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text="Incluir también prácticas sueltas y tareas libres", variable=self.v_pr, command=self.pintar).pack(side="left", padx=10)
        ttk.Button(top, text="Volver", command=app.inicio).pack(side="right")
        ttk.Button(top, text="Exportar TODOS en un .md", command=self.todos).pack(side="right", padx=8)
        ttk.Button(top, text="Abrir resultado seleccionado", command=self.abrir).pack(side="right")
        self.cuerpo = ttk.Frame(self); self.cuerpo.grid(row=2, column=0, sticky="nsew", padx=16, pady=8)
        self.cuerpo.columnconfigure(0, weight=1); self.cuerpo.columnconfigure(1, weight=1); self.cuerpo.rowconfigure(0, weight=1)
        self.cv = tk.Canvas(self.cuerpo, bg="white", highlightthickness=1, highlightbackground="#CCC")
        self.cv.grid(row=0, column=1, sticky="nsew"); self.cv.bind("<Configure>", lambda e: self.pintar())
        self.tv = None; self._cambia_area()

    def _cambia_area(self):
        self.app.area = self.v_area.get()
        if self.tv is not None: self.tv.destroy()
        wr = self.v_area.get() == "writing"
        cols = ("fecha", "test", "tipo", "pal_e", "pal_s", "par", "min", "nota") if wr else ("fecha", "test", "tipo", "wpm", "pausas", "mul", "nota")
        cab = ("Fecha", "Test", "Tipo", "Pal. email", "Pal. essay", "Párr. essay", "Min.", "Nota IA") if wr else ("Fecha", "Test", "Tipo", "wpm", "Pausas", "Mul.", "Nota IA")
        anch = (110, 45, 80, 65, 65, 65, 45, 50) if wr else (120, 50, 90, 50, 55, 50, 50)
        self.tv = ttk.Treeview(self.cuerpo, columns=cols, show="headings", height=16)
        for c, w, t in zip(cols, anch, cab):
            self.tv.heading(c, text=t); self.tv.column(c, width=w, anchor="center")
        self.tv.grid(row=0, column=0, sticky="nsew", padx=(0, 10)); self.pintar()

    def _datos(self):
        a = self.v_area.get()
        h = [e for e in historial.cargar() if historial.area_de(e) == a and e.get("resumen") and (self.v_pr.get() or e["tipo"] == "test")]
        return sorted(h, key=lambda e: e["fecha"])

    @staticmethod
    def _et(e):
        return "L" if e["test"] == 0 else "T%d" % e["test"]

    def pintar(self):
        if self.tv is None: return
        h = self._datos(); wr = self.v_area.get() == "writing"
        for i in self.tv.get_children(): self.tv.delete(i)
        self.ids = {}
        for e in h:
            r = e["resumen"]
            if wr:
                esa = r.get("essay") or r.get("libre") or {}
                vals = (historial.etiqueta_fecha(e), self._et(e), {"test": "Test", "parte": "Tarea", "libre": "Libre"}[e["tipo"]],
                        r.get("email", {}).get("palabras", "–"), esa.get("palabras", "–"), esa.get("parrafos", "–"),
                        round(sum(x.get("minutos", 0) for x in r.values())), e.get("nota_ia") or "–")
            else:
                m = historial.media_test(r)
                vals = (historial.etiqueta_fecha(e), e["test"], "Test" if e["tipo"] == "test" else "Parte " + ",".join(e["partes"]),
                        m["wpm"], m["pausas"], m["muletillas"], e.get("nota_ia") or "–")
            self.ids[self.tv.insert("", "end", values=vals)] = e
        c = self.cv; c.delete("all"); W, H = c.winfo_width(), c.winfo_height()
        if W < 50: return
        if not h:
            c.create_text(W / 2, H / 2, text="Aún no hay datos.\nCuando termines un test aparecerá aquí.", font=(FUENTE, 12), fill="#666"); return
        if wr:
            def esa(e): return e["resumen"].get("essay") or e["resumen"].get("libre") or {}
            t = H / 3
            self._grafica(5, 5, W - 10, t - 8, [esa(e).get("palabras", 0) for e in h], h, "Palabras del essay (mínimo 250)", "#2563EB", False, 250)
            self._grafica(5, t + 5, W - 10, t - 8, [esa(e).get("parrafos", 0) for e in h], h, "Párrafos del essay (objetivo 4–5)", "#7C3AED", True)
            self._grafica(5, 2 * t + 5, W - 10, t - 8, [round(sum(x.get("minutos", 0) for x in e["resumen"].values())) for e in h], h, "Minutos usados", "#059669", True)
        else:
            self._grafica(5, 5, W - 10, H / 2 - 10, [historial.media_test(e["resumen"])["wpm"] for e in h], h, "Palabras por minuto", "#2563EB", False)
            self._grafica(5, H / 2 + 5, W - 10, H / 2 - 10, [historial.media_test(e["resumen"])["pausas"] for e in h], h, "Pausas largas (suma por test)", "#DC2626", True)

    def _grafica(self, x, y, w, hgt, vals, h, titulo, color, barras, ref=None):
        c = self.cv; l, b, t, r = 40, 22, 22, 12
        c.create_text(x + l, y + 8, text=titulo, anchor="w", font=(FUENTE, 10, "bold"))
        mx = max(max(vals), ref or 0, 1) * 1.15; x0, y0, x1, y1 = x + l, y + t, x + w - r, y + hgt - b
        c.create_line(x0, y1, x1, y1, fill="#999"); c.create_line(x0, y0, x0, y1, fill="#999")
        for k in range(5):
            v = mx * k / 4; yy = y1 - (y1 - y0) * k / 4
            c.create_line(x0, yy, x1, yy, fill="#EEE"); c.create_text(x0 - 4, yy, text="%d" % v, anchor="e", font=(FUENTE, 8), fill="#666")
        if ref:
            yr = y1 - (y1 - y0) * ref / mx; c.create_line(x0, yr, x1, yr, fill="#F59E0B", dash=(4, 3))
        n = len(vals); paso = (x1 - x0) / max(n, 1); pts = []
        for i, v in enumerate(vals):
            cx = x0 + paso * (i + 0.5); cy = y1 - (y1 - y0) * v / mx
            if barras: c.create_rectangle(cx - paso * 0.3, cy, cx + paso * 0.3, y1, fill=color, width=0)
            pts += [cx, cy]
            c.create_text(cx, y1 + 10, text=self._et(h[i]), font=(FUENTE, 8), fill="#444")
        if not barras:
            if n > 1: c.create_line(*pts, fill=color, width=2)
            for i in range(0, len(pts), 2): c.create_oval(pts[i] - 3, pts[i + 1] - 3, pts[i] + 3, pts[i + 1] + 3, fill=color, width=0)

    def abrir(self):
        s = self.tv.selection()
        if not s: return
        e = self.ids[s[0]]
        if historial.area_de(e) == "writing": self.app.mostrar_resultados_escritura(e["carpeta"])
        else: self.app.mostrar_resultados(e["carpeta"], analizar=False)

    def todos(self):
        from . import escritura_exportar
        md = escritura_exportar.todos_a_md() if self.v_area.get() == "writing" else exportar.todos_a_md()
        if not md: messagebox.showinfo("Sin datos", "Aún no hay datos para exportar."); return
        f = filedialog.asksaveasfilename(defaultextension=".md", initialdir=str(RESULTADOS), initialfile="todos_los_%s.md" % self.v_area.get(), filetypes=[("Markdown", "*.md")])
        if f: open(f, "w", encoding="utf-8").write(md)
        if messagebox.askyesno("Portapapeles", "¿Copiar también el texto al portapapeles?"):
            self.clipboard_clear(); self.clipboard_append(md); self.update()

# -*- coding: utf-8 -*-
"""Pantalla que ejecuta un test completo (modo examen) o una parte (modo práctica)."""
import json, queue, threading, time
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from . import audio, banco, historial, plantillas
from .config import RESULTADOS

NARANJA, VERDE, AZUL, GRIS = "#F28C28", "#2E9E4F", "#3B82C4", "#E5E7EB"
FUENTE = "Segoe UI"


class Futuro:
    def __init__(self):
        self.ev = threading.Event(); self.ruta = None; self.error = None


class VozWorker(threading.Thread):
    """Genera las voces de una en una en segundo plano (SAPI no es reentrante)."""
    def __init__(self, ajustes):
        super().__init__(daemon=True); self.aj = ajustes; self.q = queue.Queue(); self.hechos = {}
        self.start()

    def pedir(self, texto):
        if texto in self.hechos: return self.hechos[texto]
        f = Futuro(); self.hechos[texto] = f; self.q.put((texto, f)); return f

    def run(self):
        while True:
            texto, f = self.q.get()
            try: f.ruta = audio.sintetizar(texto, self.aj)
            except Exception as e: f.error = e
            f.ev.set()


class Runner(ttk.Frame):
    def __init__(self, app, modo, test, partes, ajustes):
        super().__init__(app.cont)
        self.app, self.modo, self.test, self.partes, self.aj = app, modo, test, partes, ajustes
        self.escala = ajustes.get("escala_tiempos", 1.0)
        self.examen = modo == "examen"
        self.gen = 0; self.pausado = False; self.timer_activo = False
        self.cola = queue.Queue(); self.eventos = []        # eventos: para depuración/pruebas
        self.grab = audio.Grabadora(ajustes.get("dispositivo_entrada"), simular=app.simular)
        self.voz = app.voz
        ahora = datetime.now()
        sufijo = "" if self.examen else "_" + (partes[0] if len(partes) == 1 else "partes")
        self.carpeta = "%s_Test%02d%s" % (ahora.strftime("%Y-%m-%d_%H%M"), test, sufijo)
        (RESULTADOS / self.carpeta).mkdir(parents=True, exist_ok=True)
        self.res = {"fecha": ahora.isoformat(timespec="seconds"), "test": test, "modo": modo, "partes": {}}
        self.parte_act = None; self.idx_resp = 0
        self._ui()
        if not self.grab.abrir():
            self.aviso("⚠ No se pudo abrir el micrófono (%s). Se usará entrada simulada: no se grabará tu voz." % self.grab.error)
        self.pasos = self.construir_pasos(); self.i = -1
        self.after(40, self._poll)
        self._prefetch()
        self.siguiente()

    # ------------------------------------------------------------ interfaz
    def _ui(self):
        self.columnconfigure(0, weight=1); self.rowconfigure(1, weight=1)
        cab = ttk.Frame(self); cab.grid(row=0, column=0, sticky="ew", padx=20, pady=(12, 0))
        self.l_parte = ttk.Label(cab, text="", font=(FUENTE, 15, "bold")); self.l_parte.pack(side="left")
        self.l_fase = tk.Label(cab, text="", font=(FUENTE, 12, "bold"), fg="white", bg=NARANJA, padx=12, pady=3)
        self.l_fase.pack(side="left", padx=14)
        ttk.Label(cab, text=("EXAMEN · Test %d" if self.examen else "PRÁCTICA · Test %d") % self.test,
                  foreground="#666").pack(side="right")
        cen = ttk.Frame(self); cen.grid(row=1, column=0, sticky="nsew", padx=20, pady=8)
        cen.columnconfigure(0, weight=3); cen.columnconfigure(1, weight=2); cen.rowconfigure(0, weight=1)
        izq = ttk.Frame(cen); izq.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        izq.rowconfigure(1, weight=1); izq.columnconfigure(0, weight=1)
        self.t_enun = tk.Text(izq, wrap="word", height=7, font=(FUENTE, 13), relief="solid", bd=1,
                              padx=12, pady=8, state="disabled", bg="#FFFFFF")
        self.t_enun.grid(row=0, column=0, sticky="ew")
        self.f_card = ttk.Frame(izq)
        self.t_card = tk.Text(self.f_card, wrap="word", font=(FUENTE, 13), relief="solid", bd=1, padx=12, pady=10,
                              state="disabled", bg="#F8FAFC", height=10)
        sb = ttk.Scrollbar(self.f_card, command=self.t_card.yview); self.t_card.configure(yscrollcommand=sb.set)
        self.t_card.pack(side="left", fill="both", expand=True); sb.pack(side="right", fill="y")
        self.f_card.grid(row=1, column=0, sticky="nsew", pady=(8, 0)); self.f_card.grid_remove()
        self.f_notas = ttk.LabelFrame(cen, text="Notas"); self.f_notas.grid(row=0, column=1, sticky="nsew")
        self.t_notas = tk.Text(self.f_notas, wrap="word", font=(FUENTE, 12), width=34, height=10)
        self.t_notas.pack(fill="both", expand=True, padx=4, pady=4)
        inf = ttk.Frame(self); inf.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 6))
        inf.columnconfigure(0, weight=1)
        self.l_cuenta = ttk.Label(inf, text="", font=(FUENTE, 26, "bold"), width=6); self.l_cuenta.grid(row=0, column=1, padx=10)
        self.barra = tk.Canvas(inf, height=34, bg=GRIS, highlightthickness=0); self.barra.grid(row=0, column=0, sticky="ew")
        self.l_est = ttk.Label(inf, text="", font=(FUENTE, 11), foreground="#444"); self.l_est.grid(row=1, column=0, sticky="w")
        self.nivel = tk.Canvas(inf, height=10, width=160, bg=GRIS, highlightthickness=0); self.nivel.grid(row=1, column=1, sticky="e")
        bot = ttk.Frame(self); bot.grid(row=3, column=0, sticky="ew", padx=20, pady=(0, 12))
        if self.examen:
            ttk.Button(bot, text="Abandonar test", command=self.abandonar).pack(side="right")
        else:
            self.b_pausa = ttk.Button(bot, text="⏸ Pausa", command=self.toggle_pausa); self.b_pausa.pack(side="left")
            ttk.Button(bot, text="⏭ Terminar este tramo", command=self.saltar).pack(side="left", padx=6)
            ttk.Button(bot, text="↺ Repetir la parte", command=self.repetir_parte).pack(side="left")
            ttk.Button(bot, text="✖ Salir", command=self.abandonar).pack(side="right")
        self.bind("<Configure>", lambda e: self._dibuja())
        self._nivel_tick()

    def aviso(self, t): self.l_est.config(text=t, foreground="#B45309")

    def _poner(self, w, txt):
        w.config(state="normal"); w.delete("1.0", "end"); w.insert("1.0", txt); w.config(state="disabled")

    def _dibuja(self):
        c = self.barra; c.delete("all"); w = c.winfo_width(); h = c.winfo_height()
        if self.timer_activo or getattr(self, "frac", None) is not None:
            c.create_rectangle(0, 0, w * self.frac, h, fill=self.color_barra, width=0)

    def _nivel_tick(self):
        if not self.winfo_exists(): return
        c = self.nivel; c.delete("all"); n = min(1.0, self.grab.nivel * 8)
        c.create_rectangle(0, 0, 160 * n, 10, fill=VERDE if n < 0.8 else "#DC2626", width=0)
        self.after(70, self._nivel_tick)

    # ------------------------------------------------------------ cola de hilos
    def _poll(self):
        try:
            while True:
                gen, fn = self.cola.get_nowait()
                if gen == self.gen: fn()
        except queue.Empty:
            pass
        if self.winfo_exists(): self.after(30, self._poll)

    def hilo(self, trabajo, luego):
        g = self.gen
        def _r():
            try: r = trabajo()
            except Exception as e: r = e
            self.cola.put((g, lambda: luego(r)))
        threading.Thread(target=_r, daemon=True).start()

    def log(self, e): self.eventos.append((round(time.monotonic(), 2), e))

    # ------------------------------------------------------------ definición de pasos
    def construir_pasos(self):
        P = []
        if self.examen:
            for k in range(len(banco.calentamiento())): P.append(("calent", k))
        for parte in self.partes:
            P.append(("parte", parte))
            if parte == "p1":
                P += [("leer", 40, "PREPARACIÓN", "prep"), ("habla", 60, 0, None)]
            elif parte == "p2_1":
                P += [("audio21",), ("habla", 40, 0, None)]
            elif parte == "p2_2":
                P += [("leer", 20, "LEE EL TEMA", "lect")]
                for q in range(3): P += [("pregunta", q), ("habla", 20, q, "q")]
            elif parte == "p3":
                P += [("leer", 20, "LEE EL MENSAJE", "msg"), ("leer", 60, "LEE LA INFORMACIÓN", "visual"), ("habla", 90, 0, None)]
            elif parte == "p4":
                P += [("leer", 40, "PREPARACIÓN", "prep"), ("habla", 90, 0, None)]
            P.append(("fin_parte", parte))
        P.append(("fin",))
        return P

    def _prefetch(self):
        if self.examen:
            for c in banco.calentamiento(): self.voz.pedir(c["pregunta"])
        for parte in self.partes:
            ej = banco.ejercicio(parte, self.test)
            if parte == "p2_1": self.voz.pedir(ej["texto_audio"])
            if parte == "p2_2":
                for q in ej["preguntas"]: self.voz.pedir(q)

    def siguiente(self):
        self.i += 1
        paso = self.pasos[self.i]; self.log(paso[0])
        getattr(self, "p_" + paso[0])(*paso[1:])

    # ------------------------------------------------------------ contenido
    def enunciado(self, parte, ej, fase):
        if parte == "p1":
            return ej["tema"] + "\n\nYou should say:\n" + "\n".join("•  " + p for p in ej["puntos"])
        if parte == "p2_1":
            return ej["intro"] + "\n\n" + ("Then summarise the four main points." if fase == "habla" else "Listen and take notes. Write the four main points.")
        if parte == "p2_2":
            return ej["tema"] + "\n\nThe questions are about:\n" + "\n".join("•  " + p for p in ej["puntos"])
        if parte == "p3":
            return "A friend or colleague has sent you a message:\n\n\"" + ej["mensaje"] + "\"\n\nLook at the information and recommend one option."
        if parte == "p4":
            t = ej["enunciado"]
            if ej.get("postura_a"): t += "\n\n•  " + ej["postura_a"] + "\n•  " + ej["postura_b"]
            return t
        return ""

    def mostrar(self, parte, fase, notas=True, card=False, texto=None):
        ej = self.ej
        self._poner(self.t_enun, texto if texto is not None else self.enunciado(parte, ej, fase))
        if card:
            self._poner(self.t_card, ej["titulo_tarjeta"] + "\n\n" + ej["tarjeta"]); self.f_card.grid()
        else:
            self.f_card.grid_remove()
        self.t_notas.config(state="normal" if notas else "disabled", bg="white" if notas else "#EEE")
        self.f_notas.grid() if parte != "p2_2" and parte != "p3" else self.f_notas.grid()

    def fase(self, txt, color):
        self.l_fase.config(text=txt, bg=color)

    # ------------------------------------------------------------ pasos
    def p_calent(self, k):
        c = banco.calentamiento()[k]
        self.l_parte.config(text="Warm-up (no puntúa) · %d/%d" % (k + 1, len(banco.calentamiento())))
        self.f_card.grid_remove(); self.f_notas.grid_remove()
        self._poner(self.t_enun, "Calentamiento y prueba de micrófono.\nHabla: la barra de nivel (abajo a la derecha) debe moverse.\n\n" + c["pregunta"])
        self.fase("ESCUCHA", AZUL)
        self._tts(c["pregunta"], lambda: self.habla_calent(c))

    def habla_calent(self, c):
        self.fase("RESPONDE", VERDE); self.grab.empezar()
        self.timer(VERDE, c["segundos"], self._fin_calent, etiqueta="Responde")

    def _fin_calent(self):
        self.grab.parar(); self.siguiente()

    def p_parte(self, parte):
        self.parte_act = parte; self.idx_resp = 0
        self.ej = banco.ejercicio(parte, self.test)
        self.res["partes"][parte] = {"ejercicio": self.ej, "respuestas": [], "notas": ""}
        self.l_parte.config(text=banco.NOMBRES[parte]); self.t_notas.delete("1.0", "end")
        self.f_notas.grid()
        if not self.examen and self.modo == "practica":
            self._plantilla(parte)
        else:
            self.siguiente()

    def _plantilla(self, parte):
        t = plantillas.cargar()[parte]
        self.fase("PLANTILLA", "#6B7280"); self._poner(self.t_enun,
            "Recordatorio de plantilla (solo en práctica)\n\nApertura:  %s\n\nConectores:  %s\n\nCierre:  %s\n\nOjo:  %s" %
            (t["apertura"], t["conectores"], t["cierre"], t["ojo"]))
        self.f_card.grid_remove(); self.frac = None; self._dibuja(); self.l_cuenta.config(text="")
        self.b_emp = ttk.Button(self, text="▶ Empezar", command=lambda: (self.b_emp.destroy(), self.siguiente()))
        self.b_emp.place(relx=0.5, rely=0.62, anchor="center")
        self.timer_activo = False

    def p_leer(self, seg, etiqueta, clave):
        parte = self.parte_act
        card = parte == "p3" and clave in ("visual",)
        notas = clave in ("prep", "lect", "msg", "visual")
        self.fase(etiqueta, NARANJA)
        self.mostrar(parte, "leer", notas=notas, card=card)
        self.timer(NARANJA, seg, self.siguiente, etiqueta="Preparación")

    def p_audio21(self):
        self.fase("ESCUCHA Y TOMA NOTAS", AZUL)
        self.mostrar("p2_1", "audio", notas=True)
        self._tts(self.ej["texto_audio"], self.siguiente, barra_audio=True)

    def p_pregunta(self, q):
        self.fase("ESCUCHA LA PREGUNTA %d/3" % (q + 1), AZUL)
        self.mostrar("p2_2", "q", notas=True,
                     texto=self.enunciado("p2_2", self.ej, "q") + "\n\n(Pregunta %d de 3: escúchala; no aparece escrita)" % (q + 1))
        self._tts(self.ej["preguntas"][q], self.siguiente)

    def p_habla(self, seg, idx, tipo):
        parte = self.parte_act
        self.fase("PREPÁRATE…", "#6B7280")
        if parte == "p3": self.mostrar(parte, "habla", notas=True, card=True)
        elif parte != "p2_2": self.mostrar(parte, "habla", notas=True)
        self.l_est.config(text="Pitido → habla. La grabación empieza justo después del pitido.", foreground="#444")
        self.idx_resp = idx
        self.hilo(audio.pitido, lambda _: self._empieza_habla(seg, idx))

    def _empieza_habla(self, seg, idx):
        self.fase("HABLA AHORA", VERDE); self.log("habla-inicio")
        self.grab.empezar()
        self.timer(VERDE, seg, lambda: self._fin_habla(seg, idx), etiqueta="Habla")

    def _fin_habla(self, seg, idx):
        x = self.grab.parar(); self.log("habla-fin")
        d = self.res["partes"][self.parte_act]
        nombre = "%s_%d.wav" % (self.parte_act, idx + 1)
        audio.guardar_wav(RESULTADOS / self.carpeta / nombre, x)
        pregunta = self.ej["preguntas"][idx] if self.parte_act == "p2_2" else ""
        d["respuestas"].append({"wav": nombre, "pregunta": pregunta, "tiempo": seg})
        self.fase("FIN", "#6B7280")
        self.hilo(lambda: audio.pitido(True), lambda _: self.siguiente())

    def p_fin_parte(self, parte):
        self.res["partes"][parte]["notas"] = self.t_notas.get("1.0", "end").strip()
        self.siguiente()

    def p_fin(self):
        self.terminar()

    # ------------------------------------------------------------ voz
    def _tts(self, texto, luego, barra_audio=False):
        fut = self.voz.pedir(texto)
        self.l_est.config(text="Preparando la voz…", foreground="#444")
        g = self.gen
        def espera():
            if g != self.gen or not self.winfo_exists(): return
            if not fut.ev.is_set(): self.after(80, espera); return
            if fut.error or not fut.ruta:
                self.aviso("⚠ No hay voz disponible (%s). Lee el texto en pantalla." % fut.error)
                self._poner(self.t_enun, texto); self.timer(AZUL, 20, luego, etiqueta="Lee"); return
            try: dur = audio.duracion(fut.ruta)
            except Exception: dur = 0
            self.l_est.config(text="Reproduciendo audio (%d s)" % dur, foreground="#444")
            self.log("tts-inicio %.0f s" % dur)
            if barra_audio and dur: self.timer(AZUL, dur / max(self.escala, 1e-6) , lambda: None, etiqueta="Audio", sin_fin=True)
            self.hilo(lambda: audio.reproducir(fut.ruta), lambda _: self._fin_tts(luego))
        espera()

    def _fin_tts(self, luego):
        self.timer_activo = False; self.frac = None; self._dibuja(); self.l_cuenta.config(text="")
        self.log("tts-fin"); luego()

    # ------------------------------------------------------------ temporizador
    def timer(self, color, seg, al_fin, etiqueta="", sin_fin=False):
        self.color_barra = color; self.total = max(0.05, seg * self.escala); self.acum = 0.0
        self.ult = time.monotonic(); self.al_fin = al_fin; self.timer_activo = True; self.sin_fin = sin_fin
        self.frac = 1.0; self._gt = self.gen; self.tick()

    def tick(self):
        if not self.timer_activo or self._gt != self.gen or not self.winfo_exists(): return
        ahora = time.monotonic()
        if not self.pausado: self.acum += ahora - self.ult
        self.ult = ahora
        rest = max(0.0, self.total - self.acum); self.frac = rest / self.total
        esc = max(self.escala, 1e-6)
        self.l_cuenta.config(text="%02d" % int(rest / esc + 0.999) if self.escala >= 0.5 else "%.0f" % (rest / esc))
        self._dibuja()
        if rest <= 0 and not self.sin_fin:
            self.timer_activo = False; self.al_fin()
        elif rest <= 0:
            self.timer_activo = False
        else:
            self.after(50, self.tick)

    # ------------------------------------------------------------ controles de práctica
    def toggle_pausa(self):
        if getattr(self, "sin_fin", False) and self.timer_activo: return   # no se pausa el audio
        self.pausado = not self.pausado; self.grab.pausar(self.pausado)
        self.b_pausa.config(text="▶ Reanudar" if self.pausado else "⏸ Pausa")

    def saltar(self):
        if self.timer_activo and not self.sin_fin: self.acum = self.total

    def repetir_parte(self):
        if len(self.partes) != 1 and self.parte_act is None: return
        self._detener_todo()
        parte = self.parte_act or self.partes[0]
        self.app.iniciar(self.modo, self.test, [parte], borrar=self.carpeta)

    def _detener_todo(self):
        self.gen += 1; self.timer_activo = False; audio.detener_reproduccion()
        try: self.grab.parar(); self.grab.cerrar()
        except Exception: pass

    def abandonar(self):
        if messagebox.askyesno("Salir", "¿Seguro? Se perderá lo que no esté terminado."):
            self._detener_todo(); self.app.borrar_carpeta(self.carpeta); self.app.inicio()

    # ------------------------------------------------------------ fin
    def terminar(self):
        self._detener_todo()
        carpeta = RESULTADOS / self.carpeta
        (carpeta / "resultado.json").write_text(json.dumps(self.res, ensure_ascii=False, indent=1), encoding="utf-8")
        entrada = {"carpeta": self.carpeta, "fecha": self.res["fecha"], "tipo": "test" if self.examen else "parte",
                   "test": self.test, "partes": list(self.res["partes"]), "resumen": {}, "nota_ia": None}
        historial.anadir(entrada)
        self.app.mostrar_resultados(self.carpeta, analizar=True)

# -*- coding: utf-8 -*-
"""Grabación (sounddevice), pitidos (winsound) y voz (pyttsx3 local / edge-tts)."""
import hashlib, os, threading, time, wave
from pathlib import Path
import numpy as np
from .config import SR, CACHE_TTS

try:
    import sounddevice as sd
except Exception as e:           # sin PortAudio / sin micrófono
    sd = None
    _SD_ERROR = str(e)

try:
    import winsound
except ImportError:              # no Windows (solo para pruebas en otros SO)
    winsound = None


def guardar_wav(ruta, datos_int16):
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(np.asarray(datos_int16, dtype=np.int16).tobytes())


def leer_wav(ruta):
    with wave.open(str(ruta), "rb") as w:
        sr = w.getframerate(); n = w.getnframes()
        x = np.frombuffer(w.readframes(n), dtype=np.int16)
        if w.getnchannels() > 1:
            x = x.reshape(-1, w.getnchannels())[:, 0]
    return x, sr


class Grabadora:
    """Un único flujo de entrada abierto durante toda la sesión (sin retardo al grabar)."""
    def __init__(self, dispositivo=None, simular=False):
        self.simular = simular or sd is None
        self.error = None if not (sd is None and not simular) else _SD_ERROR
        self.nivel = 0.0
        self._grabando = False
        self._pausa = False
        self._trozos = []
        self._lock = threading.Lock()
        self._stream = None
        self._sim_hilo = None
        self.dispositivo = dispositivo

    def abrir(self):
        if self.simular:
            self._parar_sim = False
            self._sim_hilo = threading.Thread(target=self._sim, daemon=True); self._sim_hilo.start()
            return True
        try:
            self._stream = sd.InputStream(samplerate=SR, channels=1, dtype="int16",
                                          device=self.dispositivo, callback=self._cb, blocksize=800)
            self._stream.start()
            return True
        except Exception as e:
            self.error = str(e); self.simular = True
            self._parar_sim = False
            self._sim_hilo = threading.Thread(target=self._sim, daemon=True); self._sim_hilo.start()
            return False

    def _sim(self):   # entrada sintética: silencio con algo de ruido
        while not self._parar_sim:
            time.sleep(0.05)
            self._procesar((np.random.randn(800) * 30).astype(np.int16))

    def _cb(self, indata, frames, t, status):
        self._procesar(indata[:, 0].copy())

    def _procesar(self, x):
        self.nivel = float(np.sqrt(np.mean((x.astype(np.float32) / 32768.0) ** 2)))
        if self._grabando and not self._pausa:
            with self._lock:
                self._trozos.append(x)

    def empezar(self):
        with self._lock:
            self._trozos = []
        self._pausa = False; self._grabando = True

    def pausar(self, p): self._pausa = p

    def parar(self):
        self._grabando = False
        with self._lock:
            x = np.concatenate(self._trozos) if self._trozos else np.zeros(0, np.int16)
            self._trozos = []
        return x

    def cerrar(self):
        self._grabando = False
        if self._stream:
            try: self._stream.stop(); self._stream.close()
            except Exception: pass
        self._parar_sim = True


def pitido(largo=False):
    """Pitido bloqueante (~0,35 s). La grabación empieza/termina alrededor del pitido."""
    if winsound is None:
        time.sleep(0.35); return
    try:
        winsound.Beep(1000, 350 if not largo else 600)
    except Exception:
        time.sleep(0.35)


# ---------------------------------------------------------------- voz
def _clave(texto, motor, voz):
    return hashlib.sha1(f"{motor}|{voz}|{texto}".encode("utf-8")).hexdigest()[:16]


_net = {"t": 0.0, "v": False}

def hay_internet(timeout=2.5):
    """Con memoria de 2 minutos para no retrasar cada frase."""
    import socket
    if time.time() - _net["t"] < 120:
        return _net["v"]
    try:
        socket.create_connection(("speech.platform.bing.com", 443), timeout=timeout).close()
        v = True
    except OSError:
        v = False
    _net.update(t=time.time(), v=v)
    return v


def _sintetizar_local(texto, ruta, velocidad):
    import pyttsx3
    try:
        import pythoncom; pythoncom.CoInitialize()
    except Exception:
        pass
    eng = pyttsx3.init()
    elegida = None
    for v in eng.getProperty("voices"):
        nombre = (v.name + " " + " ".join(getattr(v, "languages", []) or []) + v.id).lower()
        if "en-us" in nombre or "en-gb" in nombre or "english" in nombre or "zira" in nombre or "david" in nombre or "hazel" in nombre:
            elegida = v.id; break
    if elegida:
        eng.setProperty("voice", elegida)
    eng.setProperty("rate", velocidad)
    eng.save_to_file(texto, str(ruta))
    eng.runAndWait()
    eng.stop()


def _sintetizar_edge(texto, ruta, voz):
    import asyncio, edge_tts
    async def _go():
        await edge_tts.Communicate(texto, voz, rate="-12%").save(str(ruta))
    asyncio.run(_go())


def sintetizar(texto, ajustes):
    """Devuelve la ruta de un audio (cacheado en cache_tts/). Edge si hay internet, si no local."""
    modo = ajustes.get("tts", "auto")
    CACHE_TTS.mkdir(exist_ok=True)
    intentos = []
    if modo in ("auto", "edge"): intentos.append("edge")
    if modo in ("auto", "local") or modo == "edge": intentos.append("local")
    if modo == "auto":   # si ya existe en caché, úsalo sin tocar la red
        for m, ext, voz in (("edge", ".mp3", ajustes["voz_edge"]), ("local", ".wav", str(ajustes["velocidad_tts"]))):
            f = CACHE_TTS / (_clave(texto, m, voz) + ext)
            if f.exists() and f.stat().st_size > 1000:
                return f
        if "edge" in intentos and not hay_internet():
            intentos.remove("edge")
    ultimo = None
    for m in intentos:
        try:
            if m == "edge":
                f = CACHE_TTS / (_clave(texto, "edge", ajustes["voz_edge"]) + ".mp3")
                if not (f.exists() and f.stat().st_size > 1000):
                    _sintetizar_edge(texto, f, ajustes["voz_edge"])
            else:
                f = CACHE_TTS / (_clave(texto, "local", str(ajustes["velocidad_tts"])) + ".wav")
                if not (f.exists() and f.stat().st_size > 1000):
                    _sintetizar_local(texto, f, ajustes["velocidad_tts"])
            if f.exists() and f.stat().st_size > 1000:
                return f
        except Exception as e:
            ultimo = e
    raise RuntimeError(f"No se pudo generar la voz: {ultimo}")


def duracion(ruta):
    ruta = Path(ruta)
    if ruta.suffix == ".wav":
        with wave.open(str(ruta), "rb") as w:
            return w.getnframes() / w.getframerate()
    return _mci_longitud(ruta) / 1000.0


def _mci(cmd):
    import ctypes
    buf = ctypes.create_unicode_buffer(255)
    ctypes.windll.winmm.mciSendStringW(cmd, buf, 254, 0)
    return buf.value


def _mci_longitud(ruta):
    alias = "dur%d" % id(ruta)
    _mci(f'open "{ruta}" type mpegvideo alias {alias}')
    _mci(f"set {alias} time format milliseconds")
    v = _mci(f"status {alias} length")
    _mci(f"close {alias}")
    return int(v or 0)


_detener = threading.Event()

def detener_reproduccion():
    _detener.set()
    if winsound:
        try: winsound.PlaySound(None, winsound.SND_PURGE)
        except Exception: pass


def reproducir(ruta):
    """Reproduce un wav/mp3 de forma bloqueante (llámalo desde un hilo)."""
    ruta = Path(ruta)
    _detener.clear()
    if ruta.suffix == ".wav" and winsound:
        winsound.PlaySound(str(ruta), winsound.SND_FILENAME)
        return
    alias = "rep%d" % int(time.time() * 1000)
    _mci(f'open "{ruta}" type mpegvideo alias {alias}')
    _mci(f"play {alias}")
    try:
        while _mci(f"status {alias} mode") == "playing" and not _detener.is_set():
            time.sleep(0.1)
    finally:
        _mci(f"stop {alias}"); _mci(f"close {alias}")

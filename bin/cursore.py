#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Cursore del mouse per le catture di gamescope (che non lo mette nel video).
# Come fa gamescope stesso, legge da Xwayland posizione e immagine del cursore (XFixes) e lo disegna
# sui fotogrammi NV12 prima dell'invio. Si nasconde dopo qualche secondo fermo, come in modalità Gioco.
#
# Uso come filtro (fra la cattura e il fifo):  ... | cursore.py LARGHEZZA ALTEZZA > fifo
# Uso come modulo (omt-invio.py):  c = Cursore(w, h); c.avvia(); ...; c.disegna(bytearray_nv12)
import ctypes, ctypes.util, glob, os, sys, threading, time

NASCONDI_DOPO = 3.0     # secondi senza movimento
# acceso/spento al volo dal pannello: il cursore si disegna solo se esiste questo file
INTERRUTTORE = os.path.join(os.environ.get('XDG_RUNTIME_DIR') or f'/run/user/{os.getuid()}', 'viola-capture', 'cursore.on')
GIRO = 1 / 60


class XFixesCursorImage(ctypes.Structure):
    _fields_ = [('x', ctypes.c_short), ('y', ctypes.c_short), ('width', ctypes.c_ushort), ('height', ctypes.c_ushort),
                ('xhot', ctypes.c_ushort), ('yhot', ctypes.c_ushort), ('cursor_serial', ctypes.c_ulong),
                ('pixels', ctypes.POINTER(ctypes.c_ulong)), ('atom', ctypes.c_ulong), ('name', ctypes.c_char_p)]


def _librerie():
    x11 = ctypes.CDLL(ctypes.util.find_library('X11') or 'libX11.so.6')
    xf = ctypes.CDLL(ctypes.util.find_library('Xfixes') or 'libXfixes.so.3')
    x11.XInitThreads()  # Xlib usata da un thread a parte: va inizializzata per i thread prima di tutto
    x11.XOpenDisplay.restype = ctypes.c_void_p
    x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
    x11.XDefaultRootWindow.restype = ctypes.c_ulong
    x11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
    x11.XDisplayWidth.argtypes = x11.XDisplayHeight.argtypes = [ctypes.c_void_p, ctypes.c_int]
    x11.XQueryPointer.argtypes = [ctypes.c_void_p, ctypes.c_ulong] + [ctypes.POINTER(ctypes.c_ulong)] * 2 + \
        [ctypes.POINTER(ctypes.c_int)] * 4 + [ctypes.POINTER(ctypes.c_uint)]
    x11.XFree.argtypes = [ctypes.c_void_p]
    x11.XCloseDisplay.argtypes = [ctypes.c_void_p]
    xf.XFixesGetCursorImage.restype = ctypes.POINTER(XFixesCursorImage)
    xf.XFixesGetCursorImage.argtypes = [ctypes.c_void_p]
    return x11, xf


class _Schermo:
    def __init__(self, x11, xf, nome):
        self.x11, self.xf, self.nome = x11, xf, nome
        self.d = x11.XOpenDisplay(nome.encode())
        if not self.d:
            raise OSError(f'display {nome} non raggiungibile')
        self.root = x11.XDefaultRootWindow(self.d)
        self.w, self.h = x11.XDisplayWidth(self.d, 0), x11.XDisplayHeight(self.d, 0)
        self.pos, self.mosso, self.serial = None, 0.0, None

    def posizione(self):
        r, c = ctypes.c_ulong(), ctypes.c_ulong()
        rx, ry, wx, wy, m = ctypes.c_int(), ctypes.c_int(), ctypes.c_int(), ctypes.c_int(), ctypes.c_uint()
        if not self.x11.XQueryPointer(self.d, self.root, ctypes.byref(r), ctypes.byref(c), ctypes.byref(rx),
                                      ctypes.byref(ry), ctypes.byref(wx), ctypes.byref(wy), ctypes.byref(m)):
            return None
        return rx.value, ry.value

    def immagine(self):
        p = self.xf.XFixesGetCursorImage(self.d)
        if not p:
            return None
        ci = p.contents
        w, h, n = ci.width, ci.height, ci.width * ci.height
        argb = [ci.pixels[i] & 0xFFFFFFFF for i in range(n)]
        out = (ci.cursor_serial, w, h, ci.xhot, ci.yhot, argb)
        self.x11.XFree(p)
        return out


class Cursore:
    """Tiene aggiornato il cursore (posizione e forma) e lo disegna sui fotogrammi NV12 di LARGHEZZA×ALTEZZA."""

    def __init__(self, w, h):
        self.W, self.H = w, h
        self.lock = threading.Lock()
        self.stato = None      # (x, y, fx, fy, larghezza, altezza, piano Y, alfa, piano UV) già in scala
        self.fine = threading.Event()
        self._forma = {}       # serial -> immagine
        self.ok = False
        self.acceso = os.path.exists(INTERRUTTORE)

    def avvia(self):
        try:
            x11, xf = _librerie()
        except OSError:
            return False
        nomi = sorted(':' + os.path.basename(s)[1:] for s in glob.glob('/tmp/.X11-unix/X*'))
        self.schermi = []
        for n in nomi:
            try:
                self.schermi.append(_Schermo(x11, xf, n))
            except OSError:
                pass
        if not self.schermi:
            return False
        self.ok = True
        threading.Thread(target=self._giro, daemon=True).start()
        return True

    def _scala(self, sch, img):
        serial, w, h, hx, hy, argb = img
        s = min(self.W / sch.w, self.H / sch.h)
        sw, sh = max(1, round(w * s)), max(1, round(h * s))
        Y, A = bytearray(sw * sh), bytearray(sw * sh)
        U, V = bytearray(sw * sh), bytearray(sw * sh)
        vuoto = True
        for j in range(sh):
            sy = min(h - 1, int(j / s))
            for i in range(sw):
                px = argb[sy * w + min(w - 1, int(i / s))]
                a, r, g, b = px >> 24, (px >> 16) & 255, (px >> 8) & 255, px & 255
                if a:
                    vuoto = False
                    # XFixes dà colori premoltiplicati per l'alfa
                    r, g, b = min(255, r * 255 // a), min(255, g * 255 // a), min(255, b * 255 // a)
                k = j * sw + i
                Y[k] = max(16, min(235, (66 * r + 129 * g + 25 * b + 128 >> 8) + 16))
                U[k] = max(16, min(240, (-38 * r - 74 * g + 112 * b + 128 >> 8) + 128))
                V[k] = max(16, min(240, (112 * r - 94 * g - 18 * b + 128 >> 8) + 128))
                A[k] = a
        return None if vuoto else (s, sw, sh, round(hx * s), round(hy * s), Y, U, V, A)

    def _giro(self):
        controllo = 0.0
        while not self.fine.is_set():
            ora = time.monotonic()
            if ora - controllo > 0.5:
                controllo = ora
                self.acceso = os.path.exists(INTERRUTTORE)
            if not self.acceso:
                with self.lock:
                    self.stato = None
                self.fine.wait(0.25)
                continue
            for sch in self.schermi:
                try:
                    p = sch.posizione()
                except Exception:
                    p = None
                if p is not None and p != sch.pos:
                    if sch.pos is not None:
                        sch.mosso = ora
                    sch.pos = p
            # lo schermo attivo è quello dove il cursore si è mosso per ultimo
            sch = max(self.schermi, key=lambda s: s.mosso)
            stato = None
            if sch.pos is not None and sch.mosso and ora - sch.mosso < NASCONDI_DOPO:
                try:
                    img = sch.immagine()
                except Exception:
                    img = None
                if img:
                    chiave = (sch.nome, img[0])
                    if chiave not in self._forma:
                        self._forma = {chiave: self._scala(sch, img)}
                    f = self._forma[chiave]
                    if f:
                        s, sw, sh, hx, hy, Y, U, V, A = f
                        stato = (round(sch.pos[0] * self.W / sch.w) - hx, round(sch.pos[1] * self.H / sch.h) - hy, sw, sh, Y, U, V, A)
            with self.lock:
                self.stato = stato
            self.fine.wait(GIRO)

    def disegna(self, fr):
        """Disegna il cursore nel fotogramma NV12 (bytearray o memoryview scrivibile)."""
        with self.lock:
            st = self.stato
        if not st:
            return
        x0, y0, sw, sh, Y, U, V, A = st
        W, H = self.W, self.H
        uv0 = W * H
        for j in range(sh):
            y = y0 + j
            if y < 0 or y >= H:
                continue
            riga, base = y * W, j * sw
            uvriga = uv0 + (y >> 1) * W
            for i in range(sw):
                a = A[base + i]
                if not a:
                    continue
                x = x0 + i
                if x < 0 or x >= W:
                    continue
                k = riga + x
                fr[k] = (fr[k] * (255 - a) + Y[base + i] * a) // 255
                if not (y & 1) and not (x & 1):
                    q = uvriga + x
                    fr[q] = (fr[q] * (255 - a) + U[base + i] * a) // 255
                    fr[q + 1] = (fr[q + 1] * (255 - a) + V[base + i] * a) // 255

    def ferma(self):
        self.fine.set()


def filtro(w, h):
    """Legge fotogrammi NV12 da stdin, disegna il cursore e li scrive su stdout."""
    c = Cursore(w, h)
    attivo = c.avvia()
    n = w * h * 3 // 2
    buf = bytearray(n)
    vista = memoryview(buf)
    inp, out = os.fdopen(0, "rb", buffering=0), os.fdopen(1, "wb", buffering=0)
    while True:
        letti = 0
        while letti < n:
            k = inp.readinto(vista[letti:])
            if not k:
                return
            letti += k
        if attivo:
            c.disegna(buf)
        scritti = 0
        while scritti < n:
            scritti += out.write(vista[scritti:])


if __name__ == '__main__':
    try:
        filtro(int(sys.argv[1]), int(sys.argv[2]))
    except (BrokenPipeError, KeyboardInterrupt):
        pass

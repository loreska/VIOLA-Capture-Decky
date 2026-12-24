#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# VIOLA Capture per SteamOS – invio in rete locale con Open Media Transport (OMT).
# Gira fuori da Flatpak (bastano Python, GStreamer e PipeWire di SteamOS): legge il gioco da gamescope
# e l'audio del Deck con due gst-launch e li manda con libomt (licenza MIT, compilata per Linux in bin/omt).
# Uso: omt-invio.py --nome "Steam Deck" --dimensione 1280x800 [--fps 30] [--prova]
import argparse, ctypes, os, re, signal, subprocess, sys, threading, time
from array import array

QUI = os.path.dirname(os.path.abspath(__file__))
OMT_DIR = os.path.join(QUI, 'omt')

OMTFrameType_Video, OMTFrameType_Audio = 2, 4
OMTCodec_NV12, OMTCodec_FPA1 = 0x3231564E, 0x31415046
OMTQuality_Default = 0
OMTColorSpace_BT709 = 709


class OMTMediaFrame(ctypes.Structure):
    _fields_ = [('Type', ctypes.c_int), ('Timestamp', ctypes.c_int64), ('Codec', ctypes.c_int),
                ('Width', ctypes.c_int), ('Height', ctypes.c_int), ('Stride', ctypes.c_int), ('Flags', ctypes.c_int),
                ('FrameRateN', ctypes.c_int), ('FrameRateD', ctypes.c_int), ('AspectRatio', ctypes.c_float),
                ('ColorSpace', ctypes.c_int), ('SampleRate', ctypes.c_int), ('Channels', ctypes.c_int),
                ('SamplesPerChannel', ctypes.c_int), ('Data', ctypes.c_void_p), ('DataLength', ctypes.c_int),
                ('CompressedData', ctypes.c_void_p), ('CompressedLength', ctypes.c_int),
                ('FrameMetadata', ctypes.c_void_p), ('FrameMetadataLength', ctypes.c_int)]


def prepara_percorso():
    # libomt apre «libvmx» per nome con dlopen: la cartella va in LD_LIBRARY_PATH prima che parta Python
    lp = os.environ.get('LD_LIBRARY_PATH', '')
    if OMT_DIR not in lp.split(':'):
        os.environ['LD_LIBRARY_PATH'] = OMT_DIR + (':' + lp if lp else '')
        os.execv(sys.executable, [sys.executable] + sys.argv)


def carica():
    # libomt cerca «libvmx» per nome: carichiamo prima libvmx dalla nostra cartella
    ctypes.CDLL(os.path.join(OMT_DIR, 'libvmx.so'), mode=ctypes.RTLD_GLOBAL)
    lib = ctypes.CDLL(os.path.join(OMT_DIR, 'libomt.so'))
    lib.omt_send_create.restype = ctypes.c_void_p
    lib.omt_send_create.argtypes = [ctypes.c_char_p, ctypes.c_int]
    lib.omt_send.argtypes = [ctypes.c_void_p, ctypes.POINTER(OMTMediaFrame)]
    lib.omt_send.restype = ctypes.c_int
    lib.omt_send_destroy.argtypes = [ctypes.c_void_p]
    lib.omt_send_connections.argtypes = [ctypes.c_void_p]
    lib.omt_send_connections.restype = ctypes.c_int
    lib.omt_send_getaddress.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
    lib.omt_send_getaddress.restype = ctypes.c_int
    return lib


FILE_FPS = os.path.join(os.environ.get('XDG_RUNTIME_DIR') or f'/run/user/{os.getuid()}', 'viola-capture', 'fps')


def leggi_fps(predefinito=30):
    try:
        with open(FILE_FPS) as f:
            v = int(f.read().strip())
        return v if v in (30, 60) else predefinito
    except Exception:
        return predefinito


def log(*a):
    print('[omt]', *a, flush=True)


def leggi_esatti(f, n):
    buf = bytearray()
    while len(buf) < n:
        c = f.read(n - len(buf))
        if not c:
            return None
        buf += c
    return bytes(buf)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--nome', default='Steam Deck')
    p.add_argument('--dimensione', default='1280x800')
    p.add_argument('--fps', type=int, default=30)
    p.add_argument('--prova', action='store_true', help='barre e suono di prova al posto del gioco')
    p.add_argument('--no-audio', action='store_true')
    p.add_argument('--cursore', action='store_true', help='disegna il cursore del mouse (gamescope non lo mette nel video)')
    a = p.parse_args()
    m = re.match(r'^(\d{3,4})x(\d{3,4})$', a.dimensione)
    w, h = (int(m.group(1)), int(m.group(2))) if m else (1280, 800)

    lib = carica()
    if os.environ.get('OMT_LOG'):
        lib.omt_setloggingfilename.argtypes = [ctypes.c_char_p]
        lib.omt_setloggingfilename(os.environ['OMT_LOG'].encode())
    snd = lib.omt_send_create(a.nome.encode()[:60], OMTQuality_Default)
    if not snd:
        log('non riesco a creare la sorgente OMT'); sys.exit(1)
    ind = ctypes.create_string_buffer(512)
    lib.omt_send_getaddress(snd, ind, 512)
    log('sorgente in rete:', ind.value.decode(errors='replace'))

    if a.prova:
        vsrc = f'videotestsrc is-live=true pattern=ball ! video/x-raw,width={w},height={h},framerate=60/1'
        asrc = 'audiotestsrc is-live=true wave=ticks'
    else:
        ka = ' keepalive-time=16'
        vsrc = (f'pipewiresrc autoconnect=false client-name=viola-deck-omt stream-properties="props,node.name=viola-deck-omt"{ka} '
                f'do-timestamp=true ! video/x-raw ! videorate max-rate=60 drop-only=true ! videoscale ! videoconvert ! video/x-raw,width={w},height={h}')
        asrc = 'pipewiresrc stream-properties="props,stream.capture.sink=true"'
    # coda che butta i fotogrammi vecchi: se l'invio resta indietro si salta un fotogramma invece di accumulare ritardo
    vcmd = (f'gst-launch-1.0 -q {vsrc} ! videoconvert ! video/x-raw,format=NV12,width={w},height={h} ! '
            f'queue leaky=downstream max-size-buffers=1 max-size-bytes=0 max-size-time=0 ! fdsink fd=1 sync=false')
    acmd = (f'gst-launch-1.0 -q {asrc} ! audioconvert ! audioresample ! '
            f'audio/x-raw,format=F32LE,layout=interleaved,rate=48000,channels=2 ! fdsink fd=1 blocksize=7680')
    figli = []

    def avvia(cmd):
        pr = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True, bufsize=0)
        figli.append(pr)
        return pr

    fine = threading.Event()
    lock = threading.Lock()  # omt_send da due thread: lo serializziamo

    cur = None
    if not a.prova:  # acceso e spento al volo dal pannello (file cursore.on)
        sys.path.insert(0, QUI)
        import cursore
        cur = cursore.Cursore(w, h)
        if not cur.avvia():
            log('cursore non disponibile'); cur = None

    def video():
        pr = avvia(vcmd)
        n = w * h * 3 // 2
        fr = OMTMediaFrame()
        fr.Type, fr.Codec, fr.Width, fr.Height, fr.Stride = OMTFrameType_Video, OMTCodec_NV12, w, h, w
        fr.FrameRateN, fr.FrameRateD, fr.AspectRatio, fr.ColorSpace = a.fps, 1, w / h, OMTColorSpace_BT709
        fr.Timestamp = -1  # libomt mette i tempi e tiene il ritmo
        conta = 0
        ultimo = 0.0
        fps = leggi_fps(a.fps)
        controllo = 0.0
        cb = ctypes.create_string_buffer(n)          # un solo buffer, riempito direttamente dalla lettura
        vista = memoryview(cb).cast('B')
        fr.Data, fr.DataLength = ctypes.cast(cb, ctypes.c_void_p), n
        f = pr.stdout
        while not fine.is_set():
            letti = 0
            while letti < n:
                k = f.readinto(vista[letti:])
                if not k:
                    break
                letti += k
            if letti < n:
                break
            # 30 o 60 fps, cambiabile al volo dal pannello: a 30 si salta un fotogramma su due
            ora = time.monotonic()
            if ora - controllo > 0.5:
                controllo = ora
                nf = leggi_fps(fps)
                if nf != fps:
                    fps = nf
                    log(f'fotogrammi al secondo: {fps}')
            if ora - ultimo < (1 / fps) * 0.85:
                continue
            ultimo = ora
            fr.FrameRateN = fps
            if cur:
                cur.disegna(vista)
            with lock:
                lib.omt_send(snd, ctypes.byref(fr))
            conta += 1
            if conta == a.fps * 2:
                log(f'video: {w}×{h} a {a.fps} fps')
        fine.set()

    def audio():
        pr = avvia(acmd)
        spc = 960  # 20 ms a 48 kHz
        n = spc * 2 * 4
        fr = OMTMediaFrame()
        fr.Type, fr.Codec, fr.SampleRate, fr.Channels, fr.SamplesPerChannel = OMTFrameType_Audio, OMTCodec_FPA1, 48000, 2, spc
        fr.Timestamp = -1
        while not fine.is_set():
            b = leggi_esatti(pr.stdout, n)
            if b is None:
                break
            inter = array('f'); inter.frombytes(b)
            planare = inter[0::2] + inter[1::2]  # sinistro poi destro
            raw = planare.tobytes()
            cb = ctypes.create_string_buffer(raw, len(raw))
            fr.Data, fr.DataLength = ctypes.cast(cb, ctypes.c_void_p), len(raw)
            with lock:
                lib.omt_send(snd, ctypes.byref(fr))

    def chiudi(*_):
        fine.set()

    signal.signal(signal.SIGTERM, chiudi)
    signal.signal(signal.SIGINT, chiudi)
    def collega():
        # gamescope non si collega da solo: lo colleghiamo noi alla nostra cattura, ogni secondo
        while not fine.is_set():
            subprocess.run(['pw-link', 'gamescope', 'viola-deck-omt'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            fine.wait(1)

    if not a.prova:
        threading.Thread(target=collega, daemon=True).start()
    ip = None
    try:  # indirizzo da scrivere a mano nei programmi, se la scoperta automatica non funziona
        import socket
        so = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); so.connect(('192.0.2.1', 9)); ip = so.getsockname()[0]; so.close()
        log(f'indirizzo: omt://{ip}:6400')
    except Exception:
        pass
    annuncio = None
    if ip:
        # su SteamOS l'annuncio di libomt (avahi) non arriva agli altri computer: ci annunciamo anche noi,
        # così VIOLA e OBS trovano il Deck da soli. Con avahi attivo la porta 5353 si condivide.
        try:
            sys.path.insert(0, QUI)
            import mdns
            # nome di rete unico: Deck e Steam Machine si chiamano entrambi «steamdeck»
            host = f"{socket.gethostname().split('.')[0]}-{ip.rsplit('.', 1)[-1]}"
            annuncio = mdns.Annuncio(ind.value.decode(errors='replace'), 6400, ip, host)
            annuncio.registro = lambda t: log('rete:', t)
            annuncio.avvia()
            log('annuncio in rete attivo')
        except Exception as e:
            log(f'annuncio in rete non riuscito: {e}')
    tv = threading.Thread(target=video, daemon=True); tv.start()
    ta = None
    if not a.no_audio:
        ta = threading.Thread(target=audio, daemon=True); ta.start()
    ultimi = -1
    while not fine.is_set():
        c = lib.omt_send_connections(snd)
        if c != ultimi:
            log(f'programmi collegati: {c}')
            ultimi = c
        if annuncio and annuncio.domande != getattr(annuncio, '_detto', 0):
            annuncio._detto = annuncio.domande
            if annuncio.domande in (1, 10, 100):
                log(f'richieste di ricerca ricevute: {annuncio.domande}')
        fine.wait(1)
    # chiusura in ordine: prima si stacca da gamescope, poi si fermano le catture, poi si chiude OMT
    if not a.prova:
        subprocess.run(['pw-link', '-d', 'gamescope', 'viola-deck-omt'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for pr in figli:
        try:
            os.killpg(pr.pid, signal.SIGINT)
        except Exception:
            pass
    for pr in figli:
        try:
            pr.wait(3)
        except Exception:
            try:
                os.killpg(pr.pid, signal.SIGKILL)
            except Exception:
                pass
    for t in (tv, ta):
        if t:
            t.join(3)
    if annuncio:
        annuncio.ferma()
    with lock:
        lib.omt_send_destroy(snd)
    log('fermo')


if __name__ == '__main__':
    prepara_percorso()
    main()

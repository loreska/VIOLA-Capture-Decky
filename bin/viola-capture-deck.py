#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""
VIOLA Capture per SteamOS – prototipo (modalità Gioco).

Prende l'immagine del gioco da gamescope (nodo PipeWire «gamescope») e l'audio del Deck, li codifica con la
scheda grafica (VA-API, H.264) e li manda alla regia di VIOLA con lo stesso collegamento via Internet di
VIOLA Capture per Windows e Mac: codice della regia, centralino di VIOLA Call, WebRTC diretto, canale dati
«viola-capture» (list / start / stop).

Gira dentro il runtime Flatpak di GNOME (GStreamer, webrtcbin, PyGObject, libsoup):
  flatpak run --device=dri --share=network --filesystem=xdg-run/pipewire-0 --filesystem=home \
      --command=python3 org.gnome.Platform//51 viola-capture-deck.py CODICE

Opzioni: --server wss://…  --prova (barre colorate invece del gioco)  --software (codifica x264/openh264)
         --audio NOME_NODO (uscita audio da cui prendere il suono)  --si (consenso senza domanda)
"""
import argparse, json, os, re, secrets, socket, sys, signal

import faulthandler
faulthandler.register(signal.SIGUSR1, all_threads=True)  # kill -USR1: mostra dove è fermo
import gi
gi.require_version('Gst', '1.0')
gi.require_version('GstWebRTC', '1.0')
gi.require_version('GstSdp', '1.0')
gi.require_version('Soup', '3.0')
gi.require_version('GstRtp', '1.0')
gi.require_version('GstVideo', '1.0')
from gi.repository import Gst, GstWebRTC, GstSdp, GstRtp, GstVideo, Soup, GLib  # noqa: E402,F401

FORMAT = re.compile(r'^[A-Z0-9](?:[A-Z0-9]|-(?!-)){4,22}[A-Z0-9]$')
VIDEO_ID, AUDIO_ID = 'gioco', 'audio:system'


def log(*a):
    print('[deck]', *a, flush=True)


def device_id():
    base = os.path.join(os.environ.get('XDG_CONFIG_HOME') or os.path.expanduser('~/.config'), 'viola-capture')
    os.makedirs(base, exist_ok=True)
    f = os.path.join(base, 'device-id')
    try:
        return open(f).read().strip()
    except OSError:
        d = 'deck-' + secrets.token_hex(12)
        open(f, 'w').write(d)
        return d


FILE_FPS = os.path.join(os.environ.get('XDG_RUNTIME_DIR') or f'/run/user/{os.getuid()}', 'viola-capture', 'fps')


def leggi_fps(predefinito=30):
    # 30 o 60, scelto dal pannello e cambiabile al volo (file «fps» accanto ai fifo)
    try:
        with open(FILE_FPS) as f:
            v = int(f.read().strip())
        return v if v in (30, 60) else predefinito
    except Exception:
        return predefinito


def flusso(dim, fps):
    # circa 6 Mbit/s a 1280×800 e 30 fps; a 60 fps ~1,5 volte; al massimo 20 Mbit/s
    return max(4000, min(20000, round(dim[0] * dim[1] * 30 * 0.19 * (1.5 if fps >= 60 else 1) / 1000 / 500) * 500))


# nomi delle sorgenti che vede la regia: gioco, barre di prova, audio
NOMI = {
    'en': ('Game', 'Test bars', '{} audio'),
    'it': ('Gioco', 'Barre di prova', 'Audio di {}'),
    'es': ('Juego', 'Barras de prueba', 'Audio de {}'),
    'pt': ('Jogo', 'Barras de teste', 'Áudio do {}'),
    'fr': ('Jeu', 'Mire de test', 'Audio de {}'),
    'de': ('Spiel', 'Testbild', '{}-Audio'),
}


def has(el):
    return Gst.ElementFactory.find(el) is not None



def trova_serial(nome):
    """Il nome del nodo non basta a pipewiresrc: serve il numero (object.serial), che cambia a ogni avvio."""
    if not nome or nome.isdigit():
        return nome
    try:
        mon = Gst.DeviceMonitor.new()
        mon.add_filter('Video/Source', None)
        mon.start()
        for d in mon.get_devices():
            pr = d.get_properties()
            if pr and pr.get_string('node.name') == nome:
                ok, ser = pr.get_uint64('object.serial') if pr.has_field('object.serial') else (False, 0)
                v = str(ser) if ok else (pr.get_value('object.serial') and str(pr.get_value('object.serial')))
                mon.stop()
                if v:
                    print(f'[deck] {nome} = nodo {v}', flush=True)
                    return v
        mon.stop()
    except Exception as e:
        print(f'[deck] ricerca nodo {nome} non riuscita: {e}', flush=True)
    print(f'[deck] nodo {nome} non trovato: è aperta la modalità Gioco?', flush=True)
    return nome


class Sender:
    def __init__(self, a):
        self.a = a
        self.code = a.code
        self.loop = GLib.MainLoop()
        self.ws = None
        self.session = Soup.Session()
        self.pipe = None
        self.webrtc = None
        self.dc = None
        self.mids = []          # mid per m-line, dalla risposta
        self.kinds = []         # 'video' | 'audio' | 'application' per m-line, dall'offerta
        self.links = {}         # sorgente → indice m-line usato
        self.valves = {}
        self.pads = {}
        self.exts = {}
        self.pending_ice = []
        self.remote_set = False
        self.accepted = bool(a.si)
        self.allow_audio = not a.no_audio
        self.ice = []
        self.host = 'la regia'
        self.dev = device_id()
        self.computer = a.nome or (socket.gethostname() or 'Steam Deck')

    # ---------------------------------------------------------------- centralino
    def connect(self):
        url = f"{self.a.server}/ws?role=capture&slot={GLib.uri_escape_string('cap-' + self.code, None, False)}&dev={self.dev}"
        log('collegamento al server…')
        msg = Soup.Message.new('GET', url)
        self.session.websocket_connect_async(msg, None, None, GLib.PRIORITY_DEFAULT, None, self.on_ws, None)

    def on_ws(self, session, res, _):
        try:
            self.ws = session.websocket_connect_finish(res)
        except GLib.Error as e:
            log('server non raggiungibile:', e.message, '– riprovo tra 5 s')
            GLib.timeout_add_seconds(5, lambda: (self.connect(), False)[1])
            return
        self.ws.connect('message', self.on_message)
        self.ws.connect('closed', self.on_closed)

    def send(self, m):
        # sempre dal ciclo principale: libsoup non va usata dai thread di GStreamer (es. candidati ICE)
        text = json.dumps(m)
        def go():
            if self.ws and self.ws.get_state() == Soup.WebsocketState.OPEN:
                self.ws.send_text(text)
            return False
        GLib.idle_add(go)

    def on_closed(self, *_):
        log('centralino chiuso: riprovo tra 4 s')
        self.ws = None
        GLib.timeout_add_seconds(4, lambda: (self.connect(), False)[1])

    def on_message(self, ws, kind, data):
        try:
            m = json.loads(data.get_data().decode())
        except Exception:
            return
        t = m.get('t')
        if t == 'hello':
            self.ice = m.get('ice') or []
            self.host = str(m.get('host') or 'la regia')[:60]
            if not self.accepted:
                # domanda senza fermare il programma: la risposta si legge quando arriva (così Ctrl+C funziona sempre)
                if getattr(self, '_chiesto', False):
                    return
                self._chiesto = True
                if self.a.macchina:
                    sys.stdout.write(f"@@CONSENSO {self.host}\n")
                else:
                    sys.stdout.write(f"La regia «{self.host}» chiede di vedere il gioco. Codice {self.code}. Consenti? [s/N] ")
                sys.stdout.flush()

                def risposta(ch, cond):
                    riga = sys.stdin.readline() if cond & GLib.IOCondition.IN else ''
                    ans = (riga or '').strip().lower()
                    if ans not in ('s', 'si', 'sì', 'y', 'yes'):
                        log('collegamento annullato'); self.quit(); return False
                    self.accepted = True
                    self.send({'t': 'join', 'name': self.computer, 'resume': False})
                    log(f'in attesa che «{self.host}» accetti il collegamento…')
                    return False
                ch = GLib.IOChannel.unix_new(sys.stdin.fileno())
                GLib.io_add_watch(ch, GLib.PRIORITY_DEFAULT, GLib.IOCondition.IN | GLib.IOCondition.HUP, risposta)
                return
            self.send({'t': 'join', 'name': self.computer, 'resume': False})
            log(f'in attesa che «{self.host}» accetti il collegamento…')
        elif t == 'signal':
            self.on_signal(m.get('data') or {})
        elif t == 'inactive':
            log('la regia non è collegata o il codice non è attivo: riprovo tra poco')
        elif t == 'host-gone':
            log('la regia ha chiuso VIOLA: aspetto che torni'); self.close_peer()
        elif t in ('closed', 'error'):
            log('chiuso:', m.get('msg') or t); self.quit()

    # ---------------------------------------------------------------- media
    def video_chain(self, pt):  # noqa
        if self.a.fifo and not self.a.barre:
            # dentro Flatpak gamescope non si lascia catturare: avvia.sh lo cattura fuori e ce lo passa qui
            w, h = self.a.dim
            src = (f'filesrc location={self.a.fifo} do-timestamp=true blocksize={w*h*3//2} ! '
                   f'rawvideoparse width={w} height={h} format=nv12 framerate=60/1 ! queue max-size-buffers=2 leaky=downstream ! '
                   f'videorate ! capsfilter name=ritmo caps=video/x-raw,framerate={self.a.fps}/1')
        elif self.a.prova or self.a.barre:
            src = 'videotestsrc is-live=true pattern=smpte ! video/x-raw,width=1280,height=800,framerate=30/1'
        else:
            # keepalive: gamescope manda fotogrammi solo quando lo schermo cambia; videorate tiene il ritmo
            pw = Gst.ElementFactory.make('pipewiresrc')
            keep = ' keepalive-time=100' if pw and pw.find_property('keepalive-time') else ''
            # gamescope rifiuta il collegamento automatico (target-object/path danno «target not found»):
            # ci colleghiamo senza bersaglio, e avvia.sh collega a mano gamescope → viola-deck con pw-link
            cn = ' client-name=viola-deck' if pw and pw.find_property('client-name') else ''
            src = f'pipewiresrc autoconnect=false{cn}{keep} do-timestamp=true ! videorate ! video/x-raw,framerate={self.a.fps}/1'
        if not self.a.software and has('vah264enc'):
            conv = 'vapostproc ! video/x-raw(memory:VAMemory),format=NV12' if has('vapostproc') else 'videoconvert ! video/x-raw,format=NV12'
            prof = {'high': 'high', 'main': 'main', 'baseline': 'constrained-baseline'}.get(self.a.profilo, 'high')
            enc = (f'vah264enc name=codifica rate-control=cbr bitrate={self.a.kbps} key-int-max={self.a.fps * 2} b-frames=0 ! '
                   f'video/x-h264,profile={prof}')
        elif has('x264enc'):
            conv = 'videoconvert ! video/x-raw,format=I420'
            enc = f'x264enc name=codifica tune=zerolatency speed-preset=veryfast bitrate={self.a.kbps} key-int-max={self.a.fps * 2} ! video/x-h264,profile=constrained-baseline'
        else:
            conv = 'videoconvert ! video/x-raw,format=I420'
            enc = f'openh264enc bitrate={self.a.kbps * 1000} complexity=low ! video/x-h264,profile=constrained-baseline'
        return f'{src} ! queue leaky=downstream max-size-buffers=2 ! {conv} ! {enc} ! h264parse config-interval=-1 ! rtph264pay pt={pt} mtu={self.a.mtu} config-interval=-1 aggregate-mode=zero-latency ! application/x-rtp,media=video,encoding-name=H264,payload={pt},clock-rate=90000'

    def audio_chain(self, pt):
        if self.a.prova or self.a.tono:
            src = 'audiotestsrc is-live=true wave=ticks ! audio/x-raw,channels=2'
        elif self.a.audio_fifo:
            # audio catturato da avvia.sh fuori da Flatpak (S16LE stereo 48 kHz, 20 ms per lettura)
            src = (f'filesrc location={self.a.audio_fifo} do-timestamp=true blocksize=3840 ! '
                   'rawaudioparse use-sink-caps=false format=pcm pcm-format=s16le sample-rate=48000 num-channels=2')
        else:
            tgt = f' target-object={self.a.audio}' if self.a.audio else ''
            # «stream.capture.sink»: si ascolta quello che esce dal Deck (gioco compreso), non il microfono
            src = f'pipewiresrc{tgt} stream-properties="props,stream.capture.sink=true" do-timestamp=true'
        # chiediamo stereo a 48 kHz: il Deck esce in stereo (prima arrivava mono)
        src += ' ! audio/x-raw,rate=48000,channels=2' if not (self.a.prova or self.a.tono or self.a.audio_fifo) else ''
        return f'{src} ! audioconvert ! audioresample ! queue leaky=downstream max-size-time=200000000 ! opusenc bitrate=128000 ! rtpopuspay pt={pt} ! application/x-rtp,media=audio,encoding-name=OPUS,payload={pt},clock-rate=48000'

    def build(self):
        self.close_peer()
        self.el_ritmo = self.el_codifica = None
        self.pipe = Gst.Pipeline.new('deck')
        # orologio di sistema per tutto il collegamento: l'audio di PipeWire porta il suo, che sulla
        # Steam Machine (uscita TV) fa scartare a VIOLA sia l'audio sia il video
        if not os.environ.get('DECK_OROLOGIO_PW'):
            self.pipe.use_clock(Gst.SystemClock.obtain())
        self.webrtc = Gst.ElementFactory.make('webrtcbin', 'w')
        self.webrtc.set_property('bundle-policy', GstWebRTC.WebRTCBundlePolicy.MAX_BUNDLE)
        stun = next((u for s in self.ice for u in ([s.get('urls')] if isinstance(s.get('urls'), str) else (s.get('urls') or [])) if str(u).startswith('stun:')), 'stun:stun.l.google.com:19302')
        self.webrtc.set_property('stun-server', 'stun://' + stun[5:])
        self.pipe.add(self.webrtc)
        self.webrtc.connect('on-ice-candidate', self.on_local_ice)
        self.webrtc.connect('on-data-channel', self.on_data_channel)
        self.webrtc.connect('notify::connection-state', lambda *_: log('collegamento:', self.webrtc.get_property('connection-state').value_nick))
        bus = self.pipe.get_bus(); bus.add_signal_watch(); bus.connect('message', self.on_bus)
        self.pipe.set_state(Gst.State.PLAYING)

    def pick_pt(self, mline, codec):
        # numero del codec nell'offerta della regia (la risposta deve usare lo stesso): per H.264 si preferisce
        # packetization-mode=1 e il profilo baseline vincolato, che ogni regia decodifica
        media = self.offer.get_media(mline)
        best, score = None, -1
        for i in range(media.formats_len()):
            pt = media.get_format(i)
            caps = media.get_caps_from_media(int(pt))
            if not caps:
                continue
            st = caps.get_structure(0)
            if (st.get_string('encoding-name') or '').upper() != codec:
                continue
            sc = 1
            if codec == 'H264':
                if st.get_string('packetization-mode') != '1':
                    continue
                pl = (st.get_string('profile-level-id') or '').lower()
                hw = not self.a.software and has('vah264enc')
                # con la scheda grafica il flusso è High (64…), con x264/openh264 baseline vincolato (42e0…)
                pref = {'high': ('64', '4d'), 'main': ('4d', '64'), 'baseline': ('42e0', '4200')}.get(self.a.profilo, ('64', '4d'))
                sc = (3 if pl.startswith(pref[0]) else 2 if pl.startswith(pref[1]) else 1) if hw else (3 if pl.startswith('42e0') else 2 if pl.startswith('4200') else 1)
            if sc > score:
                best, score = int(pt), sc
        return best

    def mid_ext(self, mline):
        # Chrome smista i pacchetti di un «bundle» con l'estensione MID: si usa lo stesso numero dell'offerta
        media = self.offer.get_media(mline)
        for j in range(media.attributes_len()):
            at = media.get_attribute(j)
            if at.key == 'extmap' and at.value and 'urn:ietf:params:rtp-hdrext:sdes:mid' in at.value:
                return int(at.value.split()[0].split('/')[0]), media.get_attribute_val('mid')
        return None, None

    def add_branch(self, desc, mline, sid):
        # ramo sorgente → valvola (chiusa finché la regia non chiede «start») → pad sink_N di webrtcbin
        bin_ = Gst.parse_bin_from_description(f'{desc} ! valve name=v drop={"false" if os.environ.get("DECK_NOVALVE") else "true"} drop-mode=forward-sticky-events', True)
        for _n in ('ritmo', 'codifica'):
            _e = bin_.get_by_name(_n)
            if _e is not None:
                setattr(self, 'el_' + _n, _e)
        self.pipe.add(bin_)
        # estensione MID scritta in ogni pacchetto (il numero e il valore dell'offerta della regia)
        ext_id, mid = self.mid_ext(mline)
        if ext_id is not None and mid:
            els = []
            bin_.iterate_elements().foreach(lambda e: els.append(e))
            pay = next((e for e in els if e.get_factory() and e.get_factory().get_name().startswith('rtp') and e.get_factory().get_name().endswith('pay')), None)
            if pay is not None:
                ext = Gst.ElementFactory.make('rtphdrextmid')
                ext.set_id(ext_id)
                ext.set_property('mid', mid)
                pay.emit('add-extension', ext)
                self.exts[sid] = ext
        # pad sink_N = m-line N. Le versioni più nuove di GStreamer (runtime del Deck) vogliono anche i caps
        # del flusso per abbinare il pad al canale dell'offerta; se nemmeno così, si lascia scegliere webrtcbin.
        wpad = None if os.environ.get('DECK_PAD_GENERICO') else self.webrtc.request_pad_simple(f'sink_{mline}')
        if wpad is None and not os.environ.get('DECK_PAD_GENERICO'):
            caps = Gst.Caps.from_string(desc.rsplit(' ! ', 1)[-1])
            templ = self.webrtc.get_pad_template('sink_%u')
            wpad = self.webrtc.request_pad(templ, f'sink_{mline}', caps)
        if wpad is None:
            caps = Gst.Caps.from_string(desc.rsplit(' ! ', 1)[-1])
            wpad = self.webrtc.request_pad(self.webrtc.get_pad_template('sink_%u'), None, caps)
            log('pad', sid, 'scelto da webrtcbin:', wpad.get_name() if wpad else 'nessuno')
        if wpad is None:
            log('impossibile collegare', sid); return
        ok = bin_.get_static_pad('src').link(wpad) == Gst.PadLinkReturn.OK
        self.pads[sid] = wpad
        if os.environ.get('DECK_DEBUG'):
            self.counts = getattr(self, 'counts', {})
            els = []
            bin_.iterate_elements().foreach(lambda e: els.append(e))
            for e in els:
                pad = e.get_static_pad('src')
                if pad is not None:
                    key = f'{sid}:{e.get_name()}'
                    self.counts[key] = 0
                    def cb(p, info, k=key):
                        self.counts[k] += 1
                        return Gst.PadProbeReturn.OK
                    pad.add_probe(Gst.PadProbeType.BUFFER | Gst.PadProbeType.BUFFER_LIST, cb)
        if os.environ.get('DECK_RTP'):
            visti = [0]
            def guarda(p, info, sid=sid, ext_id=ext_id):
                bufs = []
                if info.type & Gst.PadProbeType.BUFFER_LIST:
                    l = info.get_buffer_list(); bufs = [l.get(i) for i in range(l.length())]
                else:
                    bufs = [info.get_buffer()]
                for b in bufs:
                    if visti[0] >= 6:
                        return Gst.PadProbeReturn.OK
                    visti[0] += 1
                    ok, rb = GstRtp.RTPBuffer.map(b, Gst.MapFlags.READ)
                    if ok:
                        got, data = rb.get_extension_onebyte_header(ext_id or 0, 0) if ext_id else (False, None)
                        log('RTP', sid, 'seq', rb.get_seq(), 'ts', rb.get_timestamp(), 'ssrc', rb.get_ssrc(), 'pt', rb.get_payload_type(),
                            'ext', rb.get_extension(), 'mid', bytes(data) if got else None, 'pts', b.pts)
                        rb.unmap()
                return Gst.PadProbeReturn.OK
            bin_.get_static_pad('src').add_probe(Gst.PadProbeType.BUFFER | Gst.PadProbeType.BUFFER_LIST, guarda)
        st = bin_.sync_state_with_parent()
        if os.environ.get('DECK_DEBUG'):
            log('ramo', sid, 'm-line', mline, 'collegato' if ok else 'NON collegato', st)
        self.valves[sid] = bin_.get_by_name('v')
        self.links[sid] = mline

    def on_bus(self, bus, msg):
        if msg.type == Gst.MessageType.ERROR:
            err, dbg = msg.parse_error()
            log('errore GStreamer:', err.message, (dbg or '')[:300])
        elif msg.type == Gst.MessageType.WARNING:
            w, _ = msg.parse_warning(); log('avviso:', w.message)

    def close_peer(self):
        if self.pipe:
            self.pipe.set_state(Gst.State.NULL)
        self.pipe = self.webrtc = self.dc = None
        self.links, self.valves, self.mids, self.kinds, self.pads = {}, {}, [], [], {}
        self.exts = {}
        self._mapped_video = self._mapped_audio = False
        self.pending_ice, self.remote_set = [], False

    # ---------------------------------------------------------------- segnalazione
    def on_signal(self, d):
        if d.get('sdp'):
            sdp = d['sdp']
            if sdp.get('type') != 'offer':
                return
            self.build()
            ok, sm = GstSdp.SDPMessage.new_from_text(sdp['sdp'])
            self.offer = sm
            self.kinds = [sm.get_media(i).get_media() for i in range(sm.medias_len())]
            offer = GstWebRTC.WebRTCSessionDescription.new(GstWebRTC.WebRTCSDPType.OFFER, sm)
            p = Gst.Promise.new_with_change_func(self.on_remote_set, None)
            self.webrtc.emit('set-remote-description', offer, p)
        elif d.get('candidate') and self.webrtc:
            c = d['candidate']
            if not self.remote_set:
                self.pending_ice.append(c); return
            self.add_ice(c)

    def add_ice(self, c):
        cand = c.get('candidate') or ''
        if not cand:
            return
        idx = c.get('sdpMLineIndex')
        if idx is None:
            idx = self.mids.index(c['sdpMid']) if c.get('sdpMid') in self.mids else 0
        self.webrtc.emit('add-ice-candidate', int(idx), cand)

    def on_remote_set(self, promise, _):
        GLib.idle_add(self.after_remote)  # il resto nel ciclo principale, non nel thread di webrtcbin

    def after_remote(self):
        # Un ramo video e uno audio sulle prime m-line di quel tipo. L'offerta ha già creato un canale
        # (transceiver) per ogni m-line: prima lo si mette in «solo invio» con i codec del ramo, poi si chiede
        # il suo pad sink_N. Con GStreamer recente (runtime del Deck) un canale ancora «solo ricezione» non dà
        # il pad, e un canale nuovo non verrebbe usato nella risposta.
        vi = next((i for i, k in enumerate(self.kinds) if k == 'video'), None)
        ai = next((i for i, k in enumerate(self.kinds) if k == 'audio'), None)
        plan = []
        if vi is not None:
            pt = self.pick_pt(vi, 'H264')
            if pt is None:
                log('la regia non accetta H.264: niente video')
            else:
                plan.append((self.video_chain(pt), vi, VIDEO_ID))
        if ai is not None and self.allow_audio:
            pt = self.pick_pt(ai, 'OPUS')
            if pt is not None:
                plan.append((self.audio_chain(pt), ai, AUDIO_ID))
        used = {ml for _, ml, _ in plan}
        i = 0
        while True:
            tr = self.webrtc.emit('get-transceiver', i)
            if tr is None:
                break
            if i in used:
                tr.set_property('direction', GstWebRTC.WebRTCRTPTransceiverDirection.SENDONLY)
                desc = next(d for d, ml, _ in plan if ml == i)
                try:
                    tr.set_property('codec-preferences', Gst.Caps.from_string(desc.rsplit(' ! ', 1)[-1]))
                except Exception:
                    pass
            elif i < len(self.kinds) and self.kinds[i] in ('video', 'audio'):
                tr.set_property('direction', GstWebRTC.WebRTCRTPTransceiverDirection.INACTIVE)
            i += 1
        for desc, ml, sid in plan:
            self.add_branch(desc, ml, sid)
        p = Gst.Promise.new_with_change_func(lambda pr, _: GLib.idle_add(self.on_answer, pr), None)
        self.webrtc.emit('create-answer', None, p)
        return False

    def on_answer(self, promise):
        reply = promise.get_reply()
        answer = reply.get_value('answer') if reply else None
        if not answer:
            log('risposta non creata (codec non compatibili?)'); return False
        self.webrtc.emit('set-local-description', answer, Gst.Promise.new())
        text = self.add_mid_extmap(self.fix_fmtp(answer.sdp.as_text()))
        self.mids = re.findall(r'^a=mid:(\S+)', text, re.M)
        # a quale m-line è finito davvero ogni ramo: la prima «sendonly» video e la prima audio della risposta
        sections = text.split('\r\nm=')[1:]
        for idx, sec in enumerate(sections):
            kind = sec.split(' ', 1)[0]
            if 'a=sendonly' in sec:
                sid = VIDEO_ID if kind == 'video' else AUDIO_ID if kind == 'audio' else None
                if sid in self.links and not getattr(self, '_mapped_' + kind, False):
                    self.links[sid] = idx
                    setattr(self, '_mapped_' + kind, True)
                    # l'estensione MID deve portare il «mid» della m-line vera
                    if sid in self.exts and idx < len(self.mids):
                        self.exts[sid].set_property('mid', self.mids[idx])
                    if os.environ.get('DECK_DEBUG'):
                        log('ramo', sid, '→ m-line', idx)
        self.send({'t': 'signal', 'data': {'sdp': {'type': 'answer', 'sdp': text}}})
        self.remote_set = True
        for c in self.pending_ice:
            self.add_ice(c)
        self.pending_ice = []
        log('risposta mandata alla regia')
        if os.environ.get('DECK_SDP'):
            print(text, flush=True)
        if os.environ.get('DECK_DEBUG'):
            print('RISPOSTA', [l for l in text.split('\r\n') if l.startswith(('m=', 'a=sendonly', 'a=inactive', 'a=rtpmap'))][:40], flush=True)
        return False

    def _fps_giro(self):
        # cambio 30/60 fps al volo: ritmo dei fotogrammi, flusso e distanza dei fotogrammi chiave
        n = leggi_fps(self.a.fps)
        if n != self.a.fps:
            self.a.fps = n
            pipe = getattr(self, 'pipe', None)
            r = getattr(self, 'el_ritmo', None) if pipe else None
            if r:
                r.set_property('caps', Gst.Caps.from_string(f'video/x-raw,framerate={n}/1'))
            e = getattr(self, 'el_codifica', None) if pipe else None
            if e:
                if self.a.kbps_auto:
                    self.a.kbps = flusso(self.a.dim, n)
                    e.set_property('bitrate', self.a.kbps)
                try:
                    e.set_property('key-int-max', n * 2)
                except Exception:
                    pass
            log(f'fotogrammi al secondo: {n}' + (f' · {self.a.kbps} kbit/s' if e else ''))
        return True

    def add_mid_extmap(self, text):
        # Senza «a=extmap:… sdes:mid» nella risposta Chrome non usa l'estensione MID che mettiamo nei pacchetti
        # e prova ad abbinarli per tipo di codec: a volte va, a volte scarta tutto (schermo nero, niente audio).
        out, idx = [], -1
        for line in text.split('\r\n'):
            out.append(line)
            if line.startswith('m='):
                idx += 1
            elif line.startswith('a=mid:') and 0 <= idx < self.offer.medias_len():
                ext_id, _mid = self.mid_ext(idx)
                if ext_id is not None and f'a=extmap:{ext_id} ' not in text:
                    out.append(f'a=extmap:{ext_id} urn:ietf:params:rtp-hdrext:sdes:mid')
        return '\r\n'.join(out)

    def fix_fmtp(self, text):
        # Chrome rifiuta la risposta se nello stesso «bundle» un numero di codec ha parametri diversi
        # (es. Opus 111 con sprop-stereo su una riga e senza sull'altra): per ogni m-line si usano i parametri
        # dell'offerta della regia per quel numero.
        offer_fmtp = []
        for i in range(self.offer.medias_len()):
            md = self.offer.get_media(i)
            f = {}
            for j in range(md.attributes_len()):
                at = md.get_attribute(j)
                if at.key == 'fmtp' and at.value:
                    pt, _, rest = at.value.partition(' ')
                    f[pt] = rest
            offer_fmtp.append(f)
        out, idx = [], -1
        for line in text.split('\r\n'):
            if line.startswith('m='):
                idx += 1
            elif line.startswith('a=fmtp:') and 0 <= idx < len(offer_fmtp):
                pt = line[7:].split(' ', 1)[0]
                if pt in offer_fmtp[idx]:
                    line = f'a=fmtp:{pt} {offer_fmtp[idx][pt]}'
            out.append(line)
        # stereo: senza «stereo=1» nella risposta Chrome decodifica l'Opus in mono.
        # Va messo su tutte le righe Opus, così nel bundle i parametri restano uguali.
        opus = {l[9:].split(' ', 1)[0] for l in out if l.startswith('a=rtpmap:') and ' opus/' in l.lower()}
        for i, line in enumerate(out):
            if line.startswith('a=fmtp:') and line[7:].split(' ', 1)[0] in opus and 'stereo=1' not in line:
                out[i] = line + ';stereo=1;sprop-stereo=1'
        return '\r\n'.join(out)

    def on_local_ice(self, _w, mline, cand):
        mid = self.mids[mline] if mline < len(self.mids) else str(mline)
        self.send({'t': 'signal', 'data': {'candidate': {'candidate': cand, 'sdpMLineIndex': mline, 'sdpMid': mid}}})

    # ---------------------------------------------------------------- canale dati
    def on_data_channel(self, _w, ch):
        if ch.get_property('label') != 'viola-capture':
            return
        self.dc = ch
        ch.connect('on-message-string', lambda c, t: GLib.idle_add(lambda: (self.on_dc(c, t), False)[1]))
        log('canale dati aperto')

    def dc_send(self, obj):
        text = json.dumps(obj)
        GLib.idle_add(lambda: (self.dc and self.dc.emit('send-string', text), False)[1])

    def on_dc(self, ch, text):
        try:
            m = json.loads(text)
        except Exception:
            return
        rid = m.get('id')
        reply = lambda ok, result=None, error=None: self.dc_send({'id': rid, 'ok': ok, 'result': result, 'error': error})
        op = m.get('op')
        if op == 'list':
            src = []
            if VIDEO_ID in self.links:
                g, b, _au = NOMI.get(self.a.lingua, NOMI['en'])
                src.append({'id': VIDEO_ID, 'name': f'{g} ({self.a.nome or "Steam Deck"})' if not self.a.prova else b, 'kind': 'screen'})
            if AUDIO_ID in self.links:
                src.append({'id': AUDIO_ID, 'name': NOMI.get(self.a.lingua, NOMI['en'])[2].format(self.a.nome or 'Steam Deck'), 'kind': 'audio'})
            return reply(True, {'computer': self.computer, 'sources': src})
        sid = str(m.get('source') or '')
        if op == 'start':
            if sid not in self.links:
                return reply(False, None, 'Sorgente non disponibile')
            self.valves[sid].set_property('drop', False)
            if sid == VIDEO_ID:
                # fotogramma completo subito, così la regia vede l'immagine senza aspettare il prossimo
                ev = GstVideo.video_event_new_upstream_force_key_unit(Gst.CLOCK_TIME_NONE, True, 0)
                self.valves[sid].get_static_pad('sink').push_event(ev)
            mline = self.links[sid]
            log('in onda:', sid)
            if os.environ.get('DECK_DEBUG'):
                GLib.timeout_add_seconds(4, self.debug_stats)
            return reply(True, {'mid': self.mids[mline] if mline < len(self.mids) else str(mline)})
        if op == 'stop':
            if sid in self.valves:
                self.valves[sid].set_property('drop', True)
                log('fermo:', sid)
            return reply(True, {})
        reply(False, None, 'Operazione sconosciuta')

    def debug_stats(self):
        def done(pr, _):
            st = pr.get_reply()
            out = []
            def each(field, value, _):
                if isinstance(value, Gst.Structure) and 'candidate' in (value.get_name() or '') and 'pair' not in (value.get_name() or ''):
                    t = value.to_string()
                    campi = [f'{k}={v}' for k, v in re.findall(r'(address|port|candidate-type|protocol)=\([a-z0-9]+\)([^,;]+)', t)]
                    out.append(f"{value.get_name()} " + ' '.join(campi) + ' outbound')
                if isinstance(value, Gst.Structure) and 'rtp' in (value.get_name() or ''):
                    t = value.to_string()
                    tipo = re.search(r'type=\(GstWebRTCStatsType\)([a-z-]+)', t)
                    campi = [f'{k}={v}' for k, v in re.findall(
                        r'(ssrc|packets-sent|bytes-sent|packets-lost|fraction-lost|jitter|round-trip-time|pli-count|fir-count|nack-count|kind)=\([a-z0-9]+\)([^,;]+)', t)]
                    out.append(f"{tipo.group(1) if tipo else '?'} " + ' '.join(campi))
                return True
            st.foreach(each, None)
            for o in out:
                if 'outbound' in o or 'remote-inbound' in o:
                    print('STAT', o, flush=True)
        print('COUNTS', getattr(self, 'counts', {}), flush=True)
        if self.pipe:
            def st(e):
                ok, cur, pend = e.get_state(0)[0], e.get_state(0)[1], e.get_state(0)[2]
                return cur.value_nick
            els = []
            self.pipe.iterate_recurse().foreach(lambda e: els.append(e))
            src = [e for e in els if e.get_factory() and e.get_factory().get_name() in ('pipewiresrc', 'videotestsrc', 'audiotestsrc', 'opusenc', 'rtpopuspay')]
            for e in src:
                pad = e.get_static_pad('src')
                caps = pad.get_current_caps() if pad else None
                print('SORGENTE', e.get_name(), st(e), caps.to_string()[:200] if caps else 'nessun formato concordato', flush=True)
        if self.webrtc:
            self.webrtc.emit('get-stats', None, Gst.Promise.new_with_change_func(done, None))
        return False

    def quit(self):
        self.close_peer()
        if self.ws:
            self.send({'t': 'bye'})
        self.loop.quit()

    def run(self):
        self.connect()
        for sig in (signal.SIGINT, signal.SIGTERM):
            signal.signal(sig, lambda *_: GLib.idle_add(lambda: (self.quit(), False)[1]))
        GLib.timeout_add(500, self._fps_giro)
        self.loop.run()


def main():
    p = argparse.ArgumentParser(description='VIOLA Capture per SteamOS (prototipo)')
    p.add_argument('code', help='codice della regia, es. K7M4-9QPX')
    p.add_argument('--server', default=os.environ.get('VIOLA_CAPTURE_SERVER', 'wss://violacall.lorelive.org'))
    p.add_argument('--video', default='gamescope', help='nodo PipeWire dell\'immagine (gamescope)')
    p.add_argument('--audio', default='', help='uscita audio da ascoltare (vuoto: quella predefinita)')
    p.add_argument('--no-audio', action='store_true')
    p.add_argument('--fps', type=int, default=30)
    p.add_argument('--kbps', type=int, default=0, help='flusso video; 0 = automatico secondo la risoluzione')
    p.add_argument('--dimensione', default='1280x800', help='risoluzione del video passato con --fifo, es. 1920x1080')
    p.add_argument('--lingua', default='en', help='lingua dei nomi delle sorgenti che vede la regia')
    p.add_argument('--audio-fifo', default='', help='legge l\'audio grezzo (S16LE stereo 48 kHz) da questo file, scritto da avvia.sh')
    p.add_argument('--barre', action='store_true', help='prova: barre al posto del gioco, audio vero')
    p.add_argument('--tono', action='store_true', help='prova: suono di prova al posto dell\'audio del Deck, gioco vero')
    p.add_argument('--mtu', type=int, default=1200, help='dimensione massima dei pacchetti video (come Chrome)')
    p.add_argument('--profilo', default='high', choices=['high', 'main', 'baseline'], help='profilo H.264 con la scheda grafica')
    p.add_argument('--fifo', default='', help='legge il video grezzo (NV12 1280x800) da questo file, scritto da avvia.sh fuori da Flatpak')
    p.add_argument('--prova', action='store_true', help='barre colorate e suono di prova invece del gioco')
    p.add_argument('--software', action='store_true', help='codifica senza scheda grafica')
    p.add_argument('--nome', default='', help='nome del computer che vede la regia')
    p.add_argument('--macchina', action='store_true', help='righe @@ per il plugin Decky (domanda di consenso su una riga a sé)')
    p.add_argument('--si', action='store_true', help='consenso dato da riga di comando')
    a = p.parse_args()
    a.code = a.code.strip().upper().replace(' ', '-')
    m = re.match(r'^(\d{3,4})x(\d{3,4})$', a.dimensione)
    a.dim = (int(m.group(1)), int(m.group(2))) if m else (1280, 800)
    a.kbps_auto = not a.kbps
    a.fps = leggi_fps(a.fps)
    if a.kbps_auto:
        a.kbps = flusso(a.dim, a.fps)
    if not FORMAT.match(a.code):
        sys.exit('Il codice ha da 6 a 24 caratteri: lettere, numeri e trattini.')
    Gst.init(None)
    if not has('webrtcbin'):
        sys.exit('Manca webrtcbin: avvialo nel runtime org.gnome.Platform (vedi in alto).')
    log('codifica:', 'scheda grafica (VA-API)' if (not a.software and has('vah264enc')) else 'software', f'· {a.dim[0]}×{a.dim[1]} · {a.kbps} kbit/s' if a.fifo else '')
    Sender(a).run()


if __name__ == '__main__':
    main()

# SPDX-License-Identifier: GPL-3.0-only
# Annuncio mDNS / DNS-SD minimo per OMT: fa trovare il Deck da VIOLA, OBS e gli altri programmi OMT
# anche senza avahi-daemon (su SteamOS di solito non è attivo). Risponde solo per il nostro servizio.
import socket, struct, threading

GRUPPO, PORTA = '224.0.0.251', 5353
T_A, T_PTR, T_TXT, T_SRV, T_ANY = 1, 12, 16, 33, 255
SERVIZIO = '_omt._tcp.local'
ELENCO = '_services._dns-sd._udp.local'


def _nome(n):
    out = b''
    for parte in n.rstrip('.').split('.'):
        b = parte.encode('utf-8')[:63]
        out += bytes([len(b)]) + b
    return out + b'\x00'


def _rr(nome, tipo, dati, ttl, flush=False):
    cls = 1 | (0x8000 if flush else 0)
    return _nome(nome) + struct.pack('!HHIH', tipo, cls, ttl, len(dati)) + dati


def _leggi_nome(pkt, i, salti=0):
    parti = []
    while True:
        if i >= len(pkt):
            return '', i + 1
        l = pkt[i]
        if l == 0:
            return '.'.join(parti), i + 1
        if l & 0xC0 == 0xC0:
            if salti > 10:
                return '.'.join(parti), i + 2
            p = ((l & 0x3F) << 8) | pkt[i + 1]
            resto, _ = _leggi_nome(pkt, p, salti + 1)
            parti.append(resto)
            return '.'.join(x for x in parti if x), i + 2
        parti.append(pkt[i + 1:i + 1 + l].decode('utf-8', 'replace'))
        i += 1 + l


class Annuncio:
    def __init__(self, istanza, porta, ip, host=None):
        self.istanza = f'{istanza}.{SERVIZIO}'
        self.porta, self.ip = porta, ip
        self.host = (host or socket.gethostname().split('.')[0]) + '.local'
        self.fine = threading.Event()
        self.s = None
        self.domande = 0
        self.registro = None
        self.visti = []

    def _risposta(self, ttl=120, ident=0):
        # come avahi e Bonjour: il PTR fra le risposte, SRV, TXT e indirizzo fra le aggiunte
        risp = [_rr(SERVIZIO, T_PTR, _nome(self.istanza), ttl)]
        agg = [
            _rr(self.istanza, T_SRV, struct.pack('!HHH', 0, 0, self.porta) + _nome(self.host), ttl, True),
            _rr(self.istanza, T_TXT, b'\x00', ttl, True),
            _rr(self.host, T_A, socket.inet_aton(self.ip), ttl, True),
        ]
        return struct.pack('!HHHHHH', ident, 0x8400, 0, len(risp), 0, len(agg)) + b''.join(risp + agg)

    def _diretta(self, tipo, ttl=120):
        # risposta a una domanda precisa (SRV/TXT/A): il record chiesto fra le risposte
        srv = _rr(self.istanza, T_SRV, struct.pack('!HHH', 0, 0, self.porta) + _nome(self.host), ttl, True)
        txt = _rr(self.istanza, T_TXT, b'\x00', ttl, True)
        a = _rr(self.host, T_A, socket.inet_aton(self.ip), ttl, True)
        if tipo == T_A:
            risp, agg = [a], []
        else:
            risp, agg = [srv, txt], [a]
        return struct.pack('!HHHHHH', 0, 0x8400, 0, len(risp), 0, len(agg)) + b''.join(risp + agg)

    def _elenco(self):
        r = _rr(ELENCO, T_PTR, _nome(SERVIZIO), 120)
        return struct.pack('!HHHHHH', 0, 0x8400, 0, 1, 0, 0) + r

    def avvia(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if hasattr(socket, 'SO_REUSEPORT'):
            try:
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
            except OSError:
                pass
        s.bind(('', PORTA))
        s.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP,
                     socket.inet_aton(GRUPPO) + socket.inet_aton(self.ip))
        s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 255)
        s.setsockopt(socket.IPPROTO_IP, socket.IP_TTL, 255)
        s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(self.ip))
        s.settimeout(1.0)
        self.s = s
        threading.Thread(target=self._giro, daemon=True).start()

    def _manda(self, dati):
        try:
            self.s.sendto(dati, (GRUPPO, PORTA))
        except OSError:
            pass

    def _giro(self):
        for _ in range(3):  # annuncio all'avvio
            self._manda(self._risposta())
            if self.fine.wait(1):
                return
        while not self.fine.is_set():
            try:
                pkt, da = self.s.recvfrom(9000)
            except socket.timeout:
                continue
            except OSError:
                break
            if len(pkt) < 12:
                continue
            try:
                self._gestisci(pkt, da)
            except (IndexError, struct.error, ValueError):
                continue  # pacchetto malformato: lo ignoriamo senza fermare l'annuncio

    def _gestisci(self, pkt, da):
        if True:
            flags, nq = struct.unpack('!H', pkt[2:4])[0], struct.unpack('!H', pkt[4:6])[0]
            if flags & 0x8000:  # è una risposta, non una domanda
                return
            i, rispondi, elenco, unicast, precise = 12, False, False, da[1] != PORTA, []
            for _q in range(nq):
                nome, i = _leggi_nome(pkt, i)
                if i + 4 > len(pkt):
                    break
                tipo, classe = struct.unpack('!HH', pkt[i:i + 4])
                if classe & 0x8000:  # il richiedente chiede la risposta diretta (QU)
                    unicast = True
                i += 4
                n = nome.lower().rstrip('.')
                if self.registro and len(self.visti) < 25 and ('omt' in n or n == self.host.lower()):
                    self.visti.append(f'{da[0]}:{da[1]} chiede {n} tipo {tipo}{" QU" if classe & 0x8000 else ""}')
                    self.registro(self.visti[-1])
                if n == SERVIZIO and tipo in (T_PTR, T_ANY):
                    rispondi = True
                elif n == self.istanza.lower() and tipo in (T_SRV, T_TXT, T_ANY):
                    precise.append(T_SRV)
                elif n == self.host.lower() and tipo in (T_A, T_ANY):
                    precise.append(T_A)
                elif n == ELENCO and tipo in (T_PTR, T_ANY):
                    elenco = True
            if rispondi:
                self.domande += 1
                self._manda(self._risposta())
                if unicast:  # risposta diretta a chi ha chiesto (Windows a volte non ascolta il gruppo)
                    try:
                        ident = struct.unpack('!H', pkt[0:2])[0] if da[1] != PORTA else 0
                        self.s.sendto(self._risposta(ident=ident), da)
                    except OSError:
                        pass
            for t in precise:
                self.domande += 1
                self._manda(self._diretta(t))
                if unicast:
                    try:
                        self.s.sendto(self._diretta(t), da)
                    except OSError:
                        pass
            if elenco:
                self._manda(self._elenco())

    def ferma(self):
        self.fine.set()
        if self.s:
            self._manda(self._risposta(ttl=0))  # «addio»: i programmi tolgono subito la sorgente
            try:
                self.s.close()
            except OSError:
                pass

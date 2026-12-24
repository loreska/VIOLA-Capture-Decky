# SPDX-License-Identifier: GPL-3.0-only
# VIOLA Capture per Steam Deck – parte Python del plugin Decky.
# Avvia bin/avvia.sh (cattura di gamescope + invio a VIOLA), legge cosa succede e lo passa al pannello.
import asyncio
import json
import os
import re
import shutil

import decky

BIN = os.path.join(decky.DECKY_PLUGIN_DIR, 'bin')
RUNTIME = 'org.gnome.Platform//51'
# Decky 4 chiama la cartella delle impostazioni DECKY_PLUGIN_SETTINGS_DIR (prima DECKY_SETTINGS_DIR)
DIR_IMPOSTAZIONI = (getattr(decky, 'DECKY_PLUGIN_SETTINGS_DIR', None) or getattr(decky, 'DECKY_SETTINGS_DIR', None)
                    or os.path.join(decky.DECKY_USER_HOME, '.config', 'viola-capture'))
CODICE_OK = re.compile(r'^[A-Za-z0-9-]{6,24}$')


def modello():
    """Nome del dispositivo da mostrare alla regia e in rete: Deck e Steam Machine hanno lo stesso nome di sistema."""
    def leggi(f):
        try:
            with open(f) as h:
                return h.read().strip()
        except Exception:
            return ''
    prodotto, marca = leggi('/sys/class/dmi/id/product_name'), leggi('/sys/class/dmi/id/sys_vendor')
    if prodotto in ('Jupiter', 'Galileo'):
        return 'Steam Deck'
    if 'valve' in marca.lower():
        return 'Steam Machine'
    return 'SteamOS'


def ambiente():
    """Ambiente pulito per i programmi di sistema: Decky aggiunge librerie sue che li rompono."""
    env = {k: v for k, v in os.environ.items()
           if k not in ('LD_LIBRARY_PATH', 'LD_PRELOAD', 'PYTHONHOME', 'PYTHONPATH', 'PYTHONNOUSERSITE')}
    uid = os.getuid()
    env['HOME'] = decky.DECKY_USER_HOME
    env['USER'] = decky.DECKY_USER
    env.setdefault('XDG_RUNTIME_DIR', f'/run/user/{uid}')
    env.setdefault('DBUS_SESSION_BUS_ADDRESS', f'unix:path=/run/user/{uid}/bus')
    env['PATH'] = '/usr/local/sbin:/usr/local/bin:/usr/bin:/bin'
    # diagnosi: con il file ~/.config/viola-capture/debug il registro mostra conteggi e dettagli
    if os.path.exists(os.path.join(decky.DECKY_USER_HOME, '.config', 'viola-capture', 'debug')):
        env['DECK_DEBUG'] = '1'
    # variabili per le prove, una per riga NOME=valore, in ~/.config/viola-capture/ambiente
    try:
        with open(os.path.join(decky.DECKY_USER_HOME, '.config', 'viola-capture', 'ambiente')) as f:
            for riga in f:
                k, _, v = riga.strip().partition('=')
                if k in ('OPENSSL_ia32cap', 'GST_DEBUG') and v:
                    env[k] = v
    except Exception:
        pass
    return env


class Plugin:
    proc = None
    stato = 'fermo'        # fermo | preparazione | avvio | consenso | attesa | collegato | in-onda | errore
    messaggio = ''
    regia = ''
    codice = ''
    ultime = []
    omt_proc = None
    omt_voluto = False
    cursore = False
    fps = 30
    lingua = 'en'
    omt_info = ''

    def _imposta(self, stato, messaggio=''):
        self.stato, self.messaggio = stato, messaggio

    def _salva(self):
        try:
            os.makedirs(DIR_IMPOSTAZIONI, exist_ok=True)
            with open(os.path.join(DIR_IMPOSTAZIONI, 'impostazioni.json'), 'w') as f:
                json.dump({'codice': self.codice, 'omt': self.omt_voluto, 'cursore': self.cursore, 'fps': self.fps}, f)
        except Exception as e:
            decky.logger.warning(f'impostazioni non salvate: {e}')

    def _carica(self):
        try:
            with open(os.path.join(DIR_IMPOSTAZIONI, 'impostazioni.json')) as f:
                d = json.load(f)
                self.codice, self.omt_voluto = d.get('codice', ''), bool(d.get('omt', False))
                self.cursore = bool(d.get('cursore', False))
                self.fps = 60 if d.get('fps') == 60 else 30
        except Exception:
            self.codice, self.omt_voluto = '', False

    # ---------- chiamate dal pannello ----------
    async def leggi_stato(self):
        return {'stato': self.stato, 'messaggio': self.messaggio, 'regia': self.regia,
                'codice': self.codice, 'attivo': self.proc is not None and self.proc.returncode is None,
                'omt': self.omt_voluto, 'omt_attivo': self.omt_proc is not None and self.omt_proc.returncode is None,
                'omt_info': self.omt_info, 'cursore': self.cursore, 'fps': self.fps}

    async def imposta_lingua(self, lingua: str):
        # lingua dell'interfaccia di Steam: serve per i nomi delle sorgenti che vede la regia
        self.lingua = lingua if lingua in ('it', 'en', 'es', 'pt', 'fr', 'de') else 'en'
        return True

    async def imposta_fps(self, fps: int):
        # 30 o 60, cambia al volo: l'invio legge il file «fps» due volte al secondo
        self.fps = 60 if int(fps) == 60 else 30
        self._salva()
        self._file_fps()
        return True

    def _file_fps(self):
        d = os.path.join(f'/run/user/{os.getuid()}', 'viola-capture')
        try:
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, 'fps'), 'w') as f:
                f.write(str(self.fps))
        except Exception as e:
            decky.logger.warning(f'fps: {e}')

    async def imposta_cursore(self, acceso: bool):
        # vale dal prossimo avvio dell'invio (collegamento o OMT)
        self.cursore = bool(acceso)
        self._salva()
        self._interruttore_cursore()
        return True

    def _interruttore_cursore(self):
        # l'invio controlla questo file due volte al secondo: il cursore compare o sparisce al volo
        d = os.path.join(f'/run/user/{os.getuid()}', 'viola-capture')
        f = os.path.join(d, 'cursore.on')
        try:
            os.makedirs(d, exist_ok=True)
            if self.cursore:
                open(f, 'a').close()
            elif os.path.exists(f):
                os.remove(f)
        except Exception as e:
            decky.logger.warning(f'cursore: {e}')

    async def imposta_omt(self, acceso: bool):
        self.omt_voluto = bool(acceso)
        avviso = ''
        if acceso and self.proc and self.proc.returncode is None:
            await self._ferma()
            self._imposta('fermo')
            avviso = '@av_codice_chiuso'
        self._salva()
        if acceso:
            if not (self.omt_proc and self.omt_proc.returncode is None):
                asyncio.get_event_loop().create_task(self._omt_avvia())
        else:
            await self._omt_ferma()
        return avviso or True

    async def _omt_avvia(self):
        self.omt_info = '@omt_avvio'
        rc, out = await self._esegui('python3', os.path.join(BIN, 'misura.py'), 'gamescope')
        dim = 'x'.join(out.split()[:2]) if rc == 0 and len(out.split()) >= 2 else '1280x800'
        self.omt_proc = await asyncio.create_subprocess_exec(
            'python3', os.path.join(BIN, 'omt-invio.py'), '--nome', modello(), '--dimensione', dim, *(['--cursore'] if self.cursore else []),
            env=ambiente(), cwd=BIN, start_new_session=True,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
        indirizzo, nome = '', ''
        try:
            async for raw in self.omt_proc.stdout:
                l = raw.decode(errors='replace').rstrip()
                decky.logger.info(l)
                if 'sorgente in rete:' in l:
                    nome = l.split('sorgente in rete:', 1)[1].strip()
                elif 'indirizzo:' in l:
                    indirizzo = l.split('indirizzo:', 1)[1].strip()
                elif 'programmi collegati:' in l:
                    n = l.rsplit(':', 1)[1].strip()
                    self.omt_info = f'@omt_info|{nome}|{indirizzo}|{n}'
                    continue
                else:
                    continue
                self.omt_info = f'@omt_info|{nome}|{indirizzo}|'
        except Exception as e:
            decky.logger.warning(f'OMT: lettura interrotta: {e}')
        rc = await self.omt_proc.wait()
        self.omt_proc = None
        self.omt_info = '' if not self.omt_voluto else f'@omt_fermo|{rc}'

    async def _omt_ferma(self):
        p = self.omt_proc
        if not p or p.returncode is not None:
            return
        # solo al programma OMT, non a tutto il gruppo: chiude lui le catture in ordine (prima si stacca da gamescope)
        try:
            p.terminate()
        except Exception:
            pass
        try:
            await asyncio.wait_for(p.wait(), 10)
        except asyncio.TimeoutError:
            try:
                os.killpg(p.pid, 9)
            except Exception:
                p.kill()

    async def collega(self, codice: str):
        codice = (codice or '').strip()
        if not CODICE_OK.match(codice):
            self._imposta('errore', '@codice_non_valido')
            return False
        if self.proc and self.proc.returncode is None:
            return True
        avviso = ''
        if self.omt_voluto or (self.omt_proc and self.omt_proc.returncode is None):
            # gamescope regge una sola cattura per volta: con due il video si ferma su entrambe
            self.omt_voluto = False
            await self._omt_ferma()
            avviso = '@av_omt_spento'
        self.codice = codice
        self._salva()
        self.ultime = []
        asyncio.get_event_loop().create_task(self._avvia(codice))
        return avviso or True

    async def rispondi(self, si: bool):
        if self.stato != 'consenso' or not self.proc or not self.proc.stdin:
            return False
        self.proc.stdin.write(b's\n' if si else b'n\n')
        await self.proc.stdin.drain()
        self._imposta('attesa' if si else 'fermo', '@attesa_regia' if si else '')
        return True

    async def scollega(self):
        await self._ferma()
        self._imposta('fermo')
        return True

    # ---------- interno ----------
    async def _esegui(self, *cmd):
        p = await asyncio.create_subprocess_exec(*cmd, env=ambiente(),
                                                 stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
        out, _ = await p.communicate()
        return p.returncode, out.decode(errors='replace')

    async def _prepara_runtime(self):
        if not shutil.which('flatpak'):
            self._imposta('errore', '@flatpak_mancante')
            return False
        rc, _ = await self._esegui('flatpak', 'info', RUNTIME)
        if rc == 0:
            return True
        self._imposta('preparazione', '@primo_avvio')
        await self._esegui('flatpak', 'remote-add', '--user', '--if-not-exists', 'flathub',
                           'https://dl.flathub.org/repo/flathub.flatpakrepo')
        rc, out = await self._esegui('flatpak', 'install', '--user', '-y', '--noninteractive', 'flathub', RUNTIME)
        if rc != 0:
            decky.logger.error(out[-2000:])
            self._imposta('errore', '@download_fallito')
            return False
        return True

    async def _avvia(self, codice):
        self.regia = ''
        if not await self._prepara_runtime():
            return
        self._imposta('avvio', '@collegamento_server')
        nome = modello()
        self.proc = await asyncio.create_subprocess_exec(
            'bash', os.path.join(BIN, 'avvia.sh'), codice, '--macchina', '--nome', nome, '--lingua', self.lingua, *(['--cursore'] if self.cursore else []), *self._opzioni(),
            env=ambiente(), cwd=BIN, start_new_session=True,
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
        try:
            async for raw in self.proc.stdout:
                self._riga(raw.decode(errors='replace').rstrip())
        except Exception as e:
            decky.logger.warning(f'lettura interrotta: {e}')
        rc = await self.proc.wait()
        self.proc = None
        if self.stato not in ('fermo', 'errore'):
            self._imposta('errore' if rc else 'fermo', self._motivo() if rc else '')

    def _opzioni(self):
        # opzioni per le prove, una per riga, in ~/.config/viola-capture/opzioni (es. --software, --profilo main)
        try:
            with open(os.path.join(decky.DECKY_USER_HOME, '.config', 'viola-capture', 'opzioni')) as f:
                return [t for t in f.read().split() if t.startswith('--') or re.match(r'^[a-z0-9]+$', t)]
        except Exception:
            return []

    def _motivo(self):
        for l in reversed(self.ultime):
            if 'chiuso:' in l:
                return l.split('chiuso:', 1)[1].strip()
        return '@chiuso_generico'

    def _riga(self, l):
        if not l:
            return
        decky.logger.info(l)
        self.ultime = (self.ultime + [l])[-30:]
        if l.startswith('@@CONSENSO '):
            self.regia = l[len('@@CONSENSO '):].strip()
            self._imposta('consenso', f'@chiede_gioco|{self.regia}')
            asyncio.get_event_loop().create_task(decky.emit('consenso', self.regia))
        elif 'in attesa che' in l:
            self._imposta('attesa', '@attesa_regia')
        elif 'collegamento: connected' in l:
            self._imposta('collegato', '@collegato')
        elif 'in onda:' in l:
            self._imposta('in-onda', '@in_onda')
        elif 'fermo:' in l and self.stato == 'in-onda':
            self._imposta('collegato', '@collegato_non_onda')
        elif 'non è collegata' in l or 'riprovo' in l:
            self._imposta('attesa', '@regia_assente')
        elif 'la regia ha chiuso VIOLA' in l:
            self._imposta('attesa', '@regia_chiusa')
        elif 'chiuso:' in l:
            self._imposta('errore', l.split('chiuso:', 1)[1].strip())

    async def _ferma(self):
        p = self.proc
        if not p or p.returncode is not None:
            return
        # prima ci si stacca da gamescope e si ferma la cattura con calma: se la cattura viene uccisa
        # mentre è collegata, gamescope può andare in crash (e la Steam Machine riparte)
        await self._esegui('pw-link', '-d', 'gamescope', 'viola-deck')
        await asyncio.sleep(0.5)
        await self._esegui('pkill', '-INT', '-f', 'pipewiresrc autoconnect=false client-name=viola-deck ')
        await asyncio.sleep(1.0)
        try:
            os.killpg(p.pid, 15)
        except Exception:
            p.terminate()
        try:
            await asyncio.wait_for(p.wait(), 5)
        except asyncio.TimeoutError:
            try:
                os.killpg(p.pid, 9)
            except Exception:
                p.kill()
        # la cattura fuori da Flatpak si chiude da sola; per sicurezza, ma solo dopo averle dato tempo
        await asyncio.sleep(2.0)
        await self._esegui('pkill', '-f', 'viola-deck-cattura')

    async def _main(self):
        self._carica()
        self._interruttore_cursore()
        self._file_fps()
        decky.logger.info('VIOLA Capture pronto')
        if self.omt_voluto:
            asyncio.get_event_loop().create_task(self._omt_avvia())

    async def _unload(self):
        await self._ferma()
        await self._omt_ferma()

    async def _uninstall(self):
        await self._ferma()
        await self._omt_ferma()

<p align="center"><img src="assets/logo-256.png" width="128" alt="VIOLA Capture"></p>

<h1 align="center">VIOLA Capture for Steam Deck</h1>

<p align="center"><a href="#english">English</a> · <a href="#italiano">Italiano</a></p>

---

## English

A [Decky Loader](https://decky.xyz) plugin that sends the game you are playing on a **Steam Deck** or **Steam Machine** (SteamOS, Game Mode) to **[VIOLA](https://lorelive.org/viola/)**, the live video mixer by Lorelive. Video and audio go straight into your show.

### Features
- **Code connection**: type the code shown by VIOLA, and the director accepts. Works over the Internet, peer‑to‑peer.
- **OMT on your local network**: the Deck appears automatically as an OMT source in VIOLA and other OMT‑compatible software.
- 30 or 60 fps, switchable live. Resolution follows the screen, up to 1080p.
- Optional mouse cursor. Game audio in stereo.
- Panel in English, Italian, Spanish, Portuguese, French and German (follows Steam's language).

### Install, step by step
You only do this once. It takes about 10 minutes.

**A. Install Decky Loader** (skip if you already see the Decky icon in the Quick Access menu)
1. Press the **STEAM** button → **Power** → **Switch to Desktop**.
2. In Desktop Mode open a web browser and go to **https://decky.xyz**.
3. Click **Download** and save the file `decky_installer.desktop`.
4. Open the **Downloads** folder, double‑click `decky_installer.desktop` and choose **Continue**.
5. If asked, type your `deck` user password (if you never set one, open the Konsole app and type `passwd` first).
6. Choose **Install release** and wait for "Installation complete".
7. Double‑click **Return to Gaming Mode** on the desktop.

**B. Turn on Decky's Developer mode**
1. Press the **•••** button (Quick Access menu) and open the **Decky** tab (plug icon).
2. Select the **gear** icon at the top right.
3. In **General**, switch on **Developer mode**. A new **Developer** section appears in the list on the left.

**C. Install VIOLA Capture**
1. Open the **Developer** section.
2. Select the field next to **Install Plugin from URL** and paste or type this address
   (press **STEAM + X** to open the keyboard):
   `https://github.com/loreska/VIOLA-Capture-Decky/releases/latest/download/viola-capture-decky.zip`
3. Select **Install**, then **Install** again in the confirmation window.
4. Go back to the Decky tab: **VIOLA Capture** is now in the list.

**Update**: repeat step C. The address always points to the latest version.

**Uninstall**: Decky tab → gear icon → **Plugins** → **•••** next to VIOLA Capture → **Uninstall**.

### Use it
**Over the Internet, with a code**
1. In VIOLA, select **+ Add source → Capture remoto** (remote capture) and copy the code it shows.
2. Start your game, press **•••** → Decky → **VIOLA Capture**.
3. Type the code in **Director code** and select **Connect**.
4. In VIOLA, accept the request. If the Deck then asks, select **Allow**. The game appears as a source, with its audio.
5. To stop, select **Disconnect** in the panel.

**On your local network, with OMT**
1. Make sure the Deck and the VIOLA computer are on the same Wi‑Fi or network.
2. In the VIOLA Capture panel, switch on **Local network (OMT)** and confirm.
3. In VIOLA (or any OMT software) add an **OMT** source: the Deck appears in the list by itself.

Code connection and OMT can't be on at the same time: turning one on switches the other off.

**Options in the panel**: **60 fps** (smoother, uses more bandwidth and battery; applies immediately), **Show mouse cursor**.

### Troubleshooting
- **Black image in VIOLA**: make sure a game is running in Game Mode, then disconnect and connect again.
- **No audio, or mono**: update VIOLA to 0.2.4 or later.
- **The Deck doesn't appear in OMT**: check that both devices are on the same network and that no firewall on the computer blocks UDP port 5353 (mDNS).

### Requirements
- SteamOS in Game Mode (tested on SteamOS 3.9).
- VIOLA 0.2.3 or later on the receiving computer (stereo audio from VIOLA 0.2.4).

### Building from source
```
bin/omt/costruisci.sh   # builds libomt.so and libvmx.so (needs dotnet-sdk-10.0, on Ubuntu 24.04)
./crea-zip.sh           # builds the frontend and creates out/viola-capture-decky.zip
```

### Notes
VIOLA Capture is not affiliated with, endorsed by or sponsored by Valve Corporation. Steam, Steam Deck and SteamOS are trademarks of Valve Corporation. It is not distributed through the official Decky plugin store.

---

## Italiano

Un plugin per [Decky Loader](https://decky.xyz) che manda il gioco che stai giocando su **Steam Deck** o **Steam Machine** (SteamOS, Modalità Gioco) a **[VIOLA](https://lorelive.org/viola/)**, il mixer video dal vivo di Lorelive. Video e audio entrano direttamente nella tua regia.

### Funzioni
- **Collegamento con codice**: inserisci il codice mostrato da VIOLA e la regia accetta. Funziona via Internet, punto a punto.
- **OMT in rete locale**: il Deck compare da solo come sorgente OMT in VIOLA e negli altri programmi compatibili.
- 30 o 60 fps, cambiabili mentre trasmetti. La risoluzione segue lo schermo, fino a 1080p.
- Cursore del mouse a scelta. Audio del gioco in stereo.
- Pannello in italiano, inglese, spagnolo, portoghese, francese e tedesco (segue la lingua di Steam).

### Installazione passo passo
Si fa una volta sola, in circa 10 minuti.

**A. Installa Decky Loader** (salta questo punto se nel menu di accesso rapido vedi già l'icona di Decky)
1. Premi il tasto **STEAM** → **Spegni** → **Passa al desktop**.
2. In Modalità Desktop apri un browser e vai su **https://decky.xyz**.
3. Fai clic su **Download** e salva il file `decky_installer.desktop`.
4. Apri la cartella **Download**, fai doppio clic su `decky_installer.desktop` e scegli **Continua**.
5. Se te la chiede, inserisci la password dell'utente `deck` (se non l'hai mai impostata, apri prima l'app Konsole e scrivi `passwd`).
6. Scegli **Install release** e aspetta il messaggio di installazione completata.
7. Fai doppio clic su **Torna alla Modalità Gioco** sul desktop.

**B. Attiva la Modalità sviluppatore di Decky**
1. Premi il tasto **•••** (menu di accesso rapido) e apri la scheda **Decky** (icona a spina).
2. Seleziona l'icona a **ingranaggio** in alto a destra.
3. In **Generale** attiva **Modalità sviluppatore**. Nell'elenco a sinistra compare la sezione **Sviluppatore**.

**C. Installa VIOLA Capture**
1. Apri la sezione **Sviluppatore**.
2. Seleziona il campo accanto a **Installa plugin da URL** e incolla o scrivi questo indirizzo
   (premi **STEAM + X** per aprire la tastiera):
   `https://github.com/loreska/VIOLA-Capture-Decky/releases/latest/download/viola-capture-decky.zip`
3. Seleziona **Installa**, poi di nuovo **Installa** nella finestra di conferma.
4. Torna alla scheda Decky: **VIOLA Capture** ora è nell'elenco.

**Aggiornare**: ripeti il punto C. L'indirizzo porta sempre all'ultima versione.

**Disinstallare**: scheda Decky → ingranaggio → **Plugin** → **•••** accanto a VIOLA Capture → **Disinstalla**.

### Come si usa
**Via Internet, con un codice**
1. In VIOLA seleziona **+ Aggiungi sorgente → Capture remoto** e copia il codice che compare.
2. Avvia il gioco, premi **•••** → Decky → **VIOLA Capture**.
3. Scrivi il codice in **Codice della regia** e seleziona **Collegati**.
4. In VIOLA accetta la richiesta. Se il Deck te lo chiede, seleziona **Consenti**. Il gioco compare come sorgente, con il suo audio.
5. Per smettere seleziona **Scollega** nel pannello.

**In rete locale, con OMT**
1. Controlla che il Deck e il computer con VIOLA siano sulla stessa rete Wi‑Fi o cablata.
2. Nel pannello VIOLA Capture attiva **Rete locale (OMT)** e conferma.
3. In VIOLA (o in un altro programma OMT) aggiungi una sorgente **OMT**: il Deck compare da solo nell'elenco.

Collegamento con codice e OMT non possono essere attivi insieme: accendendone uno, l'altro si spegne.

**Opzioni del pannello**: **60 fotogrammi al secondo** (più fluido, usa più rete e batteria; vale subito), **Mostra il cursore del mouse**.

### Problemi comuni
- **Immagine nera in VIOLA**: controlla che un gioco sia avviato in Modalità Gioco, poi scollega e ricollega.
- **Niente audio, o audio mono**: aggiorna VIOLA alla 0.2.4 o successiva.
- **Il Deck non compare tra le sorgenti OMT**: controlla che i due dispositivi siano sulla stessa rete e che il firewall del computer non blocchi la porta UDP 5353 (mDNS).

### Requisiti
- SteamOS in Modalità Gioco (provato su SteamOS 3.9).
- VIOLA 0.2.3 o successivo sul computer che riceve (audio stereo da VIOLA 0.2.4).

### Note
VIOLA Capture non è affiliato, approvato o sponsorizzato da Valve Corporation. Steam, Steam Deck e SteamOS sono marchi di Valve Corporation. Non è distribuito tramite il negozio ufficiale dei plugin di Decky.

---

## License · Licenza

© 2026 Fabrizia Malgieri – Lorelive. Released under the **GNU General Public License v3.0** ([LICENSE](LICENSE)).

The bundled `libomt` and `libvmx` libraries (Open Media Transport) are distributed under their own licenses: see `bin/omt/LICENSE-OMT.txt` and `bin/omt/LICENSE-VMX.txt`. The patches in `bin/omt/` adapt them to SteamOS.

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

### Install
1. Install [Decky Loader](https://decky.xyz) if you don't have it.
2. In Decky's settings, turn on **Developer mode**.
3. In the new **Developer** section, choose **Install plugin from URL** and paste the link of the latest release:
   `https://github.com/loreska/VIOLA-Capture-Decky/releases/latest/download/viola-capture-decky.zip`
4. Open the Quick Access menu (**•••**) → Decky → **VIOLA Capture**.

To update, repeat step 3.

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

### Installazione
1. Installa [Decky Loader](https://decky.xyz), se non ce l'hai.
2. Nelle impostazioni di Decky attiva la **Modalità sviluppatore**.
3. Nella nuova sezione **Sviluppatore** scegli **Installa plugin da URL** e incolla il link dell'ultima versione:
   `https://github.com/loreska/VIOLA-Capture-Decky/releases/latest/download/viola-capture-decky.zip`
4. Apri il menu di accesso rapido (**•••**) → Decky → **VIOLA Capture**.

Per aggiornare, ripeti il passo 3.

### Requisiti
- SteamOS in Modalità Gioco (provato su SteamOS 3.9).
- VIOLA 0.2.3 o successivo sul computer che riceve (audio stereo da VIOLA 0.2.4).

### Note
VIOLA Capture non è affiliato, approvato o sponsorizzato da Valve Corporation. Steam, Steam Deck e SteamOS sono marchi di Valve Corporation. Non è distribuito tramite il negozio ufficiale dei plugin di Decky.

---

## License · Licenza

© 2026 Fabrizia Malgieri – Lorelive. Released under the **GNU General Public License v3.0** ([LICENSE](LICENSE)).

The bundled `libomt` and `libvmx` libraries (Open Media Transport) are distributed under their own licenses: see `bin/omt/LICENSE-OMT.txt` and `bin/omt/LICENSE-VMX.txt`. The patches in `bin/omt/` adapt them to SteamOS.

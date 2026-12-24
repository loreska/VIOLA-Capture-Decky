#!/bin/bash
# VIOLA Capture per SteamOS – prototipo. Uso:  bash avvia.sh CODICE   (aggiungi --prova per le barre di prova)
# Il gioco viene catturato qui fuori (dentro Flatpak gamescope non si lascia catturare) e passato
# al prototipo dentro Flatpak tramite il file speciale video.fifo.
DIR="$(cd "$(dirname "$0")" && pwd)"
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
FPS=30; EXTRA=()
PROVA=0; MASSIMO=""; CURSORE=0; ARGS=()
# --massimo LxA (solo per avvia.sh): risoluzione massima da inviare, es. --massimo 1280x720
while [ $# -gt 0 ]; do
  case "$1" in
    --prova) PROVA=1; ARGS+=("$1");;
    --massimo) MASSIMO="$2"; shift;;
    --cursore) CURSORE=1;;
    *) ARGS+=("$1");;
  esac; shift
done
set -- "${ARGS[@]}"
# chiude eventuali prove rimaste aperte (due invii con lo stesso nome si rubano la cattura)
pkill -f "viola-deck-cattura" 2>/dev/null; pkill -f "viola-capture-deck.py" 2>/dev/null; sleep 0.3
# il fifo va in una cartella dell'utente: la cartella del plugin Decky è di root e lì non si può creare
FD="$XDG_RUNTIME_DIR/viola-capture"; mkdir -p "$FD"; FIFO="$FD/video.fifo"; AFIFO="$FD/audio.fifo"
NOAUDIO=0; TONO=0; for a in "$@"; do [ "$a" = "--no-audio" ] && NOAUDIO=1; [ "$a" = "--tono" ] && TONO=1; done
# gamescope manda un fotogramma solo quando lo schermo cambia: «keepalive» ripete l'ultimo, così l'immagine resta fluida
KA=""; gst-inspect-1.0 pipewiresrc 2>/dev/null | grep -q keepalive-time && KA="keepalive-time=16"

if [ $PROVA = 0 ]; then
  rm -f "$FIFO"; mkfifo "$FIFO"
  # risoluzione: quella di gamescope (Deck 1280×800, TV o Steam Machine 16:9), al massimo 1920×1080
  read -r W H < <(python3 "$DIR/misura.py" gamescope $MASSIMO 2>/dev/null); W=${W:-1280}; H=${H:-800}
  # cursore del mouse (gamescope non lo mette nel video): lo disegna cursore.py fra la cattura e il fifo
  # sempre presente: si accende e spegne al volo con il file cursore.on (lo gestisce il pannello)
  FILTRO="python3 $DIR/cursore.py $W $H"; if [ $CURSORE = 1 ]; then touch "$FD/cursore.on"; else rm -f "$FD/cursore.on"; fi
  # processo separato, staccato dalla tastiera: non può rubare l'input né bloccare Ctrl+C
  setsid bash -c '
    exec -a viola-deck-cattura bash -c "
      while kill -0 $2 2>/dev/null; do
        gst-launch-1.0 -q pipewiresrc autoconnect=false client-name=viola-deck stream-properties=\\\"props,node.name=viola-deck\\\" $3 do-timestamp=true ! video/x-raw ! videorate max-rate=60 drop-only=true ! videoscale ! videoconvert \
          ! video/x-raw,format=NV12,width=$5,height=$6 ! queue leaky=downstream max-size-buffers=1 max-size-bytes=0 max-size-time=0 ! fdsink fd=1 sync=false 2>/dev/null | $4 > \"$0\"
        sleep 1
      done"' "$FIFO" "$FPS" $$ "$KA" "$FILTRO" "$W" "$H" </dev/null >/dev/null 2>&1 &
  # collega gamescope alla cattura ogni secondo; quando il programma si chiude, spegne tutto e toglie il fifo
  setsid bash -c 'exec -a viola-deck-cattura-link bash -c "while kill -0 $1 2>/dev/null; do pw-link gamescope viola-deck >/dev/null 2>&1; sleep 1; done; pw-link -d gamescope viola-deck >/dev/null 2>&1; sleep 0.5; rm -f \"$0\"; pkill -INT -f \"gst-launch-1.0 -q pipewiresrc autoconnect=false client-name=viola-deck \"; sleep 1; pkill -f viola-deck-cattura"' "$FIFO" $$ </dev/null >/dev/null 2>&1 &
  EXTRA=(--fifo "$FIFO" --fps $FPS --dimensione "${W}x${H}")
  if [ $NOAUDIO = 0 ] && [ $TONO = 0 ] && [ -z "${DECK_AUDIO_FLATPAK:-}" ]; then
    rm -f "$AFIFO"; mkfifo "$AFIFO"
    setsid bash -c 'exec -a viola-deck-cattura-audio bash "$0" "$1" "$2"' "$DIR/cattura-audio.sh" "$AFIFO" $$ </dev/null >/dev/null 2>&1 &
    EXTRA+=(--audio-fifo "$AFIFO")
  fi
fi

# variabili per le prove (es. OPENSSL_ia32cap per escludere istruzioni del processore)
ENVX=(); [ -n "${OPENSSL_ia32cap:-}" ] && ENVX+=(--env=OPENSSL_ia32cap="$OPENSSL_ia32cap")
exec flatpak run "${ENVX[@]}" --device=dri --share=network --socket=pulseaudio \
  --filesystem=xdg-run/pipewire-0 --filesystem="$DIR":ro --filesystem=xdg-run/viola-capture --filesystem=xdg-config/viola-capture:create \
  --env=GST_PLUGIN_FEATURE_RANK=vah264enc:MAX --env=DECK_DEBUG="${DECK_DEBUG:-}" --env=GST_DEBUG="${GST_DEBUG:-}" \
  --command=python3 org.gnome.Platform//51 "$DIR/viola-capture-deck.py" "${EXTRA[@]}" "$@"

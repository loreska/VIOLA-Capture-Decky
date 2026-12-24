#!/bin/bash
# Audio del Deck catturato fuori da Flatpak e passato al programma d'invio con un fifo, come il video.
# (Dentro Flatpak la sorgente audio di PipeWire fa scartare a VIOLA tutto il collegamento sulla Steam Machine.)
# Uso: cattura-audio.sh FIFO PID_DEL_PROGRAMMA
FIFO="$1"; PADRE="$2"
while kill -0 "$PADRE" 2>/dev/null && [ -p "$FIFO" ]; do
  gst-launch-1.0 -q pipewiresrc client-name=viola-deck-audio stream-properties="props,stream.capture.sink=true,node.name=viola-deck-audio" \
    ! audioconvert ! audioresample ! audio/x-raw,format=S16LE,layout=interleaved,rate=48000,channels=2 \
    ! queue leaky=downstream max-size-time=200000000 ! fdsink fd=1 sync=false > "$FIFO" 2>/dev/null
  sleep 1
done

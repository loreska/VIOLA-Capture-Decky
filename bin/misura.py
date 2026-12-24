#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Legge da PipeWire la risoluzione con cui gamescope pubblica lo schermo e propone quella da inviare:
# stessa forma (16:10 sul Deck, 16:9 su TV e Steam Machine), al massimo 1920×1080, lati pari.
# Stampa «LARGHEZZA ALTEZZA». Se non trova niente, 1280 800.
import json, subprocess, sys

MAX_W, MAX_H = 1920, 1080


def dimensioni(o, out):
    if isinstance(o, dict):
        w, h = o.get('width'), o.get('height')
        if isinstance(w, int) and isinstance(h, int) and w > 0 and h > 0:
            out.append((w, h))
        for k, v in o.items():
            if k in ('min', 'max', 'step'):  # intervalli ammessi, non la risoluzione vera
                continue
            dimensioni(v, out)
    elif isinstance(o, list):
        for v in o:
            dimensioni(v, out)


def misura(nome='gamescope'):
    try:
        dati = json.loads(subprocess.run(['pw-dump'], capture_output=True, text=True, timeout=5).stdout or '[]')
    except Exception:
        return None
    for ob in dati:
        info = ob.get('info') or {}
        if (info.get('props') or {}).get('node.name') != nome:
            continue
        params = info.get('params') or {}
        trovate = []
        dimensioni(params.get('Format'), trovate)      # formato in uso, se c'è
        if not trovate:
            dimensioni(params.get('EnumFormat'), trovate)
        if trovate:
            return max(trovate, key=lambda d: d[0] * d[1])
    return None


def adatta(w, h):
    s = min(1.0, MAX_W / w, MAX_H / h)
    w, h = int(w * s) // 2 * 2, int(h * s) // 2 * 2
    return max(w, 320), max(h, 180)


if __name__ == '__main__':
    d = misura(sys.argv[1] if len(sys.argv) > 1 else 'gamescope')
    if len(sys.argv) > 2:  # massimo scelto, es. 1280x720
        try:
            MAX_W, MAX_H = (int(x) for x in sys.argv[2].lower().split('x'))
        except ValueError:
            pass
    print(*(adatta(*d) if d else (1280, 800)))

#!/bin/bash
# Crea out/viola-capture-decky.zip pronto per Decky ("Installa plugin da URL/ZIP").
# Richiede: node/npm; bin/omt/libomt.so e libvmx.so (compilati con bin/omt/costruisci.sh).
set -e
cd "$(dirname "$0")"
npm ci --silent && npm run build --silent
for l in libomt.so libvmx.so; do [ -f bin/omt/$l ] || { echo "manca bin/omt/$l: esegui bin/omt/costruisci.sh"; exit 1; }; done
rm -rf out && mkdir -p out/viola-capture/bin/omt out/viola-capture/assets
cp plugin.json package.json main.py LICENSE README.md out/viola-capture/
cp -r dist out/viola-capture/
cp assets/logo.svg out/viola-capture/assets/
cp bin/*.py bin/*.sh out/viola-capture/bin/
cp bin/omt/*.so bin/omt/LICENSE* out/viola-capture/bin/omt/
(cd out && zip -qr viola-capture-decky.zip viola-capture)
echo "out/viola-capture-decky.zip"

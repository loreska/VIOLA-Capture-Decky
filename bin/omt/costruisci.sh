#!/bin/bash
# Compila libomt e libvmx per Linux x86-64 (Steam Deck, Steam Machine). Serve .NET 10 SDK con NativeAOT e clang++.
# Le patch: avvio senza avahi-daemon (niente scoperta automatica, l'invio funziona) e ripiego su IPv4 se IPv6 è spento.
set -e
QUI="$(cd "$(dirname "$0")" && pwd)"; T="$(mktemp -d)"; cd "$T"
for r in libvmx libomt libomtnet; do git clone -q --depth 1 https://github.com/openmediatransport/$r; done
(cd libomtnet && git apply "$QUI/libomtnet-linux.patch") && (cd libomt && git apply "$QUI/libomt-linux.patch")
(cd libvmx/build && bash buildlinuxx64.sh)
(cd libomtnet && dotnet build libomtnet.csproj -c Release)
RID="${RID:-linux-x64}"
(cd libomt && dotnet publish libomt.csproj -r "$RID" -c Release)
cp libvmx/build/libvmx.so "$QUI/"; cp "libomt/bin/Release/net10.0/$RID/publish/libomt.so" "$QUI/"
cp libomt/LICENSE.txt "$QUI/LICENSE-OMT.txt"; cp libvmx/LICENSE.txt "$QUI/LICENSE-VMX.txt"
echo "pronto: $QUI/libomt.so $QUI/libvmx.so"

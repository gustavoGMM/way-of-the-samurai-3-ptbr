#!/usr/bin/env bash
# Gera o patch e compila o instalador Windows (ADR-006). Requer Go e os originais em $ORIG (US.bra.original etc.).
# Uso: ORIG=/caminho/originais NOVO=/caminho/novos tools/instalador/build.sh
#   NOVO deve conter US.bra, GL.bra e WayOfTheSamurai3.exe já traduzidos (saída do build_fonte/patch_exe).
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"
ORIG="${ORIG:?defina ORIG}"; NOVO="${NOVO:?defina NOVO}"
python3 "$AQUI/../gera_patch.py" --orig-dir "$ORIG" --novo-us "$NOVO/US.bra" --novo-gl "$NOVO/GL.bra" \
  --novo-exe "$NOVO/WayOfTheSamurai3.exe" --saida "$AQUI/patch.bin.bz2"
cd "$AQUI"
CGO_ENABLED=0 GOOS=windows GOARCH=amd64 go build -trimpath -ldflags "-s -w -H=windowsgui" \
  -o "${SAIDA:-WAY_OF_THE_SAMURAI_3_BETA_INSTALLER.exe}" .

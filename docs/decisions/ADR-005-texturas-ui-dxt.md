# ADR-005 — Edição de texturas de UI (DXT) com Pillow + etcpak + texture2ddecoder

Status: aceita (2026-12-15)

## Contexto
Títulos e rótulos de menu do WotS3 são texturas NiPixelData (DXT1/DXT5 com mipmaps) em `US\\UI\\*.nif`.
Para traduzi-los é preciso decodificar, redesenhar o texto e recodificar (com mipmaps).

## Prior art
Nenhuma ferramenta pública lida com NIFs Gamebryo 20.3.0.9 do WotS3 (ver `docs/research/prior-art.md`);
o parser de blocos é nosso (`src/wos3_ui/nifpix.py`, só stdlib). Para DXT não vale reescrever:

## Decisão
Ferramentas de build (NÃO o núcleo): `Pillow` (já em ADR-003), `etcpak` 0.9.15 (compressão BC1/BC3) e
`texture2ddecoder` 1.0.6 (decodificação). Instaladas por `pip` de PyPI; usadas só em
`tools/ui_texturas.py` / `tools/build_ui_texturas.py`. O núcleo (`src/`) segue só com stdlib (ADR-001).

## Alternativas rejeitadas
- Encoder DXT próprio: trabalho e risco de qualidade sem ganho.
- Editar à mão no Photoshop: não reproduzível, não escala para outros jogos.

## Consequências
Rótulos ficam parecidos, não idênticos, ao estilo original (fonte Cardo, OFL). Texturas originais nunca
são alteradas no disco: o build parte de `US.bra.original`.

# ADR-006 — Instalador em Go com delta por entrada do .bra

**Data:** 2026-12-15 · **Status:** aceita

**Contexto.** Precisamos de um `.exe` único que aplique a tradução em qualquer cópia Steam do jogo, sem distribuir arquivos do jogo (regra do projeto). O ambiente de desenvolvimento é Linux; o alvo é Windows.

**Decisão.**
- Instalador em **Go** (stdlib apenas: `compress/flate`, `compress/bzip2`, `crypto/sha256`, `embed`, `encoding/json`), compilado com `GOOS=windows`. Sem dependências externas, sem CGO. Python continua no núcleo (ADR-001); Go só no instalador.
- Patch gerado em Python (`tools/gera_patch.py`): delta cópia/inserção **no domínio descomprimido, por entrada** do .bra, + delta bruto para o exe; metadados em JSON; tudo comprimido com bz2 (Python comprime, Go descomprime) e embutido no .exe.
- O instalador recomprime as entradas alteradas (deflate raw, como o formato) e valida o **SHA-256 do conteúdo descomprimido** de cada uma; os bytes comprimidos podem diferir do build do dono, o conteúdo não.

**Alternativas.** xdelta3/bsdiff (indisponível/dependência binária, e inútil sobre blocos deflate); Python + PyInstaller (não cruza Linux→Windows); arquivos prontos (viola regra do projeto).

**Consequências.** Patch só serve para a versão Steam com os hashes conhecidos; novas versões do jogo exigem novo patch. Instalador de ~dezenas de MB (texturas editadas pesam).

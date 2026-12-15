# ADR-003: Pillow (só no build) para desenhar os rótulos de menu em pt-BR

- **Status:** aceita (2026-12-14, pedido do dono: traduzir menu inicial e telas)
- **Contexto:** os botões do menu inicial, a tela de status, a ferraria etc. são imagens com o texto desenhado (`LangSprites.nif`, `*UI.nif`). Para traduzir, é preciso desenhar texto novo em fonte serifada, com contorno e brilho. O núcleo (stdlib, ADR-001) não tem rasterizador de fontes.
- **Prior art:** não existe ferramenta pública para essas texturas. Alternativa sem dependência: montar as letras a partir das palavras que já existem nas imagens. Descartada: faltam letras (ã, ç maiúsculo, etc.) e o visual fica irregular.
- **Decisão:** usar **Pillow** (licença HPND, permissiva; já instalado no ambiente de trabalho, versão 13.0.0) apenas em `tools/rotulos_pillow.py`, e a fonte **Cardo** (SIL OFL) já presente no ambiente. Pillow **não** é importado por `src/`. O resultado (pixels) é gravado nas texturas pelo código em stdlib.
- **Consequências:** o build dos rótulos exige Pillow + uma fonte serifada. Nenhum binário é baixado. Se o ambiente mudar, a ferramenta falha com mensagem clara (`WOS3_FONTE`).
- **Reavaliar:** se o visual da Cardo incomodar o dono, trocar a fonte (outra OFL) sem mudar a arquitetura.

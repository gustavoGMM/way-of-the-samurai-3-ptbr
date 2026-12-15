# Produto — Tradução pt-BR de Way of the Samurai 3

## O que é

Conjunto de ferramentas e processo, rodando **localmente** na máquina do dono (Windows, jogo em `F:\SteamLibrary\steamapps\common\Way of the Samurai 3`), para extrair os textos do jogo, traduzi-los com IA (Claude) com contexto e consistência, e reinseri-los gerando um patch instalável e reversível.

## Para quem

Uso pessoal do dono do projeto. **Sem distribuição** do jogo, de assets ou de textos extraídos.

## Critério de decisão (desempate de prioridades)

1. **Integridade do jogo e reversibilidade** (nunca deixar o jogo num estado irrecuperável).
2. **Qualidade e consistência da tradução** (naturalidade, voz dos personagens, glossário estável).
3. **Cobertura** (quanto do texto visível está em pt-BR).
4. Reaproveitamento para outros jogos — só depois de o piloto funcionar.

## Fora de escopo (por enquanto)

Texto embutido em imagens/texturas da UI; áudio/dublagem; legendas de vídeo; multiplayer/online; GUI; suporte a outras engines; distribuição pública.

## Qualidade esperada da tradução

Preservar significado, contexto narrativo, personalidade, humor e ironia; consistência de nomes e termos; respeitar limite de tamanho; preservar placeholders, tags e códigos de formatação; identificar o que **não** traduzir; acentuação correta (depende de resolver a fonte do jogo). Guia de estilo por jogo em `games/<slug>/style.md` (a criar no G3).

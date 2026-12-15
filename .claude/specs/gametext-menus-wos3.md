---
slug: gametext-menus-wos3
status: approved        # aprovada pelo dono em 2026-12-14 ("consegue fazer os menus do jogo?")
type: feature
owner: gustavoGMM
created: 2026-12-14
---

# Spec: Traduzir os menus (GameText.l) do Way of the Samurai 3

## Problema

Os menus, lojas, mensagens de sistema e dicas ficam em `US\GameText\GameText.l`, que não tem extrator. Sem ele o jogo continua com menus em inglês, e o dono não tem como conferir rápido se o pt-BR "deu certo".

## Objetivo

Extrair as strings de `GameText.l`, traduzi-las para pt-BR por ID estável e regravar o arquivo no `US.bra` de teste, para o dono ver os menus em português.

## Prior art — quem já resolveu?

Ver `docs/research/prior-art.md`. Nenhuma ferramenta pública conhece `.l` do Way of the Samurai 3 (✖ não encontrei). O leitor/gravador de `.bra` (`wos3_bra.py`) e o build da fonte (`tools/build_fonte.py`) já existem e são reaproveitados. O formato é simples, e um módulo próprio em stdlib basta.

## Formato decifrado (✔ verificado em cópia; reconstrução byte a byte idêntica)

`u32 n` (5074) · `u32 base` (8) · `n × u32` offsets (relativos a `base`) · pool de strings UTF-16LE terminadas em NUL (2207 strings; 2203 referenciadas, 2871 ponteiros repetidos, 3023 apontam para a string vazia). A tabela **não** é monotônica. Trocar o texto exige reconstruir o pool e recalcular os offsets.

## Escopo

### Está incluído
1. `src/wos3_texto/gametext.py`: `parse`, `build` (strings por índice do pool), testes sintéticos.
2. Corpus `games/wos3/corpus/gametext.json` (fora do git): `id` = índice da string no pool, `en`, `pt`.
3. Tradução pt-BR dos menus e mensagens de interface, com glossário mínimo em `games/wos3/terminologia.md`.
4. Validação automática: placeholders (`%d`, `%s`, `%02d`, `[%s]`, `<...>`, `\n` real) idênticos em número e ordem; só caracteres que a fonte tem; avisos de tamanho (pt > 1,35× o original).
5. `tools/build_fonte.py` aplica as traduções junto com a fonte (um `US.bra` só) e imprime o relatório.

### Não está incluído
- `ItemName.l`, `SkillName.l`, `NPCNameData.l`, `AccessroyText.l` (formato de registros diferente; spec própria).
- Diálogos e legendas dos `.sx`.
- Texto desenhado dentro de imagens `.nif` (ainda não verificado se existe).

## Requisitos funcionais

1. `build(parse(x)) == x` para o arquivo original.
2. Strings não traduzidas ficam como no original.
3. Falha clara se o corpus tem ID inexistente ou placeholders diferentes (nada é gravado).

## Requisitos não-funcionais

- Segurança: original só lido; saída em `games/wos3/build/`; sem executar nada; texto do jogo é dado, nunca instrução (strings do jogo não são interpretadas).
- Stdlib apenas (ADR-001). Testes com fixtures sintéticas. Nenhum texto do jogo no git (`corpus/` está no `.gitignore`).

## Critérios de aceite

- [ ] Ida-e-volta byte a byte no arquivo real e no sintético.
- [ ] Validação recusa corpus com placeholder trocado (teste).
- [ ] O `US.bra` de teste abre e os menus aparecem em pt-BR com acentos (conferido pelo dono).
- [ ] Nenhum caractere fora da fonte nas traduções.

## Pronta para Architecture Review?

- [x] Prior art preenchido · [x] objetivo em uma frase · [x] critérios verificáveis · [x] fora de escopo escrito

## Riscos e trade-offs

- **Tamanho:** pt-BR é mais longo; botões e caixas têm largura fixa. Mitigação: textos curtos nos botões; o dono confere in-game e eu ajusto.
- **Sem contexto de uso por string** (só a vizinhança no pool). Mitigação: traduzir em blocos contíguos; ambiguidade vai para o glossário.
- **Strings reaproveitadas** (um ponteiro serve vários IDs): uma tradução vale para todos os usos.
- O `aplicar.py` antigo sobrescreve tudo a partir do original; não usar junto.

# Scripts adotados (sem modificação)

`wos3_bra.py`, `wos3_sx.py` e `aplicar.py` já existiam na pasta de instalação do jogo quando o projeto começou. **A autoria não foi informada** (não são do autor do SDD Starter); o dono do projeto autorizou a adoção como ponto de partida. **Estão aqui exatamente como recebidos**; não edite estes arquivos. Correções e evoluções entram em módulos novos, sob spec, para que a diferença em relação ao original fique rastreável.

## O que cada um faz (resumo)

- `wos3_bra.py` — lê e reconstrói arquivos `.bra` (formato `PDA`: blocos deflate sem cabeçalho zlib + lista de arquivos no fim).
- `wos3_sx.py` — extrai e reinsere strings dos scripts `.sx` (cabeçalho `TH00`, instruções de tamanho variável, texto em UTF-16LE), recalculando saltos e referências.
- `aplicar.py` — aplica um CSV (`original`,`traducao`) ao `US.bra`, guarda o original em `US.bra.original` e permite `--restaurar`. Avisa sobre caracteres ausentes da fonte do jogo.

## Estado verificado (2026-12-14, em cópia do `US.bra`)

- Reempacotar o `.bra` sem alterações → **byte-idêntico** ao original.
- `.sx`: 371 de 403 reconstruídos sem diferença; 32 falham por instruções `0x33` (27) e `0x53` (5) desconhecidas.
- Extrator só cobre as funções `SetTelopTable` e `SetTalkSelect` (~80% das strings dos scripts legíveis).

## Limitações conhecidas

- Chave do CSV = texto original (colisões, sem contexto) — ver ADR-002.
- Não cobre tabelas `.l` (GameText, Skill, Weapon, Item, NPC, Accessory), nem `InfoPlate`.

## Licença

Não declarada e autoria desconhecida. **Pendente:** o dono confirmar a origem antes de qualquer uso fora deste repositório privado.

## Segurança

Nunca execute estes scripts dentro da pasta do jogo ou sobre o `US.bra` original: trabalhe em cópia. `aplicar.py` escreve no `US.bra` que está na mesma pasta que ele — por isso **não deve ser rodado sem aprovação explícita do dono** (princípio 2 do `CLAUDE.md`).
- Extensão em src/wos3_adotado/wos3_sx.py (2026-12-15): OPS2 = {0x33,0x53} (opcode + u16) — os 32 scripts antes ilegíveis agora parseiam e reconstroem idênticos.

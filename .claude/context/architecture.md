# Arquitetura — visão atual e alvo

> O que **existe hoje** está marcado como `[existe]`. O resto é alvo, sujeito a spec e a ADR.

## Princípios

1. **Fonte da verdade** = corpus + traduções versionados por **IDs estáveis**. Arquivos do jogo são saída de build.
2. **Adaptadores finos** sobre ferramentas existentes; abstração só quando existir o segundo adaptador.
3. LLM só onde há julgamento linguístico; todo o resto (máscara de placeholders, validação, build, restauração) é código determinístico.
4. Entrega pelo meio **menos invasivo** possível (overlay > arquivo adicional > modificar original com backup).

## Componentes (alvo)

| Componente | Responsabilidade | Estado |
|---|---|---|
| `recon` | Identificar formato, localizar texto, avaliar fonte/empacotamento. Somente leitura. | `[existe]` em `tools/recon/` |
| Leitor/gravador `.bra` (PDA) | Ler TOC, ler arquivos, reempacotar. Ida-e-volta verificada byte-idêntica. | `[existe]` `src/wos3_adotado/wos3_bra.py` (autoria não informada) |
| Parser/gravador `.sx` (TH00) | Extrair/reinserir strings UTF-16 recalculando saltos e referências. 371 de 403 scripts ok. | `[existe]` `wos3_sx.py`; 32 scripts pendentes (`0x33`, `0x53`) |
| `aplicar.py` | Aplica CSV, faz backup, verifica, restaura. | `[existe]` — a reavaliar (usa texto original como chave; sem contexto) |
| Extratores de tabelas `.l` | GameText, Skill, Weapon, Item, NPC, Accessory | alvo |
| Corpus normalizado | JSONL com IDs estáveis (ver ADR-002, proposta) | alvo |
| `terminology` | Glossário, personagens, guia de estilo | alvo (G3) |
| `translate` | Lotes por cena com contexto, máscara de placeholders, cache/TM, retomada | alvo (G4) |
| `validate` | Paridade de placeholders, tamanho, glifos da fonte, glossário | alvo (G5) |
| `patch` | Build, manifesto SHA-256, instalar/restaurar | alvo (G6/G8) |
| Ferramenta de fonte | Adicionar á ã í ó õ ú ao atlas | alvo — bloqueio principal |

## Regras de comunicação entre partes

Leitores de formato (`.bra`, `.sx`, `.l`, NIF) **não conhecem** tradução, IA nem glossário. A camada de tradução **não conhece** bytes de formato; fala só em corpus (IDs, texto, metadados). O build é o único ponto que junta os dois.

## O que este projeto proíbe (e por quê)

- Modificar `US.bra` original em lugar: usar sempre cópia de trabalho; `aplicar` parte de backup, nunca do arquivo já traduzido.
- Executar qualquer coisa de dentro da pasta do jogo que não seja o próprio jogo.
- Guardar conteúdo do jogo no git.

## Decisões registradas

ADRs em `docs/decisions/`. Consulte antes de propor algo que pareça já decidido.

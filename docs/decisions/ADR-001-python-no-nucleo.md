# ADR-001: Python (biblioteca padrão) no núcleo

- **Status**: accepted
- **Data**: 2026-12-14

## Contexto

Os scripts de engenharia reversa já existentes (`wos3_bra.py`, `wos3_sx.py`, `aplicar.py`) são Python e usam só a biblioteca padrão. A máquina do dono tem Python 3.12 (evidência: `__pycache__` com `cpython-312`). O ecossistema de ferramentas de tradução que avaliamos (UnityPy, pylocres, unrpyc) também é Python, o que mantém aberta a evolução para outras engines.

## Decisão

Núcleo em **Python 3.12+**, **sem dependências de terceiros** por enquanto. Qualquer dependência nova exige ADR.

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| C# / .NET | Não instalado no ambiente do Claude; sem ganho para o formato atual. |
| Node/TypeScript | Sem biblioteca relevante para os formatos em jogo; código existente é Python. |
| Rust | Custo de desenvolvimento maior sem necessidade de desempenho hoje. |

## Consequências

### Positivas
- Reaproveita código já validado (ida-e-volta do `.bra` byte-idêntico).
- Fácil de rodar na máquina do dono, sem instalação adicional.

### Negativas / trade-offs aceitos
- Desempenho menor em corpora gigantes (hoje irrelevante: ~20 mil strings).

## Revisitar quando

Se o parsing de NIF/atlas da fonte exigir uma biblioteca madura em outra linguagem, ou se surgir gargalo medido de desempenho.

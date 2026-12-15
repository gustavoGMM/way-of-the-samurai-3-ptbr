# Stack

| Item | Escolha | Observação |
|---|---|---|
| Linguagem do núcleo | **Python** | Ver ADR-001. A máquina do dono tem Python 3.12 (visto pelo `__pycache__` `cpython-312`); o sandbox do Claude tem 3.13. Escrever código compatível com **3.12+**. |
| Dependências Python | **Nenhuma** além da biblioteca padrão por enquanto | Qualquer adição exige ADR. |
| Testes | `unittest` ou `pytest` (a decidir na primeira spec de testes) | Fixtures **sintéticas**, nunca conteúdo do jogo. |
| Controle de versão | git, repositório **privado** `gustavoGMM/way-of-the-samurai-3-ptbr` | Branch `main`. |
| IA | Claude Code na sessão (lote → arquivo) primeiro; API depois, se fizer sentido | Ver ADR-003 (a escrever). |
| Ferramentas externas candidatas | NifSkope/niflib/pyffi para NIF (a avaliar) | **Não** adotadas ainda. Registrar em `docs/research/prior-art.md` antes. |

## Ambiente

- Máquina do dono: Windows x64; jogo em `F:\SteamLibrary\...`; acesso do Claude à pasta do jogo é **somente leitura** (concedido por sessão).
- Sandbox do Claude (nuvem, Linux): usado para análise em **cópias**. Não persiste entre sessões de forma garantida.

## Versões

Atualize com versões exatas ao adotar qualquer ferramenta.

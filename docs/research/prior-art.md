# Registro de prior art (quem já resolveu)

Consulte **antes** de propor qualquer ferramenta ou implementação. Adicione uma linha por ferramenta avaliada, com data. Detalhes da descoberta inicial em [`00-descoberta.md`](00-descoberta.md).

Legenda: ✔ verificado diretamente · ◐ visto em listagem/busca de terceiros · ✖ não verificado.

## Específico para este jogo (Way of the Samurai 3)

| Data | Ferramenta | Resolve | Licença / manutenção | Veredito |
|---|---|---|---|---|
| 2026-12-14 | Scripts já existentes na pasta do jogo (`wos3_bra.py`, `wos3_sx.py`, `aplicar.py`) | Ler/reempacotar `.bra`; extrair/reinserir texto de `.sx` | Autoria e licença ✖ (não informadas). Adoção autorizada pelo dono. | **Reutilizar** como base; ida-e-volta do `.bra` byte-idêntica ✔; 371/403 `.sx` ✔. Ver `src/wos3_adotado/README.md`. |
| 2026-12-14 | Ferramentas comunitárias de extração de texto do jogo | — | Não encontrei nas buscas (✖) | Construir o que faltar. |
| 2026-12-14 | Tradução pt-BR existente | — | Não encontrei (✖) | — |
| a avaliar | NifSkope / niflib / pyffi (formato NIF Gamebryo 20.3.0.9) | Ler/editar o atlas da fonte | ✖ | **Avaliar antes** de escrever parser próprio do `NiPixelData`. |

## Genérico (da descoberta inicial; ver relatório para detalhes)

| Ferramenta | Uso potencial | Veredito |
|---|---|---|
| UnityPy, XUnity.AutoTranslator | Jogos Unity | Reutilizar se um jogo Unity entrar |
| pylocres, UnrealLocres | Unreal `.locres` | Reutilizar se um jogo Unreal entrar |
| unrpyc, sistema nativo do Ren'Py | Ren'Py | Idem |
| rvpacker-txt-rs-lib | RPG Maker | Idem |
| GDRE Tools | Godot | Idem |
| GalTransl (conceitos: dicionário por personagem, cache, retomada) | Contexto/IA | Copiar conceitos, não adotar |
| Máscara de placeholders `[[LOCK_N]]` | Proteção de variáveis | Adotar a técnica (código próprio) |

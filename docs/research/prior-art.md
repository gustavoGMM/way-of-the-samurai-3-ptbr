# Registro de prior art (quem já resolveu)

Consulte **antes** de propor qualquer ferramenta ou implementação. Adicione uma linha por ferramenta avaliada, com data. Detalhes da descoberta inicial em [`00-descoberta.md`](00-descoberta.md).

Legenda: ✔ verificado diretamente · ◐ visto em listagem/busca de terceiros · ✖ não verificado.

## Específico para este jogo (Way of the Samurai 3)

| Data | Ferramenta | Resolve | Licença / manutenção | Veredito |
|---|---|---|---|---|
| 2026-12-14 | Scripts já existentes na pasta do jogo (`wos3_bra.py`, `wos3_sx.py`, `aplicar.py`) | Ler/reempacotar `.bra`; extrair/reinserir texto de `.sx` | Autoria e licença ✖ (não informadas). Adoção autorizada pelo dono. | **Reutilizar** como base; ida-e-volta do `.bra` byte-idêntica ✔; 371/403 `.sx` ✔. Ver `src/wos3_adotado/README.md`. |
| 2026-12-14 | Ferramentas comunitárias de extração de texto do jogo | — | Não encontrei nas buscas (✖) | Construir o que faltar. |
| 2026-12-14 | Tradução pt-BR existente | — | Não encontrei (✖) | — |
| 2026-12-14 | **PyFFI 2.2.3** (niftools; lê/grava NIF, tem `NiPixelData.save_as_dds`) | Ler/editar `NiPixelData` | BSD-3; última versão 2019-01 ✔ (PyPI). **Testado numa cópia do `FontTexture.nif`, em venv descartável:** não importa no Python 3.12+ (precisa de `distutils`) nem após um shim (`time.clock` foi removido no 3.8) ✔ | **Descartado** como dependência (abandonado, quebrado). Serve só de referência do formato. |
| 2026-12-14 | **NifSkope** (niftools; 1.1.3 e 2.0 dev) | Visualizar/exportar `NiPixelData` (GUI, Windows) | Ativo ◐. Não testado: é binário baixado, exigiria ADR com versão e hash, e não resolve a escrita automatizada | **Opcional, só como conferência visual** do atlas, se o dono quiser. Não é dependência do pipeline. |
| 2026-12-14 | **niflib** (C++, niftools) · **nifly / PyNifly** (C++/DLL, foco Skyrim/Fallout) · **NiflySharp** (C#) | Ler/gravar NIF | niflib parado desde ~2012 ◐; nifly/NiflySharp ativos, mas voltados para os formatos Bethesda ◐ | **Não adotar:** exigem compilar ou carregar DLL (supply chain) e são voltados a Bethesda; um arquivo de textura com 1 bloco não justifica. |
| 2026-12-14 | **`nif.xml`** (descrição do formato, niftools, BSD) | Especifica o layout do `NiPixelData`/`NiSourceTexture` | ◐ | **Usar como referência** para um parser mínimo próprio (só os blocos de textura), em stdlib. Veredito: construir pouco. |
| 2026-12-14 | Modding de Gamebryo em outros jogos (ex.: Wizard101, fórum Nexus) | — | ◐ Relato de que o NifSkope abre texturas `.nif` com 0 blocos `NiPixelData` em jogos de Gamebryo mais novos | Risco: o formato do WotS3 pode divergir do `nif.xml`. Confirmar nos bytes reais. |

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

## Falas de NPC em `Transition\*.l` (2026-12-14)
Busca web por ferramentas/documentação do formato `.l` de scripts de IA do WotS3 (Acquire/Gamebryo): **nada encontrado**. Formato decifrado do zero (ver `.claude/specs/falas-transition-wos3.md`); só biblioteca padrão.

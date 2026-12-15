# Recon (G0 + G1 + início do G2) — Way of the Samurai 3

> Data: 2026-12-14 · Steam AppID 427510 · Acquire / Spike Chunsoft · Destino sugerido: `games/wos3/profile.md`
> Tudo feito **somente leitura** sobre a pasta do jogo. Testes rodaram em **cópia** (`US.bra`), no sandbox. Nenhum arquivo do jogo foi alterado.
> SHA-256 do `US.bra` analisado: `834dfccf819dbf5cba771987c391e80fdbb1cd4911f72531fcdca32163d5f300`

## 1. Elegibilidade (G0)

| Critério | Resultado |
|---|---|
| pt-BR na Steam | Não. Idiomas: EN e JA (interface/áudio/legendas), FR e DE (interface/legendas). |
| Engine | Proprietária da Acquire. Sem adaptador pronto e sem ferramenta comunitária encontrada nas buscas. |
| Criptografia | Nenhuma aparente nos `.bra` (blocos deflate). |
| Idioma-fonte | Inglês (`US.bra`). |
| Existe tradução pt-BR? | Não encontrei. |

## 2. Estrutura da pasta

- `US.bra` (341 MB, inglês), `JP.bra`, `EU.bra`, `GL.bra`, `Common.bra`, `Character.bra`, `Sound.bra`, `WayOfTheSamurai3.exe`.
- Arquivos que **não** são do jogo, encontrados na pasta (autoria não informada; adoção autorizada pelo dono) e adotados como ponto de partida: `wos3_bra.py` (leitor/gravador de `.bra`), `wos3_sx.py` (parser de scripts `.sx`), `aplicar.py`, `traducao_falas.csv` (3 linhas de teste), `US.bra.original` (backup).
- Estado do `US.bra`: mesma data dos demais arquivos do jogo e mesmo tamanho do `.original`; indícios de intacto (confirmar por hash do `.original`, ainda não feito).

## 3. Resultados dos testes (na cópia)

| Teste | Resultado |
|---|---|
| Contêiner `.bra` reempacotado **sem alterações** | **Byte-idêntico ao original** (mesmo SHA-256). 5.474 arquivos. |
| Conteúdo do `US.bra` | 4.251 `.ogg`, 795 `.l`, 403 `.sx` (scripts), 25 `.nif`. |
| Scripts `.sx`: parse + rebuild sem mudanças | **371 de 403 idênticos**. **32 falham** por instruções desconhecidas: `0x33` (27 scripts) e `0x53` (5). 27 dos 32 estão em `scenario/` (provavelmente história). |

## 4. Onde está o texto

**Scripts `.sx`** (371 legíveis): 20.611 strings não vazias.

| Função | Strings | Observação |
|---|---|---|
| `SetTelopTable` | 15.991 (~413 mil caracteres) | Texto principal exibido (inglês). Coberto pelo extrator atual. |
| `SetTalkSelect` | 498 | Opções de fala. Coberto. |
| `SetSelif` | 1.445 | **Em japonês.** Não sei se aparece na versão US. Precisa teste in-game. |
| `InfoPlate` | 162 | Avisos na tela ("Você recebeu X Yen"). **Não coberto** hoje. |
| `print` | 959 | Aparenta depuração. Excluir. |
| demais | — | Nomes de arquivos/cenas/objetos; não traduzir. |

Cobertura do extrator atual: **16.489 de 20.611 (80%)**, mais o que os 32 scripts não lidos contiverem.

**Tabelas de texto fora dos scripts** (arquivos `.l`, UTF-16, ainda **sem extrator**): `GameText.l` (178 KB), `SkillName.l`, `Bladename.l`, `AccessroyText.l`, `ItemName.l`, `NPCNameData.l`, `NameInput.l` (layout do teclado de nomes). Contagens de trechos legíveis (heurística, subestima): GameText ~2.125; SkillName ~1.117; Weapon ~365; NPCName ~272; Accessory ~255; ItemName ~140.

**UI (`US\UI\*.nif`)**: sem texto UTF-16; provavelmente texto embutido em imagens (não verificado). Fora de escopo por enquanto.

## 5. Bloqueio principal: a fonte não tem os acentos do pt-BR

`US\Font\FontDatabase.l` tem 6.906 glifos (137 latinos e 6.661 de kana/kanji; a faixa vai de U+0020 a U+FFE5).

- **Presentes:** à â ä é è ê ë î ï ô ö ù û ü ç (e as maiúsculas francesas/alemãs testadas).
- **Ausentes:** **á ã í ó õ ú**, ì ò ñ e as maiúsculas Á Ã Í Ó Õ Ú Ò Ñ.
- Pontuação ausente: ¿ ¡ « » — – º ª €. Presentes: aspas curvas, reticências, °.
- A fonte é um atlas: `FontTexture.nif`, Gamebryo File Format 20.3.0.9, textura `NiSourceTexture`/`NiPixelData` (pixels embutidos, sem cabeçalho DDS), 7,5 MB descomprimido.
- Cada registro da `FontDatabase.l` tem 8 bytes: código u16 + 3 campos u16 (significado ainda não decifrado).

**Opções:**
- **A (preferida):** desenhar os glifos faltantes no atlas, reaproveitando células de kanji sem uso no inglês, e adicionar os registros em `FontDatabase.l`. Exige decifrar o `NiPixelData` e o registro de glifo. Risco médio.
- **B (plano de contingência):** substituir por glifos existentes parecidos (ex.: ã→ä). Legibilidade pior; só se A falhar.
- Descartada: escrever sem acentos.

## 6. Pendências e riscos desta engine

1. Decifrar as instruções `0x33` e `0x53` para cobrir os 32 scripts.
2. Definir se `SetSelif` (japonês) aparece na versão US.
3. Escrever extratores das tabelas `.l`.
4. Resolver a fonte (opção A).
5. O CSV atual usa o **texto original como chave**: colide em frases repetidas e não tem contexto. Vamos migrar para IDs (arquivo + posição + função) e guardar falante/cena quando extraível.
6. O Steam ("verificar integridade") ou uma atualização do jogo restaura o `US.bra`. O fluxo de reaplicação precisa ser um passo de um comando.
7. A substituição do `US.bra` exige o jogo em inglês; o idioma de partida é inglês.

## 7. Próximos passos (sem instalar nada no jogo)

1. Hash de `US.bra.original` vs. `US.bra` para confirmar que o backup é fiel.
2. Decifrar `0x33`/`0x53`.
3. Extrator das tabelas `.l`.
4. Investigação do atlas da fonte (opção A) em cópia.
5. Spike de tradução de ~100 linhas com glossário mínimo, com a fonte resolvida, e teste in-game.

## Fontes

- Idiomas na Steam: https://steamdb.info/app/427510/ufs · Spike Chunsoft/Acquire: https://help.steampowered.com/el/wizard/HelpWithGameTechnicalIssue?appid=427510
- Japonês oficial em junho de 2025 e origem PS3/X360: https://automaton-media.com/articles/newsjp/way-of-the-samurai-20250627-346408/

## 8. Fonte: formato decifrado (2026-12-14, em cópia, somente leitura)

Verificado nos bytes reais (✔), sem alterar nada.

**`FontTexture.nif`** (Gamebryo 20.3.0.9, 2 blocos: `NiSourceTexture` de 36 bytes + `NiPixelData`):
- Pixel format = 5 (**DXT3**), 1 mipmap, **1024 × 7380**, `num_pixels` = 7.557.120 = 1 byte/pixel ✔. Os dados começam no offset 252 e vão até 7.557.372; sobram 8 bytes de rodapé do NIF.
- Os glifos ficam só no **canal alfa** (alfa explícito de 4 bits do DXT3). Dos blocos de cor, 410.139 são o mesmo bloco branco; os 971 tipos diferentes são raros. Editar o alfa é, portanto, **sem perda**, e não precisa de compressor DXT.
- O layout do `NiPixelData` bate com o `nif.xml` (canais `COMPRESSED` + 3 `EMPTY`).

**`FontDatabase.l`** (55.280 bytes):
- Cabeçalho de 8 bytes: `u16` **nº de registros = 6909** (0x1AFD), `u16` 0x0120 (288, significado ainda desconhecido), `u32` 1.
- Registro de 8 bytes: `u16 código, u16 x, u16 y, u16 largura`. Confirmado: cada `x` = `x` anterior + largura anterior.
- Atlas em **205 linhas de 36 px** (y = 2 + 36·k); a célula do glifo tem 34 px de altura. Os registros **não** estão ordenados por código e há 3 códigos duplicados.
- Latim ASCII: fonte **sans condensada**, em duas linhas (y=2 e 38). Capitais ocupam as linhas 2–27 da célula; minúsculas começam na linha 8; sobram ~6 linhas embaixo.
- Os acentuados que já existem (À É Ç Œ à é ç œ…) estão na linha y=7310 e `ä ö ü „ ß` na última (y=7346) e são em **estilo serifado**, diferente do ASCII. Ou seja, mesmo hoje o texto francês/alemão tem estilos misturados.
- **Espaço livre:** a última linha (y=7346, altura 34 = fim exato do atlas) usa só até x=57; sobram ~967 px de largura, o bastante para ~60 glifos novos. **Não precisa reaproveitar células de kanji.**
- Ainda desconhecido: o que significa o campo 0x0120; se o jogo exige a lista ordenada ou o contador exato; se `FontDatabase.l` de outro `.bra` (JP/EU/GL/Common) é a que o jogo usa de fato.

**Protótipo de composição (descartável, fora do git):** acento = `´`/`~`/`¨` da própria fonte posicionado sobre a letra-base sans; nas maiúsculas, a letra é comprimida na vertical (~20%) para caber o acento. O resultado foi legível em "Não é você, João! Áó Ãõ ÍÚÓ Ação" ✔ (conferência visual; falta o teste in-game).

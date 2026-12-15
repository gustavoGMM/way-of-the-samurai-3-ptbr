# Diário de resolução — WotS3 pt-BR

Registro vivo de **como cada problema foi resolvido** (e por quê). Regra: ao fim de toda mudança ou instalação, acrescentar uma entrada aqui e atualizar o "Estado atual" do `CLAUDE.md`. Sem conteúdo do jogo (sem textos extraídos, só descrições e comandos).

Formato: **Sintoma → Causa → Solução → Onde está o código → Estado.**

---

## Como reconstruir e instalar (receita atual)

1. `tools/corrige_termos.py` sobre `falas_mt_final3.tsv` e `sx_pt6.csv`; aplicar `manual9.json` / `manual_sx.json` por chave EN.
2. `tools/requebra_px.py FONTDB IN OUT 500 [--sx]` → `falas_mt_final6.tsv` e `sx_pt9.csv`.
3. `tools/build_fonte.py --us-bra US.bra.original --saida games/wos3/build --csv sx_pt9.csv --gametext … --itens … --armas … --acessorios … --npcnomes … --trabalhos … --nifs <UI nifs> --falas falas_mt_final6.tsv` (`--espaco 10` é o padrão).
4. Conferir que o sha de saída mudou (erro de build aparece em stderr; filtro de grep pode esconder).
5. Instalar: copiar para `/mnt/user-data/outputs/US.bra`, aguardar ~20 s, `device_stage_files` do arquivo atual (pega `mtimeMs`), `device_commit_files` com `expectedMtimeMs`, re-stage e `sha256sum` para verificar.
6. O `.exe` fica travado com o jogo aberto: instalar só com o jogo fechado.
7. **Nunca** rodar `aplicar.py` (sobrescreve a fonte e os menus). Backups `.original` ficam na pasta do jogo.

---

## Entradas

### 2026-12-15 — Espaços largos nas caixas de diálogo
- **Sintoma:** prints com buracos grandes entre palavras ("Claro.  Não,  obrigado."); quebras de linha ainda "ruins" mesmo após limitar linhas.
- **Causa:** a fonte é condensada e o espaço (código 0x20) tinha 18 px no atlas, largo demais para o pt-BR; só reescrever o texto não resolvia.
- **Solução:** reduzir a largura do registro do espaço no `FontDatabase.l` de 18 para 10 (`build_fonte.py --espaco`, padrão 10, 0 = não altera). Vale para todo o texto.
- **Estado:** instalado (US.bra sha `cff06a34…2bae`); aguardando print do dono. Se ficar apertado, ajustar o parâmetro (ex.: 12–14).

### 2026-12-15 — Linhas a mais pioravam as caixas
- **Sintoma:** caixas com 4 linhas, última palavra solta ("a juventude.").
- **Solução:** `requebra_px.py` limita linhas (K=2 se o EN tinha 1 linha, senão 3; 4 só em listas), largura ≤500 px do atlas, separador preservado (`\n` real vs `~n` nas cenas); ~27 falas longas reescritas à mão (`manual9.json`, `manual_sx.json`).
- **Estado:** instalado (sha `2d33702f…fc26`), depois superado pelo ajuste de espaço acima.

### 2026-12-15 — Crash ao pular a intro ("Runtime Error")
- **Causa:** `wos3_sx.build` não atualizava o campo de cabeçalho em +8 (tamanho do código sem 0–3 bytes de preenchimento) em ~75% dos `.sx`; scripts que encolhiam faziam a VM ler além do fim (AV em VA 0x55daf3).
- **Diagnóstico:** instalar US.bra com `.sx` originais → sem crash.
- **Solução:** `+8 = code − folga original; +12 = code` (`src/wos3_adotado/wos3_sx.py`). Round-trip dos 403 scripts verificado.
- **Estado:** corrigido e confirmado pelo dono.

### 2026-12-15 — Teclado de nomes travando
- **Causa:** AV em VA 0x470bb0 (página do teclado não carregada; só 2 páginas no teclado EN).
- **Solução:** patch no exe (`tools/patch_exe.py`): salto em VA 0x47119b para caverna em 0x859490 que zera owner+0x48..0x908.
- **Estado:** em uso; troca de nome confirmada pelo dono.

### 2026-12-15 — "OpenMouse() failed"
- **Causa:** instância antiga do jogo travada (EXCEPTION_BREAKPOINT 0x76f145), não é a tradução.
- **Solução:** encerrar `WayOfTheSamurai3.exe` no Gerenciador de Tarefas (aba Detalhes) / Steam PARAR / reiniciar.

### Anteriores (resumo)
- Fonte: 26 glifos pt-BR acrescentados (`src/wos3_fonte/`, `tools/build_fonte.py`).
- Menus/itens/armas/acessórios/trabalhos: tabelas `.l` traduzidas (`src/wos3_texto/tabelas.py`).
- Falas de NPC: blobs `Transition\*.l` (formato decifrado, `src/wos3_ai/blob.py`), tradução por texto, MT offline (ADR-004).
- Falas de cena: scripts `.sx` (`wos3_sx`), CSV chaveado por texto EN.
- Texturas de UI e rótulos do mapa: `tools/build_ui_texturas.py`, `tools/build_mapa_rotulos.py` (ADR-005).
- Strings do `.exe`: `tools/patch_exe.py` (backup `.original`).
- Correções de termos da MT: `tools/corrige_termos.py`.

---

## Pendências abertas
1. Instalar exe novo (sha `a3b07d83…67cd`) com o jogo fechado: "Controller %d", "Lead Programmer", aviso de remapear, "Date"→"Data".
2. Rótulo "Tempo de Jogo" da tela Salvar estoura a caixa (origem não achada; provavelmente textura).
3. Confirmação in-game do dono: espaço 10, quebras, teclado de nomes, mapa.
4. Opcional: TitleUI_3, revisão de qualidade da MT, glossário (G3), IDs estáveis (ADR-002), testes das ferramentas novas, hooks.

### 2026-12-15 (tarde) — Falas ainda "quebradas" com espaço 10
- **Sintoma:** prints com falas de 3 linhas: a caixa mostra ~2 linhas nítidas e esmaece as outras (seta para rolar). Busca na web: ninguém documentou solução para esta engine/jogo (só traduções de outros jogos).
- **Solução:** `requebra_px.py` agora prefere 2 linhas (kmin ≤ 2) e usa espaço 10 na medição (`ESPACO`); 3 linhas só se não couber em 2 com ≤500 px. Falas com 3 linhas: 1835 → 779. Gerados `falas_mt_final7.tsv` e `sx_pt10.csv` (atuais).
- **Estado:** instalado (US.bra sha `f5fab321…1418`); aguardando print do dono. Próximo passo se ainda ruim: reescrever à mão as ~779 de 3 linhas por tamanho, ou investigar largura máxima do wrap no motor.

### 2026-12-15 (tarde) — Esmaecimento das linhas é comportamento nativo
- **Evidência:** print do dono de Way of the Samurai 4 (original em inglês): caixa de 3 linhas com as duas de cima esmaecidas e só a última nítida, igual ao nosso jogo. Logo o esmaecimento/rolagem é do motor, não defeito da tradução.
- **Consequência:** falas de 3 linhas são aceitáveis; a preferência por 2 linhas (build f5fab321) é só estética. Não perseguir esse "problema" de novo; focar em overflow real (texto passando da caixa) e textos sem tradução.
- (Engano meu, corrigido: achei que o print era do WotS3 com fala sem traduzir; a fala não existe no US.bra do WotS3.)

### 2026-12-15 — Confirmação in-game (espaço 10 + 2 linhas)
- Dono confirmou por print que a fala da velha ("Claro que não, minha jovem. / Os jovens não entendem a juventude. / Você é realmente um ancião.") ficou perfeita. Linhas esmaecidas na caixa são efeito nativo da engine (print do original EN do WotS4 mostra o mesmo), não defeito.
- **Estado:** US.bra `f5fab321…1418` aprovado. Pendente: outras falas ruins que o dono mandar, exe novo, "Tempo de Jogo".

### 2026-12-15 — Regra "uma frase por linha" (3 prints do dono)
- **Sintoma:** (a) "Sure.\nNo thanks." virou "Claro. Não, obrigado." numa linha só (opções de resposta devem ficar uma embaixo da outra); (b) "Este é o trabalho perfeito / para mim! Isso é nojento!" — frase invadindo a linha da outra; (c) referência boa: "Claro que não, minha jovem. / Os jovens não entendem a juventude. / Você é realmente um ancião." (uma frase por linha).
- **Causa:** `requebra_px` só preservava listas com ≥3 linhas e remontava o resto por DP ignorando limites de frase.
- **Solução:** `quebra()` agora (1) preserva listas de ≥2 linhas terminadas em pontuação; (2) divide em frases (`frases()`, com abreviações Sr./Dr.…) e, com 2–3 frases cabendo ≤ lim+20 px cada, põe uma por linha (se o EN tinha ≥2 linhas, ou se o total > 0,5·lim); (3) senão cai no DP anterior. Saída: `falas_mt_final8.tsv`, `sx_pt11.csv` (atuais).
- **Estado:** instalado (US.bra sha `985a2682…e6fe`); aguardando print do dono.

### 2026-12-15 (fim da tarde) — Fechamento das pendências
- **Exe novo instalado** (sha `a3b07d83…67cd`; jogo fechado): "Controle %d", "Líder de Prog.", aviso de remapear teclas, "Date"→"Data". Backup `.original` mantido.
- **"Tempo de Jogo" da tela Salvar:** a única origem no US.bra é GameText id 1232 "Tempo Total de Jogo" (a textura não existe; o rótulo estourava a caixa). Encurtado para "Tempo Total" em `gametext_pt_final.tsv`.
- **Restos de inglês/erros da MT:** `corrige_termos.py` ganhou Pulling/Pushing/Targets/Kicking/Parrying/Fighting/Switching Targets/Skills*/Apologizing e "Pare se for embora!"→"Pare com isso!" (era "Knock it off!"). Auditoria de falas por palavras inglesas: só falsos positivos além desses.
- **Estado:** US.bra instalado sha `808193897d36…b3db` (falas_mt_final9.tsv, sx_pt12.csv). Aguardando confirmação in-game do dono.
- **Pendente (opcional):** palavras de fundo do título (TitleUI_3), revisão de qualidade geral da MT (estilo/glossário G3), IDs estáveis (ADR-002), testes das ferramentas novas, hooks.

## 2026-12-15 — Instalador BETA 1.0 (WAY_OF_THE_SAMURAI_3_BETA_INSTALLER.exe)
- **Pedido:** instalador único para quem tem o jogo na Steam aplicar todas as melhorias.
- **Solução:** ADR-006 (Go stdlib, UI HTML local em 127.0.0.1 aberta no navegador). Patch por delta (tools/gera_patch.py, 3,2 MB bz2) embutido; só diferenças, sem arquivos completos do jogo. Backups `.original`, manifesto `ptbr_manifesto.json`, rollback, restauração. Código: tools/instalador/, doc: docs/instalador-tecnico.md.
- **Testes executados:** Linux (cópias dos originais): instalar, reinstalar, restaurar, recusa com arquivo adulterado sem backup, pasta errada; US.bra/GL.bra sem nenhuma entrada diferente da build do dono. Windows real (pasta `F:\Coisa do Claudin\teste_jogo`): exe abre, detecta o jogo real na Steam, INSTALAR, Restaurar originais, REINSTALAR; US.bra descomprimido idêntico (0 de 5474 entradas diferentes), exe = a3b07d83…, save_teste.dat intacto.
- **NÃO testado:** abrir o jogo com a instalação do instalador; jogo aberto travando o exe; SmartScreen (exe sem assinatura); máquina sem o jogo.
- **Xbox:** nenhum layout/ícone Xbox foi desenvolvido neste projeto (ícones são nativos do jogo); nada incluído.
- **Estado:** instalador em `F:\Coisa do Claudin\Instalador_BETA_1.0\`. Jogo real do dono não foi tocado nesta etapa.

## 2026-12-15 — Instalador validado pelo dono em instalação limpa
- O dono fez backup da pasta modificada, desinstalou o jogo, baixou de novo pela Steam (versão virgem) e rodou o instalador BETA 1.0: "funciona top" (relato do dono).
- Passa a estar testado: instalação limpa real no PC do dono. Seguem não verificados por mim: jogo com jogo aberto (exe travado), outras máquinas, SmartScreen.

## 2026-12-15 — Aprendizados e prompt de novo projeto
- Criado `docs/aprendizados-e-prompt-novo-projeto.md` (método, armadilhas, decisões do instalador, regras do dono, prompt inicial para outro jogo). Análise de 60 fps: só pesquisa na comunidade (jogo travado em 30 fps, combate quebra); nada implementado.

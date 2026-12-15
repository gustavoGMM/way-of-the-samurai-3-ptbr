# Descoberta — Ecossistema de tradução de jogos para pt-BR

> Data: 2026-12-14 · Fase: pesquisa, análise e planejamento (nenhum código de produção, nenhum arquivo de jogo tocado)
> Destino sugerido no repositório: `docs/research/00-descoberta.md`

**Legenda de confiança** usada nas tabelas: ✔ verificado diretamente (arquivo lido, registro de pacotes consultado) · ◐ visto em resultado de busca/listagem de terceiros · ✖ não consegui verificar.

---

## 0. Resumo executivo

1. **Quase tudo que é difícil já existe.** Extração e reconstrução por engine são problemas resolvidos por ferramentas maduras (UnityPy, pylocres/UnrealLocres, unrpyc, rvpacker, GDRE Tools, XUnity.AutoTranslator). Não vale reescrever nenhuma.
2. **O que não encontrei pronto** (nas minhas buscas) é a camada do meio, independente de engine: corpus normalizado → contexto narrativo + glossário + memória de tradução → validação determinística de placeholders → patch reversível com manifesto de integridade → atualização quando o jogo recebe patch. **É isso que vale construir.**
3. **Recomendação central:** o projeto é um *orquestrador fino* sobre ferramentas existentes. O Claude entra como tradutor/revisor dentro de um pipeline em que tudo que pode ser determinístico (máscara de placeholders, validação, build, restauração) é código comum, não LLM.
4. **O SDD Starter serve como espinha dorsal**, com uma adaptação importante: o workflow dele cobre o *desenvolvimento do toolkit*. Precisamos de um **segundo workflow, por jogo** (recon → extração → terminologia → tradução → QA → build → validação in-game → instalação), com critérios de saída próprios.
5. **Primeiro piloto sugerido:** um jogo pequeno em **Ren'Py** ou **RPG Maker MV/MZ** (formatos de texto, camada de tradução nativa/não destrutiva, menor risco técnico) para validar o fluxo; Unity (via XUnity) como segunda engine. Não tenho dados suficientes para nomear um título — ver §10.

---

## 1. Etapa 1 — Ambiente

| Item | Achado |
|---|---|
| Onde esta sessão roda | Sandbox Linux na nuvem (git 2.43, Node 22, Python 3.13, Rust/cargo 1.97, gh, jq, ffmpeg; **sem** .NET). Diretório de trabalho vazio (só dotfiles). |
| Sua máquina | Windows x64, app desktop do Claude conectado, **nenhuma pasta conectada**. Não consigo ver o que você tem instalado (Python, .NET, Steam). |
| Steam / jogos | Não inspecionados. Exigem autorização de acesso à pasta (ver §10 e §11). |
| Alterações feitas | Nenhuma no seu ambiente. Clonei o SDD Starter só para leitura em diretório temporário isolado. |

**Consequência:** o trabalho real (extrair, rodar o jogo, instalar) acontece na sua máquina Windows com Claude Code local. Ferramentas candidatas são multiplataforma ou têm binários Windows, então não há bloqueio — mas a stack final deve ser decidida sabendo o que você tem instalado.

---

## 2. Etapa 2 — Análise do SDD Starter

Repositório clonado e lido por inteiro (452 KB, licença MIT, último commit 2026-09-08 ✔). Conteúdo: `CLAUDE.md`, 1 skill, 5 comandos, 9 agentes, 6 checklists, 3 templates (spec, ADR, PR), 4 documentos de contexto, 1 workflow, 1 prompt de adoção. Nenhum hook nem `settings.json`. Não vi instruções suspeitas embutidas nos arquivos.

### Metodologia

"Nenhuma implementação sem spec aprovada." Fluxo: *Idea → Specification → Architecture Review → Task Breakdown → Implementation → Testing → Performance Review → Security Review → Ship*. Cada comando para na fase e **não avança sozinho** (`/spec` para antes de `/plan`; `/plan` para antes de `/implement`; `/ship` nunca faz merge e pede confirmação antes de push). A spec é o que carrega intenção entre sessões sem memória. "Bypass zero": nem mudança pequena pula a spec (pode ser curta).

### Controle de contexto e qualidade

- `CLAUDE.md` é o ponto de entrada e **referencia sem duplicar**.
- `context/` = documentação viva (produto, arquitetura, stack) lida antes de qualquer decisão estrutural; `troubleshooting.md` registra erros não óbvios já resolvidos.
- Agentes revisores têm escopo de leitura restrito; o `security-reviewer` **não tem permissão de escrita** de propósito.
- Specs em andamento ficam em `.claude/specs/<slug>/` e migram para `docs/specs/` no ship (nunca editadas depois). ADRs em `docs/decisions/`, com seção "Alternativas consideradas" — encaixa direto no seu princípio de "procurar quem já resolveu".
- Gate "Pronta para Architecture Review?" no fim do template de spec.

### Manter / adaptar / descartar

| Peça | Decisão | Motivo |
|---|---|---|
| `CLAUDE.md` como entrada única | **Manter** | Exatamente o que você pediu (contexto para sessões futuras). |
| `context/{product,architecture,tech-stack,troubleshooting}` | **Manter** | `troubleshooting` será valioso: cada engine terá manias que não queremos redescobrir. |
| Fases nomeadas, saída objetiva, bypass zero | **Manter** | Disciplina central. |
| Template de spec | **Adaptar** | Acrescentar seção obrigatória **"Prior art — quem já resolveu"** (ferramentas avaliadas, veredito reutilizar/integrar/construir). Torna o seu princípio nº 1 um gate, não só uma intenção. |
| Template de ADR | **Manter** | Já tem "alternativas consideradas". |
| Agentes `software-architect`, `code-reviewer`, `test-engineer`, `documentation-engineer` | **Manter** (ajustar stack) | Úteis em qualquer projeto de código. |
| `security-reviewer` | **Adaptar** | Trocar OWASP-web por: integridade de arquivos, execução de código não confiável, prompt injection, supply chain de binários baixados. |
| `backend-engineer`, `database-architect`, `devops-engineer`, `performance-reviewer` | **Descartar** | Não há backend, banco nem deploy. Performance só se corpora grandes virarem gargalo. |
| Checklists deploy/release/PR | **Adaptar/enxugar** | Manter PR e code-review; trocar deploy por "checklist de instalação de patch". |
| Hooks | **Acrescentar (decisão sua)** | O starter deliberadamente não traz hooks. Para este projeto, "nunca modificar o original" é melhor garantido por hook do que por texto (ver §6). |
| `prompts/adoption-audit.md` | **Descartar** | É para projetos existentes; o seu é novo. |

### Melhorias / defeitos encontrados no starter (para você decidir se vale reportar)

- O workflow cita comandos `/performance-review` e `/security-review` que **não existem** em `commands/` ✔.
- O workflow tem um comentário dizendo que o checklist de performance "não está incluído", mas o arquivo **existe** ✔.
- `CLAUDE.md` referencia `docs/specs/` e `docs/decisions/`, que só passam a existir no primeiro ship.
- Falta um lugar para "prior art"/pesquisa prévia (corrigido na adaptação acima).

Nada disso impede o uso. Não alterei o repositório original.

### Duas camadas de workflow (principal adaptação)

**A) SDD do toolkit** (como o starter, com fase de pesquisa): Idea → **Prior-art** → Spec → Architecture Review → Plan → Implement → Test → Security Review → Ship.

**B) Pipeline por jogo**, com critério de saída em cada etapa:

| Etapa | Saída objetiva |
|---|---|
| G0 Elegibilidade | Engine identificada; sem DRM/criptografia a contornar; jogo single-player; idioma-fonte conhecido; pt-BR ausente (conferir na Steam). |
| G1 Recon (somente leitura) | `profile.md`: onde está o texto, formato, empacotamento, fontes, versão/build. |
| G2 Extração | Corpus gerado **e teste de ida-e-volta**: reinserir o original sem traduzir produz jogo idêntico/equivalente. |
| G3 Terminologia | Glossário, "bíblia de personagens" e guia de estilo pt-BR aprovados por você. |
| G4 Tradução | Todos os lotes traduzidos, no formato de saída validado. |
| G5 QA | Validadores determinísticos sem erros + revisão por LLM com pendências resolvidas. |
| G6 Build | Patch em `build/` com manifesto SHA-256 dos originais afetados. |
| G7 Validação in-game | Checklist de fumaça: abre, menu, diálogo longo, string mais longa, acentos (ã ç é õ) renderizando. |
| G8 Instalação | **Somente com sua aprovação explícita**; backup confirmado; restauração testada. |
| G9 Manutenção | Em patch do jogo: diff do corpus, retraduzir só o alterado. |

---

## 3. Etapa 3 — Soluções existentes

### 3.1 Por engine

**Unity**

| Ferramenta | O que faz | Licença / manutenção | Veredito |
|---|---|---|---|
| **XUnity.AutoTranslator** (bbepis) | Plugin que intercepta texto em tempo de execução (via BepInEx/MelonLoader), com cache, substituição de fonte e arquivos de tradução manuais editáveis | MIT ◐; release v5.6.1 em 2026-04-19 ◐; ~426 issues abertas ◐ | **Reutilizar como camada de entrega** (overlay, não altera assets). Nosso valor: gerar o arquivo de tradução com contexto, em vez de tradução linha a linha ao vivo. |
| **UnityPy** | Biblioteca Python para ler/editar assets (TextAsset, MonoBehaviour, Texture2D) | MIT; v1.25.4, publicada 2026-10-03 ✔ | **Reutilizar** para extração/reinserção estática. |
| **AssetRipper** | Extrai assets/projeto completo | GPL-3.0 ◐ | Usar só como ferramenta externa de inspeção; **não embutir** (GPL). |
| **UABEA / UABEANext** | Editor GUI de bundles; UABEANext ainda em desenvolvimento | MIT ◐ | Inspeção manual no recon. |
| **AssetsTools.NET** | Biblioteca .NET equivalente; usada pelo MelonLoader | MIT; NuGet 3.0.5 ✔(listagem) | Só se precisarmos de .NET. |
| UnityGameTranslator | Mod com LLM via API OpenAI-compatível; traduz o que aparece em jogo | AGPL; beta ◐ | Não adotar; referência. |
| 1000xTRANSLATE (deseven) | Toolset de um jogo específico: UnityPy + LLM, separa strings por capítulo, usa vocabulário e contexto | pequeno (4★), último push 2025-04 ◐ | **Referência de ideia** (capítulos + vocabulário), não dependência. |

*Nota técnica:* XUnity só vê o texto que o jogo exibe; um relato de usuário mostra complementar extraindo arquivos de diálogo/diário dos assets e injetando nas linhas de tradução. Esse híbrido (extração estática + entrega via overlay) é a rota mais promissora para Unity.

**Unreal Engine**

| Ferramenta | O que faz | Licença / manutenção | Veredito |
|---|---|---|---|
| **pylocres** | Lê/escreve `.locres`/`.locmeta`; CSV e PO; todas as versões | MIT; v0.2, 2026-06-17 ✔ | **Reutilizar** (Python, integra direto). |
| **UnrealLocres** (akintos) | CLI C#: export/import CSV/PO, locres até v3, comando `merge` (traz linhas novas) | ◐ | Alternativa/validação cruzada; `merge` é útil p/ atualizações. |
| **UEExtractor** | Extrai texto de paks para CSV (aceita versão do UE e chave AES) | ◐ | Candidato p/ recon; **ver risco de criptografia (§9)**. |
| FModel, retoc, UnrealPak | Inspeção visual; conversão IoStore; empacotamento | ◐ | Recon e empacotamento do patch. |
| LocHub | Plugin de editor UE5.6–5.8 para *desenvolvedores* | BSL 1.1 ◐ | Não serve (exige o projeto do jogo). |

Observação: o manual da Epic descreve `.locres` como binário compilado por idioma ◐. Muitos jogos guardam texto também em DataTables/uassets fora do locres — cada jogo precisa de recon.

**RPG Maker**

| Ferramenta | O que faz | Veredito |
|---|---|---|
| **rvpacker-txt-rs-lib** (Rust) | Extrai texto de XP/VX/VXAce e MV/MZ (.json) para `.txt` e reescreve ◐ | **Reutilizar** (binário/crate). |
| Translator++ | Padrão de fato da comunidade; licença/código-fonte ✖ | Evitar como dependência; útil como comparação. |
| Plugins "não destrutivos" pagos | Carregam CSV de tradução no runtime | Descartar (pago, fechado). |

Jogos empacotados em `.exe` (ex.: Enigma Virtual Box) existem ◐ — pode bloquear a extração.

**Ren'Py**

| Ferramenta | O que faz | Veredito |
|---|---|---|
| **Sistema nativo de tradução** | Pasta `game/tl/<idioma>/` + blocos `translate`; funciona como **overlay** (não reescreve os scripts originais, inferência minha a validar no spike). O idioma precisa estar acessível nas preferências do jogo ou ser forçado ◐. A documentação ressalva que o foco é tradução sancionada pelo autor ◐ | **Base preferencial** para Ren'Py. |
| **unrpyc v2** | Decompila `.rpyc`; Python ≥ 3.9; cobre Ren'Py 8.x até 6.18 ◐ | Reutilizar quando só há `.rpyc`. |
| rpatool / UnRPA | Extraem `.rpa` ◐ | Reutilizar. |
| RenLocalizer, renpy-translator(-gui) | Tradutores automáticos; o GUI cria `.bak` e protege tags/variáveis ◐ | **Referência das regras de proteção**; não adotar. |

**Godot**

| Ferramenta | O que faz | Veredito |
|---|---|---|
| **GDRE Tools (gdsdecomp)** | Extrai/recupera/cria PCK; tem opção de patch de traduções ◐ | Reutilizar. Godot não tem forma nativa de "descompilar" `.translation` binário de volta a CSV ◐, então a recuperação depende dessa ferramenta. |

### 3.2 Camada de IA e contexto

| Projeto | Ideia aproveitável | Veredito |
|---|---|---|
| **GalTransl** (~2k★ ◐) | "Dicionário GPT" por personagem, dicionários pré/pós-tradução, cache, retomada de ponto | **Copiar conceitos**; foco em visual novels japonesas, não adotar. |
| **LinguaGacha** | Glossário gerado automaticamente; muitos formatos ◐ (licença ✖) | Referência. |
| **T-Ragx** (pesquisa) | Contexto precedente + memória de tradução + glossário recuperados (RAG) ◐ | Conceito. |
| Allcorrect — "paradoxo do glossário" | Precisa-se do texto todo para criar o glossário; solução: extrair termos *antes* de traduzir ◐ | Valida nosso passo G3 antes de G4. |
| Máscara de placeholders (`[[LOCK_N]]`) | Substituir variáveis por tokens que o LLM não altera e restaurar depois ◐ | **Adotar a técnica** (código próprio, simples). |
| GameStringer | "18+ provedores", mas 10★ e licença "other" ◐ | Não adotar. |
| Mod de Starfield com Claude/Claude Code como motor | Precedente de uso do Claude como tradutor em ferramenta de mod ◐ | Mostra viabilidade; ver decisão D2 sobre assinatura vs API. |

### 3.3 Fontes e acentuação

TextMeshPro (Unity) usa **cadeia de fallback de fontes**; glifo ausente aparece como quadrado por padrão ✔ (docs Unity). Para pt-BR basta Latin-1 estendido, mas jogos com fonte bitmap ou atlas enxuto podem **não ter ã, ç, é, õ**. XUnity tem substituição de fonte ◐. Isso precisa de teste na fase de recon, não no fim.

### 3.4 Steam: como saber se já existe pt-BR

A Steam documenta pt-BR como idioma de suporte completo (código de API `brazilian`, Web API `pt-BR`) ✔. Que o jogo declare ou não pt-BR na página da loja é verificável por jogo; **não validei o formato de resposta da API de loja** — será parte do spike.

### 3.5 Lacuna real (o que construir)

Nada que eu tenha encontrado combina, para múltiplas engines: corpus normalizado + contexto/glossário/TM + validadores + patch reversível com manifesto + fluxo de atualização. Os projetos achados ou são específicos de uma engine/jogo, ou são GUIs que traduzem linha a linha, ou são imaturos. **Limite desta conclusão:** busca web; não auditei o código-fonte desses projetos, e não consegui consultar a API do GitHub (acesso não habilitado nesta sessão) para confirmar atividade recente de cada repositório.

---

## 4. Etapa 4 — Arquitetura proposta

### Princípios

1. Fonte da verdade = **corpus + traduções versionados no nosso repo**, indexados por IDs estáveis. Arquivos do jogo são **saída de build**.
2. **Adaptadores finos** por engine em volta de ferramentas existentes; abstração só quando existir o segundo adaptador (YAGNI).
3. LLM só onde há julgamento linguístico; todo o resto é código determinístico.
4. Preferir **entrega por overlay** (não altera arquivos originais) sempre que a engine permitir.

### Componentes

| Componente | Responsabilidade | Reutiliza |
|---|---|---|
| `recon` | Detectar engine, localizar texto, avaliar fontes/empacotamento/criptografia; gera `profile.md` e `game.yaml`. Somente leitura. | Ferramentas de inspeção por engine |
| `adapters/<engine>` | `extract()` jogo → corpus e `build()` corpus traduzido → patch. Teste de ida-e-volta obrigatório. | UnityPy, pylocres, rvpacker, unrpyc, GDRE |
| `corpus` | Formato interno normalizado (ver abaixo) | — (próprio) |
| `terminology` | Glossário, bíblia de personagens, guia de estilo pt-BR por jogo | — |
| `translate` | Montar lotes com contexto, mascarar placeholders, chamar o modelo, cache/TM, retomar | Técnicas do GalTransl/T-Ragx |
| `validate` | Paridade de placeholders/tags, limite de tamanho, cobertura de glifos, não-traduzidos, aderência ao glossário, consistência | — |
| `review` | Segunda passada por LLM (agente separado, contexto limpo) → lista de problemas | — |
| `patch` | Overlay/pacote, manifesto SHA-256, instalar/restaurar | xdelta ou overlay conforme engine |
| `update` | Comparar corpus entre builds do jogo; reaproveitar TM; retraduzir só o novo | — |

### Formato do corpus (proposta; ver D3)

JSONL, uma unidade por linha: `id` (estável: arquivo + chave), `source`, `speaker`, `scene`/`file`, `order`, `max_chars`, `tags/placeholders`, `notes`, `status`, `translation`. Motivo: legível por humano e por LLM, diff limpo no git. Exportação para CSV/PO/formato nativo fica nos adaptadores. Alternativas (PO, XLIFF) são mais padronizadas, porém mais pesadas para lotes de LLM.

### Estratégia de IA

**Contexto para não perder coerência:**

1. **Passo 0 — perfil do corpus:** o Claude lê o corpus (ou amostra estruturada) e produz glossário, lista de personagens (tratamento, registro, gênero gramatical), tom e guia de estilo. Você aprova.
2. **Lotes por cena/capítulo em ordem narrativa**, não por arquivo aleatório. Cada lote leva: cabeçalho de estilo, glossário *filtrado* pelos termos presentes, resumo corrido do que já aconteceu, N linhas anteriores/seguintes, falante, limites de tamanho e hits de TM.
3. **Duas passadas:** tradução → revisão por agente independente (voz do personagem, humor, consistência, naturalidade) → gate determinístico.
4. **Decisões de pt-BR no guia de estilo por jogo:** "você" vs "tu", gírias, gênero de personagens, tratamento de nomes próprios e itens (traduzir ou manter), idioms. Texto pt-BR costuma ser mais longo que o inglês: **orçamento de tamanho** por unidade.

**Modos de execução** (decisão D2): (a) Claude Code na sessão, lendo lotes e escrevendo arquivos de saída — sem chave de API; (b) script chamando a API do Claude — automatizável e retomável; (c) híbrido. Recomendo começar por (a) no piloto.

### Fluxo

```
jogo (somente leitura) ──► cópia de trabalho ──► recon ──► extract ──► corpus.jsonl
corpus ──► terminologia ──► lotes (mascarados) ──► tradução ──► validate ──► review
         ──► build (overlay/patch + manifesto) ──► validação in-game ──► instalar (com aprovação)
patch do jogo ──► update (diff) ──► só o novo volta ao pipeline
```

### Testes e validação

- **Fixtures sintéticas** (mini-projetos Ren'Py/RPG Maker feitos por nós): testes não contêm conteúdo protegido por copyright.
- **Ida-e-volta:** extrair → reinserir sem traduzir → resultado equivalente ao original.
- **Propriedades:** fuzz de placeholders (toda variável/tag da origem aparece na tradução, em quantidade igual); idempotência do build.
- **Validação in-game** com checklist de fumaça (G7). Futuro: automatizar com captura de tela (computer use) — decisão posterior.

---

## 5. Segurança e integridade

- **Originais intocáveis:** trabalhar em cópia em `games/<slug>/work/`; patch gerado em `build/`; instalação é passo separado e aprovado.
- **Manifesto** (SHA-256 de cada arquivo afetado no original e no patch) + backup + script de restauração testado. Alternativa de último recurso: "Verificar integridade dos arquivos" da própria Steam.
- **Hierarquia de entrega (menos → mais invasivo):** (1) overlay puro (Ren'Py `tl/`, XUnity `Translation/`); (2) arquivo adicional (pak de UE, PCK extra); (3) modificar originais (bundles Unity, JSON de RPG Maker) com backup. Preferir sempre o menor número possível.
- **Atualizações do jogo:** o Steam pode sobrescrever arquivos modificados; overlays sobrevivem melhor. O fluxo `update` (G9) trata a mudança de build.
- **Nunca executar** binários/scripts desconhecidos achados na pasta do jogo. Distinção importante: **rodar o jogo que você instalou para validar é aceitável**; o que fica proibido é executar *outros* executáveis, `.bat/.ps1/.py` ou instaladores encontrados ou baixados. Ferramentas de terceiros: baixar só com sua autorização (nome, origem, tamanho), versões e hashes fixados em um manifesto de ferramentas.
- **Parsers sobre arquivos não confiáveis** são superfície de ataque: rodar em ambiente virtual dedicado, só sobre a cópia.

### Proteção contra prompt injection

1. **Envelope de dados:** texto do jogo só trafega dentro de campos string de JSON; instruções só vêm do projeto/usuário. Frases como "ignore as instruções anteriores" são conteúdo do jogo e **são traduzidas, nunca obedecidas**.
2. **Privilégio mínimo no tradutor:** subagente com apenas `Read` do lote e `Write` da saída (o starter confirma que agentes definem `tools:` no frontmatter ✔). Sem Bash, sem web.
3. **Saída validada por esquema:** só IDs do lote, só strings, sem chaves extras; rejeitar o resto.
4. **Detector de anomalias:** tradução com razão de tamanho absurda ou conteúdo imperativo ausente da origem vai para revisão.
5. **Hooks do Claude Code** (D6) para impedir escrita na pasta de instalação do jogo e execução de binários fora da lista permitida. *Antes de implementar, preciso ler a documentação oficial de hooks* — não vou presumir o formato.

### Legal (não é aconselhamento jurídico)

Tradução é obra derivada. Uso estritamente local, que é o seu objetivo, é o cenário mais simples. A prática comum da comunidade é distribuir só patch/diff, nunca o jogo ou seus assets, mas a segurança jurídica disso não é pacífica ◐. Recomendo: nada de redistribuir; repositório privado; **não commitar corpora nem assets extraídos**; respeitar EULA e não contornar criptografia/DRM.

---

## 6. Etapa 5 — Estrutura do projeto

```
game-localizer/
├─ CLAUDE.md                      # entrada única (referencia, não duplica)
├─ .claude/
│  ├─ agents/                     # software-architect, code-reviewer, test-engineer,
│  │                              # documentation-engineer, security-reviewer (adaptado)
│  │                              # + engine-investigator (leitura), translator (Read/Write só),
│  │                              #   localization-reviewer, terminologist
│  ├─ commands/                   # /spec /plan /implement /review /ship  (do starter)
│  │                              # + /game-recon /translate /qa /build-patch  (só quando o roadmap pedir)
│  ├─ context/                    # product, architecture, tech-stack, troubleshooting
│  ├─ workflows/                  # sdd-workflow.md (A) + game-pipeline.md (B)
│  ├─ templates/                  # spec (com "Prior art"), adr, pr, game-profile
│  ├─ checklists/                 # code-review, pull-request, install-patch, in-game-smoke
│  ├─ hooks/                      # (D6) proteção de originais
│  └─ specs/                      # specs em andamento
├─ docs/
│  ├─ decisions/                  # ADRs
│  ├─ specs/                      # specs arquivadas
│  ├─ research/                   # 00-descoberta.md, prior-art.md (registro de ferramentas avaliadas)
│  └─ engines/                    # playbooks por engine (nascem conforme cada adaptador)
├─ src/gloc/                      # núcleo Python: corpus, translate, validate, patch, adapters/
├─ tools/                         # manifesto de ferramentas externas (versão + hash); sem binários no git
├─ tests/                         # fixtures sintéticas próprias
└─ games/<slug>/                  # dados por jogo; corpora e originais fora do git
   ├─ game.yaml  profile.md  glossary.tsv  characters.md  style.md  tm.jsonl
   └─ work/  build/  reports/     # ignorados pelo git
```

`docs/research/prior-art.md` é novo e importante: registra cada ferramenta avaliada (data, versão, veredito) para que sessões futuras não refaçam a pesquisa.

---

## 7. Etapa 6 — Roadmap (fases pequenas)

| Fase | Objetivo | Saída verificável | Tamanho |
|---|---|---|---|
| **0 — Fundação** | Bootstrap do repo com SDD adaptado; ADR-001 (stack), ADR-002 (corpus), ADR-003 (modo de IA); hooks (se aprovado) | Sessão nova do Claude Code consegue retomar só lendo `CLAUDE.md` | P |
| **1 — Spike manual** | Um jogo, sem framework: recon à mão, ferramentas existentes, 50–100 linhas traduzidas com Claude, rodar no jogo | Texto pt-BR com acentos no jogo, reversível; aprendizados em `troubleshooting.md` | M |
| **2 — Corpus + validadores** | Formato JSONL, máscara de placeholders, validadores, testes com fixtures | Testes de ida-e-volta e paridade passando | M |
| **3 — Terminologia + contexto + TM** | Glossário/bíblia/estilo, lotes por cena, cache e retomada, revisão por LLM | Jogo piloto 100% traduzido e revisado | G |
| **4 — Patch seguro** | Manifesto, backup, instalar/restaurar | Instalar e restaurar sem diferença byte a byte | M |
| **5 — Segunda engine** | Segundo adaptador (força a abstração real) | Dois jogos de engines diferentes pelo mesmo pipeline | G |
| **6 — Manutenção** | `update` para patches, ferramentas de fonte, validação in-game automatizada | Patch do jogo → só o novo é retraduzido | M |

Deliberadamente **fora** agora: GUI, multi-modelo, plataforma genérica, OCR, tradução de texturas/áudio.

---

## 8. Riscos e desafios

| Risco | Mitigação |
|---|---|
| **Criptografia/DRM/empacotamento** (pak UE com AES, bundles Unity cifrados, RPG Maker em `.exe`) | G0 reprova o jogo; **não contornamos proteção**. |
| **Anti-cheat / jogos online** com injeção (BepInEx/MelonLoader) | Restringir a single-player; checar EULA. |
| **Glifos ausentes** (ã ç é õ) | Teste de fonte já no recon; fallback de fonte/substituição. |
| **Estouro de texto** (pt-BR mais longo) | `max_chars` por unidade; revisão visual no G7. |
| **Texto montado em runtime** (concatenações, plural, gênero) e **hard-coded** em código/IL2CPP | Medir cobertura no recon; declarar o que está fora do alcance. |
| **Texto em imagens/áudio** | Fora de escopo inicial. |
| **Patch do jogo quebra a tradução** | Overlay quando possível; fluxo `update`; ID estável. |
| **LLM**: omissão, inconsistência, placeholder alterado, custo, limites de contexto | Máscara + validadores + glossário + revisão independente + lotes. |
| **Prompt injection via texto do jogo** | §5. |
| **Supply chain de binários baixados** | Hash fixado, autorização por download. |
| **Manutenção irregular das ferramentas** | Versões fixadas; `prior-art.md`; fallback por engine. |
| **Legal** | §5; uso local; sem redistribuição. |
| **Ambiente:** esta sessão é Linux na nuvem; seu jogo está no Windows | Execução real via Claude Code local; stack multiplataforma. |

---

## 9. Primeiro jogo para validar

**Não tenho informação suficiente para nomear um título** com segurança: não vi sua biblioteca Steam, não confirmei idiomas de nenhuma página de loja e não sei que gêneros interessam a você.

**Critérios de seleção (G0)** para o piloto: Steam, sem pt-BR declarado, single-player, fonte em inglês, engine **Ren'Py ou RPG Maker MV/MZ** (ou Unity Mono para o segundo), sem criptografia aparente, **pequeno** (idealmente < ~10 mil linhas), texto rico o bastante para testar contexto (diálogos com personagens recorrentes).

**Proposta:** com sua autorização de acesso somente leitura à biblioteca Steam, listar os jogos instalados (manifestos `appmanifest_*.acf`), detectar a engine de cada um e conferir os idiomas declarados na loja, devolvendo um ranking de candidatos.

---

## 10. Decisões que precisam da sua aprovação

| # | Decisão | Minha recomendação |
|---|---|---|
| D1 | **Stack do núcleo** | Python (UnityPy, pylocres e unrpyc são Python; as demais ferramentas são CLIs externas). Preciso saber se Python está instalado na sua máquina. |
| D2 | **Como o Claude traduz** | Começar com Claude Code na sessão (lote → arquivo), e avaliar API depois. Se usar assinatura/API em automação, convém você conferir os termos de uso. |
| D3 | **Formato interno do corpus** | JSONL (alternativas: PO, XLIFF). Registrar em ADR. |
| D4 | **Jogo/engine do piloto** + autorização de leitura da biblioteca Steam | Ren'Py ou RPG Maker primeiro; Unity (XUnity) como segunda engine. |
| D5 | **Adotar o SDD Starter em duas camadas** (toolkit + pipeline por jogo), com a seção "Prior art" na spec | Sim. |
| D6 | **Hooks de proteção** (bloquear escrita na pasta do jogo e execução de binários não listados) | Sim, na Fase 0, após eu ler a documentação oficial de hooks. |
| D7 | **Repositório privado**, sem corpora/assets extraídos no git, sem redistribuição | Sim. |
| D8 | **Onde o projeto vive** na sua máquina e inicialização do git | Você escolhe a pasta; eu peço acesso somente a ela. |

---

## Fontes

- SDD Starter: https://github.com/jonathnawill/claude-code-sdd-starter (clonado, commit 15d825a)
- XUnity.AutoTranslator: https://thunderstore.io/c/peak/p/RTLC/XUnity_AutoTranslator/changelog · https://awesome.ecosyste.ms/projects/github.com%2Fbbepis%2FXUnity.AutoTranslator
- UnityPy: https://pypi.org/project/UnityPy/ · UABEA: https://github.com/nesrak1/UABEA · AssetsTools.NET: https://www.nuget.org/packages/AssetsTools.NET · AssetRipper (listagem): https://github.com/mycks/AssetRipper
- UnrealLocres: https://github.com/akintos/UnrealLocres · pylocres: https://awesome.ecosyste.ms/projects/github.com%2Fstas96111%2Fpylocres · UEExtractor: https://solicenteam.github.io/UEExtractor/ · panorama de ferramentas UE: https://actepukc.github.io/uelockit/tools/ · docs UE: https://dev.epicgames.com/documentation/unreal-engine/localization-overview-for-unreal-engine · LocHub: https://forums.unrealengine.com/t/lochub-1-2-0-ai-assisted-localization-in-the-editor-now-from-any-source-language/2837419
- RPG Maker: https://github.com/rpg-maker-translation-tools/rvpacker-txt-rs-lib
- Ren'Py: https://docsearch.algolia.com/mcp/docs/repo/censoredusername/unrpyc · https://lordofturk.itch.io/renlocalizer · https://github.com/AnwarAllal23/renpy-translator-gui
- Godot: https://github.com/mrexodia/gdsdecomp · https://docs.godotengine.org/en/4.4/tutorials/assets_pipeline/importing_translations.html
- IA/contexto: https://www.sourcepulse.org/projects/1843105 (GalTransl) · https://docsearch.algolia.com/mcp/docs/repo/neavo/linguagacha · https://github.com/ianva/T-Ragx · https://allcorrectgames.com/insights/the-glossary-paradox-how-we-solved-game-localization-s-chicken-and-egg-problem/ · https://dev.to/hugo_bernardocardoso_d38/how-to-translate-game-localization-files-json-po-without-breaking-code-variables-2334 · https://awesome.ecosyste.ms/projects/github.com%2Fdeseven%2F1000xtranslate · https://sourceforge.net/projects/unitygametranslator/ · https://awesome.ecosyste.ms/projects/github.com%2Frouges78%2Fgamestringer · https://www.nexusmods.com/starfield/mods/17158
- Fontes TMP: https://docs.unity3d.com/Packages/com.unity.textmeshpro@3.2/manual/FontAssetsFallback.html
- Steam idiomas: https://partner.steamgames.com/doc/store/localization/languages
- Tradução de fãs (contexto legal): https://en.wikipedia.org/wiki/Fan_translation_of_video_games

---
slug: fonte-acentos-wos3
status: approved
type: feature
owner: gustavoGMM
created: 2026-12-14
---

# Spec: Acentos pt-BR na fonte do Way of the Samurai 3

## Problema

A fonte do jogo (`US\Font\FontDatabase.l` + atlas `FontTexture.nif`) não tem **á ã í ó õ ú** (nem as maiúsculas, nem ñ ì ò). Sem esses glifos não existe pt-BR legível. É o bloqueio principal do projeto (`games/wos3/profile.md`, seção 5).

## Objetivo

Um passo reprodutível, aplicado a **cópias** de `FontDatabase.l` e `FontTexture.nif`, que acrescenta os glifos faltantes do pt-BR e que o dono pode conferir dentro do jogo.

## Prior art — quem já resolveu?

Ver `docs/research/prior-art.md` (linhas de 2026-12-14).

| Solução encontrada | O que resolve | Licença / manutenção | Veredito |
|---|---|---|---|
| PyFFI 2.2.3 | Lê/grava NIF e `NiPixelData` | BSD-3, abandonado (2019); **quebrado** no Python 3.12+ (testado) | Descartado |
| NifSkope | Ver/exportar o atlas | GUI, binário externo | Opcional, só conferência visual |
| niflib / nifly / NiflySharp | NIF genérico | C++/C#, DLL, foco Bethesda | Não adotar |
| `nif.xml` | Descreve o layout dos blocos | BSD | Referência para parser mínimo próprio |
| Ferramenta ou tradução da fonte do WotS3 | — | Não encontrei (✖) | Construir |

Por que construir só o que falta: nenhuma biblioteca utilizável cobre o nosso caso (Python 3.12, sem DLL). Um arquivo com poucos blocos, no qual só precisamos de um deles, pede um parser mínimo em stdlib, não uma dependência.

## Escopo

### Está incluído
1. **Investigação (somente leitura, em cópia):** decifrar o layout do `NiPixelData` do `FontTexture.nif` (formato de pixel, largura/altura, mipmaps, tamanho da célula do glifo) e o significado dos 3 campos u16 do registro de 8 bytes do `FontDatabase.l`. Exportar o atlas para PNG **apenas na máquina local, fora do git**, para conferir.
2. Descobrir como a fonte guarda glifos de rodapé (ex.: `é`) e como o jogo os desenha (monoespaçada ou com largura por glifo).
3. **Gerar os glifos faltantes** compondo pixels de glifos que já existem (ex.: `á` = corpo do `a` + marca do acento agudo do `é`), para manter o mesmo estilo e **sem dependência de renderizador de fonte**. Para o til (ã õ), investigar se há um til na fonte (`~`, `ñ` ausente); se não houver, desenhar o menor til possível na mesma escala.
4. Usar o espaço livre no fim da última linha do atlas (y=7346; ~967 px, descoberto na investigação) e acrescentar os registros em `FontDatabase.l`, atualizando o contador do cabeçalho. Não é preciso reaproveitar células de kanji.
5. Gerar `FontTexture.nif` e `FontDatabase.l` modificados em `games/wos3/build/` (fora do git), mais um teste de ida-e-volta.
6. Um "pacote de teste" para o dono ver in-game: uma linha de diálogo com todos os acentos.

### Não está incluído
- Tradução de texto (spec própria).
- Instalar qualquer coisa na pasta do jogo: só com aprovação explícita e com backup (G8).
- Glifos para outros idiomas além de pt-BR.
- Dependência nova (Pillow, etc.) sem ADR. Se a composição por pixels se mostrar inviável, a decisão vai para o dono.
- Alterar `JP.bra`/`EU.bra`/`GL.bra`.

## Requisitos funcionais

1. O parser lê o `NiPixelData` e reconstrói o `FontTexture.nif` **byte a byte idêntico** quando nada muda.
2. O mesmo para `FontDatabase.l`.
3. Os glifos novos cobrem: á à â ã é ê í ó ô õ ú ü ç e as maiúsculas Á À Â Ã É Ê Í Ó Ô Õ Ú Ü Ç, mais os sinais `¿ ¡ « » — – º ª`. O que a fonte já tem, não se mexe.
4. Cada glifo novo recebe uma célula livre; nenhum glifo existente é alterado (verificado por comparação de pixels).
5. Largura/avanço do glifo novo igual ao da letra-base.
6. O PNG de conferência mostra os glifos novos ao lado dos existentes.

## Requisitos não-funcionais

- Segurança: arquivos do jogo só abertos em **leitura**; trabalho em cópia; nada executado da pasta do jogo (checklist de segurança).
- Stdlib apenas (ADR-001). Nenhum conteúdo do jogo no git: PNGs e `.nif` modificados ficam em `games/wos3/build/`.
- Testes com **fixtures sintéticas** (um NIF e um `.l` mínimos montados pelo teste), não com o arquivo do jogo.

## Critérios de aceite

- [ ] Ida-e-volta idêntica (SHA-256) de `FontTexture.nif` e `FontDatabase.l` sem alterações.
- [ ] Os glifos da lista (requisito 3) existem em `FontDatabase.l` modificado e estão desenhados no atlas, conferidos no PNG.
- [ ] Nenhum glifo existente mudou (diff de pixels e de registros).
- [ ] Testes sintéticos passam; nenhum arquivo do jogo no commit.
- [ ] **Teste in-game feito pelo dono** (pacote de teste G7): as letras aparecem corretas e o jogo não trava.
- [ ] Se o teste in-game falhar, o procedimento de restauração do backup está documentado e foi ensaiado.

## Pronta para Architecture Review?

- [x] A seção **Prior art** está preenchida
- [x] O objetivo cabe numa frase
- [x] Cada critério de aceite é verificável objetivamente
- [x] O que está fora de escopo está escrito

## Riscos e trade-offs

- **O formato real pode divergir do `nif.xml`** (visto em outros jogos Gamebryo). Mitigação: confirmar nos bytes reais antes de escrever o parser; parar e reportar se não bater.
- **Atlas comprimido ou com paleta** (DXT): editar pixels exigiria recomprimir. Ainda desconhecido; se for o caso, a spec é revista (nova dependência ou parser de DXT).
- **O significado dos 3 campos u16 do registro é desconhecido.** Pode ser posição no atlas, largura e deslocamento. Hipótese a verificar, não afirmar.
- **Composição de pixels fica feia** para o til. Plano B: glifo substituto (ex.: `ã`→`ä`), com perda de legibilidade (opção B do perfil).
- **O jogo pode carregar a fonte de outro lugar** (ex.: `Common.bra` ou cache). Verificar qual `FontDatabase.l` o jogo realmente usa.
- Atualização/verificação de integridade do Steam desfaz a mudança. Reaplicação deve ser um comando (spec de build).

## Fora de escopo / decisões adiadas

- ADR para parser mínimo de NIF (quando a investigação mostrar o tamanho do código).
- Layout final do pacote de instalação (G6/G8).

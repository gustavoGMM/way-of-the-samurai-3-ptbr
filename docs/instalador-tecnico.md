# Instalador BETA 1.0 — documentação técnica

Spec: `.claude/specs/instalador-beta-wos3.md` · Decisão: `docs/decisions/ADR-006-instalador-go-delta-por-entrada.md`

## O que é
`WAY_OF_THE_SAMURAI_3_BETA_INSTALLER.exe` (Windows x64, ~10 MB, sem dependências): Go (stdlib) + patch embutido (3,2 MB, bz2). Ao abrir, sobe um servidor HTTP **local** (127.0.0.1, porta aleatória, token na URL) e abre a página de instalação no navegador padrão. Funciona offline. Sem janela de console (`-H=windowsgui`).

## O que o patch contém
Só **diferenças** em relação aos arquivos originais da versão Steam (hashes abaixo): para cada entrada alterada do `US.bra` (887) e do `GL.bra`, um delta cópia/inserção no domínio descomprimido; para o exe, um delta bruto. Nenhum arquivo do jogo vai inteiro.

Hashes de origem (SHA-256): US.bra `834dfccf…300`, GL.bra `5750421b…36b9`, exe `f16d96e6…b28e`.

## O que o instalador altera
Somente `WayOfTheSamurai3.exe`, `US.bra`, `GL.bra` (traduzidos). Saves e configurações não são tocados. Cria `*.original` (backups) e `ptbr_manifesto.json`.

## Fluxo
1. Acha o jogo: raízes Steam (Program Files, `C:`–`Z:\SteamLibrary`, etc.), `libraryfolders.vdf`, `appmanifest_427510.acf`. Pasta manual aceita.
2. Estado por arquivo: original / traduzido / desconhecido (+ backup válido).
3. Instalar: fonte = arquivo atual se original, senão backup válido; senão **recusa sem alterar nada**. Backup `.original` → constrói `*.ptbr_novo` → verifica SHA-256 de cada entrada (e do exe) → só então troca os três arquivos (retorno se falhar).
4. Reinstalar: usa o backup como fonte (idempotente). Restaurar: copia os `.original` de volta (só se o hash do backup for o original).

## Modo texto (testes)
`inst.exe --acao estado|instalar|restaurar --pasta DIR` (o exe de Windows é GUI; para testar use o build Linux: `GOOS=linux go build`).

## Reconstruir
`ORIG=pasta_com_*.original NOVO=pasta_com_arquivos_traduzidos tools/instalador/build.sh` (requer Go ≥1.24 e Python 3). Novas versões da tradução: regenerar os arquivos traduzidos (`tools/build_fonte.py`, `tools/patch_exe.py`), rodar o `build.sh`, atualizar o texto da versão em `core.go` (`VersaoTexto`).

## Limites conhecidos
- Só a versão Steam com os hashes acima.
- O exe não é assinado digitalmente: o SmartScreen do Windows pode mostrar aviso ("Mais informações" → "Executar assim mesmo").
- Interface em página local (navegador), não janela nativa.
- O que **não** existe: layout/ícones Xbox próprios — o jogo já usa os seus ícones Xbox nativos; nada foi desenvolvido nem incluído a esse respeito.

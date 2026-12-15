# Spec — Instalador beta da tradução pt-BR (WotS3)

**Status:** aprovada pelo dono em 2026-12-15 ("crie um instalador bem simples e rápido para qualquer pessoa que tenha o jogo na Steam… versão beta"; "a pessoa obviamente deve ter o jogo").

## Objetivo
Um único `.exe` Windows que instala todas as melhorias (US.bra, GL.bra, exe) no jogo que a pessoa já tem na Steam, sem distribuir o jogo.

## Prior art
- xdelta3 / bsdiff / Delta Patcher: padrão de patches de fãs. Não usados porque (1) o `.bra` guarda blocos deflate: diferenças entre blocos comprimidos não servem, e recomprimir em outra ferramenta não reproduz bytes; (2) xdelta3 não está disponível no ambiente e dependências binárias exigem ADR. Logo: delta próprio no domínio **descomprimido, por entrada do .bra**, validado por SHA-256 de cada entrada.

## Requisitos
1. Acha a pasta do jogo sozinho (Steam padrão, `libraryfolders.vdf`, `X:\SteamLibrary`); aceita caminho como argumento ou digitado.
2. Só instala se os arquivos baterem com os hashes da versão Steam conhecida (ou se já houver backup `.original` válido). Senão, para sem alterar nada.
3. Faz backup `.original` antes de qualquer escrita; grava `ptbr_manifesto.json` com SHA-256.
4. Verifica o resultado (SHA-256 por entrada e do exe) antes de trocar os arquivos; falha → nada muda.
5. Restaurar: `--restaurar` (ou opção 2 no menu) devolve os originais.
6. Reinstalar por cima é seguro (idempotente).
7. Não contém nenhum arquivo do jogo inteiro: só diferenças (inserções = texto pt-BR, texturas de UI editadas, bytes do exe).
8. Rotulado **BETA**.

## Fora de escopo
Outras versões do jogo (não-Steam), Linux/Proton, atualização automática, interface gráfica.

## Testes
Rodar o instalador (build Linux do mesmo código) sobre cópia dos originais: instalar, reinstalar, restaurar; comparar SHA-256 de cada entrada e do exe com o build do dono.

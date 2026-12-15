# Spec: falas de NPC em `Transition\*.l` (WotS3)

- **Status:** approved (dono pediu "depois os mais difíceis", 2026-12-14)
- **Prior art:** nenhuma ferramenta pública encontrada para este formato (busca web em 2026-12-14; ver `docs/research/prior-art.md`). Reaproveita `wos3_bra` (empacotar `.bra`) e o padrão de `wos3_texto`.

## Problema
As falas dos NPCs ("Have you no manners?!") ficam em ~780 arquivos `US\Transition\As*.l` (scripts de IA) e numa cópia agregada `AsPackFile.l` (10 MB, 615 nomes → 599 blocos). ≈29,5 mil strings únicas com letras latinas (≈930 mil caracteres).

## Formato decifrado (✔ verificado em 661/662 arquivos com texto; ◐ semântica do código não decifrada)
- Blob: header u32[0]=n?, u32[3]=`sec` (offset da seção de strings). Em `sec`: u32 flags · 0 · 0 · `pool` (início do pool) · tabela de u32 até `pool` (offsets relativos ao pool; valor = tamanho do pool significa "sem string"; repetidos são comuns).
- Pool: strings UTF-16LE com NUL, até o fim do arquivo; todas referenciadas pela tabela.
- `AsPackFile.l`: u32 n=615 · u32 0x10 · 0 · 0 · n×(u32 offset_nome, u32 offset_dados) · nomes ASCII · blocos contíguos sem preenchimento (dados em ordem de offset; 16 nomes são apelidos do mesmo bloco). 599 blocos == arquivos individuais byte a byte.
- `DefinitionToseiString.l` tem outro formato (fora do escopo desta spec).

## Regras de regravação
1. Só o pool e a tabela mudam; o resto do blob é copiado byte a byte. Pool refeito na ordem original; tabela recalculada; sentinela vira o novo tamanho do pool.
2. Pack refeito: blocos na ordem original dos offsets, offsets recalculados, nomes intactos.
3. Mesma tradução vai para o arquivo individual **e** para o bloco no pack (o jogo pode ler qualquer um — a confirmar in-game).
4. Tradução por texto (memória de tradução: texto EN → PT, mesma string = mesma tradução); exceções por blob ficam para depois.
5. Validar: `\n` reais e códigos `%x` preservados; só caracteres com glifo; reconstrução sem trocas == byte idêntico.

## Critérios de aceite
- Round-trip idêntico em todos os blobs com texto e no pack.
- Piloto in-game: `AsMunechika_13` traduzido aparece no jogo (fazendeiro "Have you no manners?!").
- Testes sintéticos em `tests/`.

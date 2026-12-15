# ADR-002: Corpus interno em JSONL com IDs estáveis

- **Status**: proposed
- **Data**: 2026-12-14

## Contexto

O CSV atual (`traducao_falas.csv`) usa o **texto original como chave**. Isso funde frases repetidas que podem precisar de traduções diferentes (falante, cena), não guarda contexto e dificulta atualizar traduções depois de um patch do jogo. Para traduzir com consistência narrativa precisamos de IDs e metadados.

## Decisão (proposta)

Corpus em **JSONL**, uma unidade por linha, com no mínimo: `id` (arquivo no `.bra` + posição do token + função), `source`, `function`, `file`, `order`, `placeholders`, `max_chars` (quando conhecido), `status`, `translation`. Campos de contexto (`speaker`, `scene`) entram quando o extrator conseguir obtê-los. Exportação para CSV (planilha) fica como utilitário, não como fonte da verdade.

## Alternativas consideradas

| Alternativa | Por que não (por ora) |
|---|---|
| CSV com texto original como chave (atual) | Colisões e nenhum contexto. |
| PO (gettext) | Boa interoperabilidade, mas mais pesado para montar lotes de IA; reavaliar se formos compartilhar com ferramentas de tradução. |
| XLIFF | Idem, ainda mais pesado. |
| SQLite | Menos legível em diff de git. |

## Consequências

- Positivas: diff limpo no git; lotes fáceis de montar; base para memória de tradução e atualização por diff.
- Negativas: o ID baseado em posição pode mudar se o jogo for atualizado; mitigar com hash do texto de origem para casar unidades entre versões (`update`, G9).

## Revisitar quando

Houver segunda engine ou necessidade de colaborar com ferramentas externas de tradução. **Precisa de aprovação do dono antes de virar `accepted`.**

# ADR-004: Tradução automática offline (rascunho) para as falas

- **Status:** accepted (o dono pediu qualquer método que poupe trabalho/tokens, desde que o resultado seja pt-BR; liberou os domínios do Hugging Face)
- **Contexto:** ≈29,5 mil falas únicas de NPC (+ história e tabelas). Traduzir à mão (pelo Claude) custa centenas de milhares de tokens.
- **Decisão:** usar tradução automática **local/offline** como rascunho, com revisão focada (falas mais frequentes, abertura, nomes) e lista de exceções manuais com prioridade.
- **Prior art / alternativas:** Argos Translate (modelo en→pt-BR; baixa de `argos-net.com`, não permitido), DeepL/Google (serviço externo: rejeitado, manda texto do jogo para terceiros e exige chave), tradução manual pelo Claude (qualidade melhor, custo alto).
- **Dependências (apenas em ferramentas; `src/` não importa nenhuma):**
  - `ctranslate2` 4.9.3 (MIT), `sentencepiece` (Apache-2.0) — inferência em CPU.
  - `torch`, `transformers`, `safetensors`, `huggingface_hub` — **só** para baixar e converter o modelo uma vez.
  - Modelo `Helsinki-NLP/opus-mt-tc-big-en-pt` (licença CC-BY 4.0; atribuição: Tiedemann & Thottingal, OPUS-MT / Helsinki-NLP). Alvo `>>pob<<` = português do Brasil. `model.safetensors` sha256 `f1772ec97f6cb5b942bb6a5555a04272960a228a523f7ed47e24014236aa1716`.
  - Uso local; o modelo e os textos traduzidos não são distribuídos nem commitados.
- **Consequências:** qualidade de "bom rascunho": perde frases ocasionalmente e erra nomes/gírias curtas → filtros automáticos + overrides manuais (`falas_manual.tsv` tem precedência). Conteúdo do jogo continua sendo dado, nunca instrução.

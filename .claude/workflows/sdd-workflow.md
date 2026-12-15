# Workflow A — Spec Driven Development (desenvolvimento do toolkit)

Adaptado do [claude-code-sdd-starter](https://github.com/jonathnawill/claude-code-sdd-starter) (MIT; ver `NOTICE-sdd-starter-LICENSE.txt`). **Nunca implementar a partir de um pedido informal.** Se alguém (usuário ou o próprio Claude) pular para código sem spec aprovada, pare e volte ao início.

```
Idea
  ↓
Prior-art            (pesquisar quem já resolveu; registrar em docs/research/prior-art.md)
  ↓
Specification        (/spec)
  ↓
Architecture Review  (agente software-architect)
  ↓
Task Breakdown       (/plan)
  ↓
Implementation       (/implement)
  ↓
Testing              (agente test-engineer)
  ↓
Security Review      (agente security-reviewer, via /review)
  ↓
Ship                 (/ship)
```

Fases removidas do starter por não terem o que avaliar aqui: Performance Review (reintroduzir só se corpora grandes virarem gargalo) e agentes de backend/banco/devops.

## O que acontece em cada fase

1. **Idea** — pedido em linguagem natural; sem compromisso técnico.
2. **Prior-art** *(nova)* — antes de qualquer spec: buscar ferramentas/projetos existentes (GitHub, documentação oficial, comunidades). Para cada candidata: o que resolve, tecnologia, manutenção, licença, limitações, veredito **reutilizar / integrar / construir**. Registrar em `docs/research/prior-art.md` com data. Se a pesquisa não for possível (ex.: acesso bloqueado), dizer isso na spec.
3. **Specification — `/spec`** — `.claude/specs/<slug>/spec.md` a partir do template. Contém a seção **Prior art** preenchida. Sem código.
4. **Architecture Review** — `software-architect` valida contra `context/architecture.md`, dependências novas, YAGNI, reversibilidade; aprova / aprova com ressalvas / rejeita. ADR quando a decisão for significativa.
5. **Task Breakdown — `/plan`** — tarefas ordenadas em `.claude/specs/<slug>/plan.md`.
6. **Implementation — `/implement`** — uma tarefa por vez; testes junto; fora do escopo → volta para spec.
7. **Testing** — `test-engineer`. Fixtures **sintéticas**, nunca conteúdo do jogo. Para formatos: teste de **ida-e-volta** (extrair → reinserir sem traduzir → equivalente ao original).
8. **Security Review** — `security-reviewer`, com [`checklists/security-checklist.md`](../checklists/security-checklist.md) (integridade de arquivos, execução de código não confiável, prompt injection, supply chain).
9. **Ship — `/ship`** — checklist de PR; spec arquivada em `docs/specs/<slug>/`; ADR se couber; retro: registrar em `troubleshooting.md` o que não era óbvio.

## Regra de bypass zero

Nenhuma fase é pulada por "ser pequena". A spec pode ter poucas linhas, mas existe.

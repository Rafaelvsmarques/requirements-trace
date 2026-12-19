# Requirements Trace

**Versioned requirements and acceptance traceability | Rastreabilidade de requisitos e aceite**

A dependency-free local CLI laboratory for requirements analysts, QA and product owners. It stores synthetic business requirements, separates Given/When/Then acceptance criteria, links explicit test cases to revisions, preserves manually recorded results and exports a traceability matrix. No external services or paid APIs.

## Quick start (English)

Requirements: Python 3.11+ (validated on 3.12.16). From the project root:

```bash
python -m requirements_trace --db demo.sqlite3 import examples/catalog-v1.json
python -m requirements_trace --db demo.sqlite3 matrix
python -m requirements_trace --db demo.sqlite3 record TC-001 --status pass --note "Synthetic example: ticket ID returned"
python -m requirements_trace --db demo.sqlite3 record TC-002 --status fail --note "Synthetic example: validation message missing"
python -m requirements_trace --db demo.sqlite3 matrix
python -m requirements_trace --db demo.sqlite3 export demo-report.json
python -m requirements_trace --db demo.sqlite3 export demo-matrix.csv --format csv
```

The fictional support-portal catalog has three requirements and four acceptance criteria. Three criteria have a linked test case (75% link coverage). The command examples manually record simulated outcomes, not results from an implemented ticket portal. After those commands, one requirement has a failed test, one is uncovered, and one is awaiting evidence.

Import a change:

```bash
python -m requirements_trace --db demo.sqlite3 import examples/catalog-v2.json
python -m requirements_trace --db demo.sqlite3 matrix
python -m requirements_trace --db demo.sqlite3 matrix --all-versions
```

The new requirement revision intentionally does not inherit prior pass/fail results. Older revisions remain queryable; the default matrix shows current versions only. Export with `--all-versions` for complete version history.

## Início rápido (Português)

Requer Python 3.11+; execute os comandos acima. O catálogo fictício de atendimento inclui três requisitos, quatro critérios de aceite e três testes vinculados, com cobertura de vínculos de 75%. Os dois resultados registrados manualmente são **simulados**, não resultados de teste de um portal real.

Use `matrix` para localizar critérios sem testes, falhas e pendências. Importe `catalog-v2.json` para demonstrar alteração de requisito; a revisão anterior fica preservada e os resultados de testes antigos não são herdados automaticamente. `--all-versions` inclui todas as revisões. Os relatórios JSON e CSV não sobrescrevem arquivos existentes.

### Catalog format / Formato

The input JSON includes two arrays: `requirements` and `test_cases` (see the working examples). IDs use `REQ-001`, `AC-001`, `TC-001` formats. Versions are positive consecutive integers starting at 1. Each criterion ID is unique within a requirement revision. Test case IDs are unique across the catalog and reference a single exact revision and criterion. Their existing records are immutable; use a new test case ID when changing a test or moving it to another version. Exact re-imports are idempotent; changed content with an existing revision ID and duplicate IDs within input are rejected. Invalid links roll back the full import. A catalog may contain only new cases (empty requirements array) if their requirements already exist.

### Traceability status / Interpretação

| Status | Criterion meaning |
|---|---|
| uncovered | no linked test cases |
| failed | at least one linked case has a latest reported failure |
| pending | linked results are not ready (blocked/not run, and no failures) |
| passed | all linked test cases have a latest reported pass |

Requirement headline is failed > uncovered > pending > passed; additional flags indicate overlapping gaps, failures and pending checks. Link coverage counts criteria with at least one linked case, not correctness or automated code coverage. Test outcomes are manual records, and history is preserved as long as the local DB is retained.

### Tests / Testes

```bash
python -m unittest discover -s tests -v
```

**13 passing tests** were executed on Python 3.12.16, covering immutable revisions, idempotency, duplicate and dangling links, rollback, acceptance validation, version isolation, historical manual results, persistence, export and CLI workflow. These test this traceability application itself, unlike the explicitly simulated demo results recorded in the examples.

### Architecture / Arquitetura

```mermaid
flowchart LR
  C[Local versioned JSON catalog] --> V[Schema and link validation]
  V --> S[(SQLite requirement revisions and criteria)]
  V --> T[(Test cases bound to revisions)]
  R[Manual test result] --> H[(Result history)]
  T --> H
  S --> M[Traceability matrix]
  T --> M
  H --> M
  M --> E[CSV / JSON export]
```

- [Design and risks / Decisões e riscos](docs/DESIGN.md)
- [Security / Segurança](SECURITY.md)
- [AI use / Uso de IA](AI_USAGE.md)
- [Interview guide / Guia de entrevistas](INTERVIEW_GUIDE.md)

**Limitations / Limitações:** single-user local simulation, no automatic test execution, test management integration, approval roles, authentication, formal requirement sign-off or tamper-evident ledger. / Simulação local sem execução automática de testes, autenticação, integração com ferramentas de gestão, fluxo formal de aprovação ou garantia de imutabilidade forense.

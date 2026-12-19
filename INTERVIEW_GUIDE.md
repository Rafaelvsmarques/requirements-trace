# Interview guide / Guia de entrevistas

1. Explain the difference between a business requirement, acceptance criterion, test case and test execution.
2. Why are Given/When/Then useful for acceptance? What ambiguity is still possible?
3. Explain requirement revision IDs and why a previous version's pass cannot automatically approve a new version.
4. Explain relational foreign keys, transactions and idempotent import in this implementation.
5. Explain linked criterion coverage versus actual test pass rate and automated code coverage.
6. Describe the status precedence and how the matrix shows overlapping problems.
7. Which security controls would be necessary in a multi-user company deployment?

## Practice / Prática

- Import the v1 example and predict the coverage. Add manual synthetic records and explain each status.
- Import v2 and demonstrate previous results remain accessible with `--all-versions`, while the changed requirement has gaps.
- Add one test case to the missing criterion without changing its requirement. Extend an integration test.
- Modify an already-imported requirement revision and explain why it is rejected. Create a correctly incremented version.
- Export both report formats and explain each matrix row, association and status field.
- Design a change approval workflow and explain where authentication and verified test-run evidence belong.

## Honest description

**PT:** Laboratório de rastreabilidade de requisitos com assistência de IA, critérios de aceite, versões, vínculo de casos de teste, registro manual e exportação de matriz. Dados fictícios, testes automatizados da aplicação executados; não implantado em empresa.

**EN:** AI-assisted requirements traceability laboratory with versioned requirements, acceptance criteria, linked test cases, manual results and matrix exports. Synthetic data, executed automated application tests, no enterprise deployment.

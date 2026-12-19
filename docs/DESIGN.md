# Architecture decisions, example and roadmap

## Hypothetical use case

A fictional support-portal project needs to connect business requirements to verifiable acceptance checks. Teams want to identify untested acceptance criteria after requirement changes, without confusing old pass results with new revision approval. This catalog is synthetic; nobody has commissioned the example or verified a real ticket system.

## Architecture decisions

- Store revisions in SQLite with composite keys. Requirement versions are sequential; old versions and criterion content cannot be changed through the CLI. All cases explicitly reference a requirement version and criterion, avoiding stale linkage.
- Validate JSON fields, identifier format, length and duplicates before loading. Foreign keys and a single transaction prevent dangling links and partial imports. Identical normalized imports are idempotent.
- Append manually evaluated test results; most recent result is determined by insertion ID, not potentially inaccurate clock ordering. The result note, timestamp and previous outcomes remain available. Results do not automatically pass after a requirement change.
- Distinguish traceability link coverage (linked criteria / total criteria) from pass rate, code coverage, or production suitability. Multiple cases per criterion are allowed; all must report pass for the criterion to pass.
- CSV formula-leading cells are prefixed by an apostrophe; JSON preserves data. Verify spreadsheet import behavior before opening untrusted text.

## Risks and limitations

| Risk | Current design | Residual |
| --- | --- | --- |
| stale acceptance evidence | explicit revision links; no inherited results | humans must create updated tests |
| missing links | foreign key validation and uncovered flags | completeness of requirements is not automated |
| misleading result | manual status and mandatory note; synthetic fixture disclosure | not authenticated or independently verified |
| unauthorized read/modify | offline local file | no encryption, identity, RBAC or tamper evidence |
| export misuse | reject overwrite, CSV formula mitigation | accumulated report can be large and include private text |

## Roadmap

1. Support source-system IDs and explicit change rationale.
2. Add change-request and reviewer approvals, account identity and audit controls.
3. Add adapters to import real test-run artifacts with verified provenance.
4. Add a diff-by-version matrix and a read-only dashboard.
5. Evaluate requirement quality and coverage workflow with authorized pilot teams; avoid confidential content in public repos.
6. Add retention and backups, tests for concurrency and migration.

## Business hypothesis and roles

A possible audience is junior business analysts, QA teams and small internal IT projects; value would be reduced ambiguity and visible coverage gaps. Established requirement and test-management ecosystems include Jira-based tools and TestRail; this CLI is not their substitute. Validate pain points and workflow with fictional exercises before commercializing. Costs, buyers, and revenue are unverified; this local prototype requires no paid service.

Demonstrated concepts: versioned requirements, acceptance criteria, relational integrity, test linkage, result history, and structured exports. A learning project is not evidence of professional enterprise QA ownership.

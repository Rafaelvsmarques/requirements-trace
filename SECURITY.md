# Security policy / Política de segurança

Use this project with synthetic or properly authorized and sanitized requirement descriptions. It has no network operations and stores local SQLite data and exported reports in plaintext. Do not submit customer documents, tokens, credentials or sensitive data.

Input JSON is size-bounded, validates key names, IDs, printable strings, array sizes and duplicate identifiers; SQL data is parameterized. Foreign-key and transaction checks prevent incomplete relationships. CSV formula-leading text is neutralized where possible; JSON is preferred for further automated processing. The user must still inspect exported data before opening or sharing it. Output files are created without overwriting existing files.

There is no authentication, access control, encrypted storage, digital signature, proof of actual test execution or forensic audit integrity. Protect local files with OS permissions; the user or administrator can alter them outside the application. Do not rely on the reported status as formal acceptance without human approval.

Em português: aplicação educativa local, sem autenticação, criptografia ou garantia de integridade forense. Não publique informações de clientes; proteja os arquivos locais e valide manualmente a evidência de teste.

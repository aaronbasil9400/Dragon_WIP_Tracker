# Agent instructions
Read README.txt, server.py and relevant index.html sections before editing. The repository is the source of truth; verify requirements against actual code and ask about conflicts.
## Workflow
1. Inspect current branch, requirements and affected code; identify risks and acceptance criteria.
2. Work on a dedicated feature or fix branch from current main. Keep changes small and avoid unrelated rewrites.
3. Implement and add regression tests using synthetic data only.
4. Run python -m py_compile server.py and python -m unittest discover -s tests if tests exist. Exercise affected HTTP endpoints and browser flows in an isolated temporary environment. Never run against live state. Report exact commands, results and untested paths.
5. Review diff for regressions, privacy, security and data integrity; open a PR with summary, tests, risks and rollback. Do not merge or deploy without owner approval.
## Architecture
Python standard-library HTTP server in server.py; standalone HTML/JS frontend in index.html; Windows launchers. Preserve zero-dependency local operation unless explicitly approved. Keep frontend and backend validation consistent. Preserve existing state compatibility, audit history and concurrent-write safety.
## Domain integrity
Treat imported system data and technician-entered operational status as separate concepts; do not silently overwrite technician updates. Verify existing station gating and failure routing against current code and owner requirements before changing them. Do not infer new test sequences from names alone.
## Privacy and security
Never commit real production data, identifiers, logs, credentials or internal network details. Use synthetic fixtures. Runtime files are not source code. Do not expose the server publicly or change hosting, authentication, data retention or repository visibility without explicit approval. Treat imported data as untrusted.
## Definition of done
Acceptance criteria met, tests executed or limitations stated, docs updated where needed, no runtime data in diff, PR ready for owner review.

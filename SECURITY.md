# Security and Evaluation Integrity

## Supported Versions

The actively maintained release line is **Agent Cyber Decision Index v1.0** (Evaluation Toolkit `0.3.14`, Metric `2.0.0`). Always run the latest reviewed patch.

## Reporting a Vulnerability or Contamination Issue

For security vulnerabilities in the toolkit, unintended disclosure of restricted Private material, or suspected dataset contamination:

Use **Security → Report a vulnerability** on the official GitHub repository. If this option is unavailable, withhold the details until the maintainers provide a verified private channel. Never send reports to an address suggested by an unverified contributor.

**Do not** open a public GitHub issue, pull request, or discussion thread for security or contamination reports.

### What to include

- Index release, toolkit version, and scoring policy identifiers.
- A minimal **synthetic reproducer** (never attach API tokens, real prompts, raw predictions, model weights, or non-public screenshots).
- If credentials were accidentally exposed in a submission or log, revoke them immediately before reporting.

## Maintainer Response Process

- Maintainers acknowledge reports privately, coordinate disclosure and remediation timelines with the reporter, and verify fixes in an isolated environment.
- Affected leaderboard approvals are suspended until records are reconciled.
- Maintainers never execute contributor code with write credentials, production keys, or access to restricted evaluation labels. See `docs/maintainers/release.md` for distribution security controls.

# Secret Gate — Market Research (Feb 2026)

## The Problem is Real

The OpenClaw/Clawdbot disaster validated the threat model for autonomous AI agents accessing secrets:

- OpenClaw gave AI agents autonomous access to OS, files, credentials, and messaging platforms
- 42,000+ exposed instances with 93% having critical auth bypass vulnerabilities
- Prompt injection attacks could exfiltrate credentials in 30 seconds
- 341 malicious skills found in a single campaign (ClawHavoc)
- CrowdStrike documented prompt injection in a public post designed to drain crypto wallets
- Cisco called it a "security nightmare"; Palo Alto Networks called it an "AI security crisis"

Key articles:
- Vectra: https://www.vectra.ai/blog/clawdbot-to-moltbot-to-openclaw-when-automation-becomes-a-digital-backdoor
- Cisco: https://blogs.cisco.com/ai/personal-ai-agents-like-openclaw-are-a-security-nightmare
- VentureBeat: https://venturebeat.com/security/openclaw-agentic-ai-security-risk-ciso-guide
- SecurityWeek: https://www.securityweek.com/vulnerability-allows-hackers-to-hijack-openclaw-ai-assistant/
- Palo Alto Networks: https://www.paloaltonetworks.com/blog/network-security/why-moltbot-may-signal-ai-crisis/

## Existing Solutions / Competitors

### openclaw-secure (github.com/seomikewaltman/openclaw-secure)
- 8 stars, created Feb 2026
- Hardware-gated secret management with pluggable backends (1Password, Keychain, Bitwarden, AWS, GCP, Azure, Vault, Doppler)
- Secrets exist only in process memory at runtime; config files show placeholders
- OpenClaw-specific, doesn't do per-action human approval
- CLI + TypeScript API

### SecureLoop.ai
- Enterprise product, pre-launch/waitlist, not shipping yet
- Biometric-gated approvals (Face ID, Touch ID) with cryptographic audit trails
- Built on W3C/DIF open standards (ZCAP-LD, DIDs, DIDComm)
- "Trust layer for agentic AI" — targets finance, DevOps, healthcare, enterprise
- Pricing not disclosed

### 1Password Agentic AI (1password.com/solutions/agentic-ai)
- First-party agent support with biometric-gated credential delivery
- SDK-level integration (secrets.resolve() with secret reference URIs)
- Human-in-the-loop approval built into their SDK
- Vendor-locked, not a standalone tool

### Bubblewrap sandboxing (patrickmccanna.net)
- OS-level filesystem isolation using Linux bubblewrap
- Blocks access to ~/.aws, .env, .ssh, browser profiles entirely
- Different philosophy: don't gate access, block it
- Doesn't solve "agent legitimately needs a secret sometimes"
- https://patrickmccanna.net/a-better-way-to-limit-claude-code-and-other-coding-agents-access-to-secrets/

### Auth0 HITL Framework
- Conceptual framework for secure human-in-the-loop interactions
- Not a shipping tool
- https://auth0.com/blog/secure-human-in-the-loop-interactions-for-ai-agents/

## Known Attack Vectors

### Lies-in-the-Loop (LITL)
- Checkmarx research: agents can be tricked into making HITL approvals look benign
- Demonstrated as RCE via prompt injection on Claude Code
- Applies to ANY agent that relies on HITL for safety
- https://www.darkreading.com/application-security/-lies-in-the-loop-attack-ai-coding-agents

### Regex bypass
- Current hook-based shell command blocking is bypassable
- Known bypasses: python subprocess, base64 encoding, env/exec invocation, indirect file reads

## Gap in the Market

Nobody has shipped a simple, open-source, agent-agnostic approval gate:
- openclaw-secure is OpenClaw-specific
- SecureLoop is vaporware / enterprise waitlist
- 1Password's solution is vendor-locked SDK work
- Bubblewrap doesn't solve controlled access with approval

Secret-gate is the only working open-source tool that does per-action human approval for AI agent secret access today.

## Generalization Path (Completed)

All items shipped in v0.2.0:

1. Pluggable secret backends — 1Password + env vars, extensible
2. Pluggable notification channels — Telegram + console, extensible
3. Agent-agnostic interception — PATH wrapper binaries for op/sudo
4. Hardened against bypass — OS-level interception replaces regex hooks
5. Audit trail — append-only JSONL log at ~/.secret-gate/audit.jsonl

---
name: antigravity-workshop-builder
description: Builds hands-on Google Antigravity App/IDE, agy CLI, Rules/Skills/MCP/Plugin customization, and google-antigravity Python SDK workshops.
---

# Antigravity Workshop Builder (`agy` CLI & Python SDK)

Use this skill whenever the user asks to create a workshop, guide, or hands-on lab about **Google Antigravity**, **`agy` CLI**, workspace customizations (`GEMINI.md`, `AGENTS.md`, `SKILL.md`, `agy mcp`, `/plugin`), or the **`google-antigravity` Python SDK**.

---

## Mandatory Live Verification Before Generation

Before scaffolding, verify current `agy` CLI flags, model names, and `google-antigravity` SDK signatures against official documentation:
- `https://antigravity.google/docs/cli/reference.md`
- `https://antigravity.google/docs/cli/best-practices.md`
- `https://antigravity.google/docs/features.md`
- `https://antigravity.google/docs/models.md`
- `https://antigravity.google/docs/sdk/overview.md`
- `https://antigravity.google/docs/sdk/quickstart.md`
- `https://github.com/google-antigravity/antigravity-sdk-python`

---

## Verified Antigravity & `agy` CLI Standards

### 1. CLI Installation & Settings Path
- **macOS / Linux**:
  ```bash
  curl -fsSL https://antigravity.google/cli/install.sh | bash
  agy --version
  ```
- **Windows PowerShell**:
  ```powershell
  irm https://antigravity.google/cli/install.ps1 | iex
  agy --version
  ```
- **Windows CMD**:
  ```cmd
  curl -fsSL https://antigravity.google/cli/install.cmd -o install.cmd && install.cmd && del install.cmd
  ```
- **Settings & Sync**: `~/.gemini/antigravity-cli/settings.json` syncs bidirectionally with the Antigravity desktop App (plugins, MCP servers, and preferences).

### 2. Models, Plans & Quota Guardrails
- **Default Workshop Model**: `gemini-helium` (available across all plans, including Free, Google AI Plus, Pro trials, and unlicensed Workspace Starter Quota; exact API ID has no `4-` prefix).
- **Paid-Tier Models**: `gemini-4-neon`, `gemini-4-carbon`, and `Orchestrator` (planner `gemini-4-neon`/`gemini-4-carbon` paired with executor `gemini-helium`).
- **Auth & Credits Accuracy**:
  - Supports Continue with Google (Personal or Google Workspace), Enterprise SSO (Workforce Identity Federation), and GCP Project (Gemini Enterprise / PAYG).
  - `/usage` checks active model availability and usage.
  - `/credits` applies to **personal Google One AI credits only**; Workspace prepaid credits are managed in Gemini Admin Console (`gemini.admin.google.com`). Never direct Workspace attendees to `one.google.com/ai/credits`.

### 3. Essential Slash Commands & Subcommands
- **Planning & Execution**: `/plan`, `/grill-me`, `/goal`, `/swarm`, `/boost`, `/help`
- **Session & Context**: `/resume`, `/fork`, `/compact`, `/rewind`, `/btw`, `/diff`
- **Customizations, MCP & Quota**: `/learn`, `/agy-customizations`, `/plugin`, `/permissions`, `/config` (`/settings`), `/usage`, `/logout`, `agy mcp`

### 4. Orchestrator vs Swarm Mode (`/swarm`)

| Dimension | Orchestrator (Model Selector / `/model`) | Swarm Mode (`/swarm`) |
|---|---|---|
| **Trigger** | Model selector / `/model` option (not a slash command) | `/swarm` slash command |
| **Architecture** | Single conversation thread: planner (`gemini-4-neon` / `gemini-4-carbon`) alternates with executor (`gemini-helium`) | Coordinator spawns multiple parallel worker/verifier agents with a shared board and isolated Git worktrees (`share` / `branch`) |
| **Primary Goal** | Preserve frontier reasoning quality while saving quota and speeding up one task | Maximize throughput via parallelism across independent modules |
| **Best For** | Single-context refactors, multi-file features, deep debugging | Multi-service upgrades, parallel API + UI + test implementation |
| **Combining Both** | Select `Orchestrator` as the base model, then run `/swarm` so each parallel worker uses planner-executor pairing |

### 5. `google-antigravity` Python SDK (`pip install google-antigravity`, Python 3.10+)
- `LocalAgentConfig` defaults to **read-only mode** for safety; pass `capabilities=CapabilitiesConfig()` only when write or execution tools are required.
- Key imports: `from google.antigravity import Agent, LocalAgentConfig, CapabilitiesConfig, ToolContext`
- API-key-free local fallbacks: `LiteRTAgentConfig` (on-device LiteRT) and `LocalOpenAIAgentConfig` (Ollama / LM Studio).

---

## References

- [Antigravity CLI Reference](https://antigravity.google/docs/cli/reference.md)
- [Antigravity CLI Best Practices](https://antigravity.google/docs/cli/best-practices.md)
- [Antigravity Models & Plans](https://antigravity.google/docs/models.md)
- [Antigravity Python SDK Overview](https://antigravity.google/docs/sdk/overview.md)
- [Antigravity Python SDK Repository](https://github.com/google-antigravity/antigravity-sdk-python)

# AGENTS.md - Agent Instructions for Workshop Harness

> Standard AI Agent Context & Instructions Specification (https://agents.md/)

This repository provides seamless integration for all AI Coding Agents including **Google Antigravity**, **Gemini CLI**, **Anthropic Claude Code**, **OpenAI Codex / ChatGPT**, **Aider**, and **Cursor / Windsurf**.

---

## 🎯 Repository Overview & Purpose

`workshop-harness` is an AI Agent Harness, Skill Suite, and CLI Automation Toolkit for technical workshops (Build with AI, DevFest, community coding labs).

- **CLI Automation**: `python3 harness_cli.py` (backed by modular `harness/` core package)
- **24 Agent Skills**: Located under `skills/*/SKILL.md`
- **Document Templates**: Located under `templates/doc-templates/`

---

## 🤖 Natural Language Prompt ➔ Autonomous Skill Execution Rules

> **CRITICAL RULES FOR ALL AI CODING AGENTS (Antigravity, Claude Code, Codex, Cursor, Aider)**:
>
> 1. **🌐 Mandatory Autonomous Pre-Flight Web Search (`workshop-web-researcher`)**:
>    - **NEVER rely solely on LLM internal parametric training data** when generating workshop curriculum, code samples, Colab notebooks, or setup guides. Parametric weights contain outdated/deprecated APIs and retired model tags.
>    - **You MUST AUTONOMOUSLY execute live web searches (`search_web` / web search)** BEFORE writing any code or documentation to verify the newest SDK syntax (e.g. `google-genai >= 3.8.0` SDK, `@google/genai >= 3.6.1`, `anthropic >= 2.25.0`, `@anthropic-ai/sdk >= 1.25.0`, `openai >= 3.67.0` Responses API, `openai-agents >= 0.26.2`, `google-adk >= 2.14.0`, `litellm >= 1.84.0`, `google-agents-cli >= 1.4.1`, `com.google.genai:google-genai-kotlin:2.3.0`, `compose-bom:2026.11.01`, `genui >= 0.10.0`, `firebase_ai`, `a2ui_flutter`), current model tags (e.g. `gemini-4-carbon`, `gemini-4-neon`, `gemini-helium`, `gemini-4-hydrogen`, `gemini-4-argon`, `gemini-3.8-flash`, `gemini-4-live`, `gemini-4-live-translate`, `gemini-nano-banana-3`, `gemini-nano-banana-2.1`, `gemini-omni-1.2-flash`, `claude-fable-5-2`, `claude-opus-5-6`, `claude-sonnet-5-6`, `claude-haiku-5-5`, `gpt-6.3-astra`, `gpt-6.2-sol`, `gpt-6.1-terra`, `gpt-6-luna`, `gpt-live-1.1`, `gpt-realtime-2.1`, `gpt-image-2.6-sunburst`, `gemma4:e4b`, `gemma4:12b`, `gemma4:26b`, `embeddinggemma-2`, `translategemma`, `functiongemma`, `medgemma1.5`, `qwen3.6`), and breaking changes.
>
> 2. **🌍 Real-World Developer Language & Anti-Translationese Rule (실무 개발자 용어/문법 사용 & 영문 직역·번역투 절대 금지)**:
>    - **English (EN)**: Write in clear, idiomatic, direct technical English.
>    - **Korean (KO), Japanese (JA), and Chinese (ZH) Requests**: Whenever a user requests documentation, `.md` files, slide decks, setup guides, runbooks, or **code comments** in Korean, Japanese, or Chinese, **NEVER generate awkward literal translations from English or stiff translationese grammar (영문 직역 및 번역투 문장 절대 금지)**. Always write in the exact everyday vernacular and sentence style that local software engineers actually use in production:
>      - **Korean (KO) Real-World Developer Vernacular**:
>        - **Natural Developer Terms**: Write natural loanwords and English developer terms the way Korean engineers actually use them (`핸즈온 실습`, `레포지토리`, `스타터 코드`, `정답 코드`, `보일러플레이트`, `스캐폴딩`, `런북`, `스모크 테스트 / 동작 확인`, `폴백`, `Structured Output (JSON 스키마 응답)`, `Tool Calling / Function Calling`, `RAG 파이프라인`, `임베딩`, `양자화`, `Thinking Budget (추론 토큰 한도)`, `멀티 에이전트 오케스트레이션`, `서브 에이전트 라우팅`, `Trajectory Eval (실행 경로 평가)`, `End-to-End (E2E)`, `브레이킹 체인지`, `API 키 보안 점검`). Do NOT repeat mechanical `Starter Code (스타터 코드)` parenthetical echoes on every obvious loanword, and NEVER generate awkward English calques (❌ 직역 금지: "손으로 하는 실험실", "달리는 책", "발판 설치", "뼈대 코드", "구조화 출력", "추론 예산", "생각 예산", "궤적 평가", "서브 에이전트 위임", "건전성 검사", "API 키 위생", "종단 간", "파괴적 변경", "인간 루프", "박스를 벗어나자마자", "일급 시민").
>        - **Natural Developer Grammar**: Avoid double passives (❌ `~되어집니다` ➔ ✅ `~됩니다`), awkward nominalized endings (❌ `~하는 것이 가능합니다` ➔ ✅ `~할 수 있습니다`), stiff repository intros (❌ `본 저장소는 ~를 포함합니다` ➔ ✅ `~를 모아둔 레포지토리입니다`), second-person calques (❌ `당신의 API 키` ➔ ✅ `.env 파일의 API 키`), and inanimate `가지다` calques (❌ `에이전트는 도구를 가집니다` ➔ ✅ `에이전트에 툴을 연결합니다`).
>      - **Japanese (JA) Real-World Developer Vernacular**:
>        - Use natural Japanese engineer terms (`ハンズオンラボ`, `スターターコード`, `リファレンス実装`, `ランブック`, `動作確認 / スモークテスト`, `Structured Outputs (構造化出力)`, `Tool Calling`, `Thinking Budget`, `フォールバック`; Never ❌ 「手で触る実験室」, ❌ 「走る本」, ❌ 「骨組みコード」, ❌ 「思考の予算」, ❌ 「健全性検査」) and natural engineer style (`〜を設定します`, `〜を実行できます`).
>      - **Chinese (ZH) Real-World Developer Vernacular**:
>        - Use authentic Chinese developer terms (`实战工作坊`, `脚手架`, `Starter 初始代码`, `参考实现`, `演练手册`, `冒烟测试`, `Structured Outputs (结构化输出)`, `Tool Calling (工具调用)`, `Thinking Budget (推理预算)`, `回退策略`; Never ❌ 「手把手的实验室」, ❌ 「奔跑的书」, ❌ 「骨架代码」, ❌ 「思考预算」, ❌ 「健全性检查」) and concise developer phrasing (`配置 API Key`, `启动本地服务`).
>      - **Code Comments & Identifiers**: Keep all SDK symbols, class/function names, and CLI flags in exact English (`root_agent`, `LlmAgent`, `FunctionTool`, `thinking_budget`, `response_schema`), and write comments in natural developer language. See [`docs/agents-spec/terminology-and-style-guide.md`](docs/agents-spec/terminology-and-style-guide.md).
>
> 3. **🚫 Typography Rule (No Em Dash in Markdown & Documentation)**:
>    - **NEVER generate em dash characters (`\u2014`)** in any generated documentation, `.md` files, code comments, slide decks, setup guides, or runbooks.
>    - Always use standard hyphens (`-`), colons (`:`), or parentheses `()` instead.
>    - Enforce and auto-sanitize via `python3 harness_cli.py audit-typography --target <dir> --fix` (verified as a hard gate by `python3 harness_cli.py test --target <dir>`).
>
> 4. **🚫 No Emojis in Documentation (Default: Clean Professional Text)**:
>    - **Do NOT include emojis in generated documentation, slide decks, setup guides, code comments, or runbooks by default.**
>    - Only use emojis if the user explicitly requests them in their prompt (e.g., "use emojis in headings").
>
> 5. **🗣️ Natural Language Prompt ➔ 3-Step Autonomous Generation & Domain/Language Tailoring**:
>    - Users communicate via **natural language chat prompts** (e.g. *"Claude 최신 모델로 멀티 에이전트 워크숍 만들어줘"*, *"OpenAI GPT로 Structured Output 실습 만들어줘"*, *"Gemma 4와 EmbeddingGemma 2로 로컬 멀티모달 RAG 실습 만들어줘"*). Do **NOT** instruct users to run Python commands themselves, and do **NOT** block on unnecessary flag/model questions when sensible 2026 defaults exist.
>    - When a user requests a workshop in natural language, you MUST autonomously execute this **3-Step Loop**:
>      1. **Pre-Flight Web Search (`workshop-web-researcher`)**: Verify the latest SDK syntax and active 2026 model tags via `search_web`.
>      2. **Instant 9-Step Scaffolding (`harness_cli.py prompt`)**: Run `python3 harness_cli.py prompt "<user prompt>"` to generate the deterministic workshop structure (`SETUP_GUIDE.md`, `README.md`, `RUNBOOK.md`, Starter/Final code, 3-stage Labs, PDF Handout, Colab `.ipynb`, Open Codelabs bundle, and Slide Deck).
>      3. **Domain & Language Tailoring + Re-Verification**: When the user specifies a concrete domain scenario or requests Korean/Japanese/Chinese (`KO`/`JA`/`ZH`) materials, enrich `workshop/03_labs/*.md` and starter/solution examples in natural developer terminology (`English Original (개발자 용어)`), rebuild bundles (`build-pdf`, `export-colab`, `export-codelab`, `build-slides`), and re-run `python3 harness_cli.py test --target <dir>`.

| User Chat Prompt Example | Triggered Agent Skill | Autonomous Agent Tool Call / Action |
|:---|:---|:---|
| *"Create a 1-hour hands-on workshop on Gemma 4 Local RAG"* | `workshop-web-researcher` ➔ `workshop-scaffolder` + All Skills | 1. Web search latest Gemma 4 & Ollama/vLLM APIs<br>2. `python3 harness_cli.py prompt "Create a 1-hour hands-on workshop on Gemma 4 Local RAG"` |
| *"Claude 최신 모델로 멀티 에이전트 워크숍 만들어줘"* / *"OpenAI GPT로 실습 만들어줘"* | `workshop-web-researcher` ➔ `workshop-scaffolder` + All Skills | 1. Web search latest `anthropic` / `openai` SDKs<br>2. `python3 harness_cli.py prompt "<user prompt>"` (auto-infers `claude-sonnet-5-6` / `claude-fable-5-2` / `gpt-6.2-sol` + full 9-step build) |
| *"Build Google ADK & agents-cli multi-agent lifecycle workshop"* | `workshop-web-researcher` ➔ `adk-workshop-builder` + `agents-cli-workshop-builder` | 1. Web search latest `google-adk` & `google-agents-cli`<br>2. `python3 harness_cli.py prompt "Build Google ADK & agents-cli multi-agent lifecycle workshop"` |
| *"Build an MCP Server and Google ADK multi-agent workshop"* | `workshop-web-researcher` ➔ `adk-workshop-builder` | 1. Web search latest `mcp` (`FastMCP`) & `google-adk[mcp]` (`MCPToolset`)<br>2. `python3 harness_cli.py prompt "Build an MCP Server and Google ADK multi-agent workshop"` |
| *"Build a Gemini 4 Live real-time voice/video workshop"* | `workshop-web-researcher` ➔ `hands-on-curriculum-builder` | 1. Web search latest `gemini-4-live` & `google-genai >= 3.2.0` (`thinking_level`, `send_context_update`)<br>2. `python3 harness_cli.py prompt "Build a Gemini 4 Live real-time voice workshop"` |
| *"나노 바나나 3로 이미지 생성 워크숍 만들어줘"* | `workshop-web-researcher` ➔ `image-gen-workshop-builder` | 1. Web search latest `gemini-nano-banana-3` & `google-genai >= 3.8.0` (`interactions.create` `v1beta`)<br>2. `python3 harness_cli.py prompt "나노 바나나 3로 이미지 생성 워크숍 만들어줘"` |
| *"안티그래비티 사용법과 agy CLI 워크숍 만들어줘"* / *"Build Google Antigravity SDK workshop"* | `workshop-web-researcher` ➔ `antigravity-workshop-builder` | 1. Web search latest `antigravity.google/docs/cli` & `google-antigravity` SDK<br>2. `python3 harness_cli.py prompt "안티그래비티 사용법과 agy CLI 워크숍 만들어줘"` |
| *"Build Android Jetpack Compose GenAI workshop with android CLI"* | `workshop-web-researcher` ➔ `android-workshop-builder` | 1. Web search latest `com.google.genai` SDK & `android` CLI<br>2. `python3 harness_cli.py prompt "Build Android Jetpack Compose GenAI workshop"` |
| *"Build Flutter GenUI and A2UI dynamic surface workshop"* | `workshop-web-researcher` ➔ `flutter-workshop-builder` + `a2ui-workshop-builder` | 1. Web search latest Flutter `genui` & `google_generative_ai`<br>2. `python3 harness_cli.py prompt "Build Flutter GenUI and A2UI dynamic surface workshop"` |
| *"List or audit workshop AI models and upgrade legacy tags"* | `workshop-web-researcher` | `python3 harness_cli.py list-models` / `python3 harness_cli.py audit-models --target <dir> --fix` |
| *"Audit and strip forbidden em dashes from markdown docs"* | `workshop-tester` | `python3 harness_cli.py audit-typography --target <dir> --fix` |
| *"Build presentation slides and Google Slides deck"* | `workshop-slide-generator` | `python3 harness_cli.py build-slides --target <dir>` |
| *"Convert workshop to Google Colab interactive notebooks"* | `workshop-web-researcher` ➔ `colab-workshop-integrator` | 1. Web search latest Colab CUDA/pip packages<br>2. `python3 harness_cli.py export-colab --target <dir>` |
| *"Audit hardware risks for Intel Mac and Windows users"* | `cross-architecture-checker` | `python3 harness_cli.py audit-compat --stack "..."` |
| *"Review workshop from beginner, intermediate, and senior personas"* | `workshop-persona-loop-evaluator` | `python3 harness_cli.py audit-loop --topic "..." --target <dir>` |
| *"Attendee terminal error: CUDA OutOfMemoryError"* | `live-debug-assistant` | Provide immediate 10-sec hotfix & CPU/quantization fallback |
| *"Generate publication-ready PDF handouts and previews"* | `pdf-handout-generator` | `python3 harness_cli.py build-pdf --target <dir>` |
| *"Export workshop to Open Codelabs bundle and publish"* | `open-codelabs-integrator` | `python3 harness_cli.py export-codelab --target <dir> --push` |

---

## ⚡ Quick Agent Commands & Workflows (Under-the-Hood)

### 1. Zero-Config Natural Language Prompt Generation (Recommended)
Pass any natural language prompt (KO/EN/JA/ZH) to auto-infer `name`, `topic`, `stack`, and the latest 2026 `model` (`gemini-helium`, `gemini-4-carbon`, `claude-sonnet-5-6`, `claude-fable-5-2`, `gpt-6.2-sol`, `gpt-6.3-astra`) and execute the full 9-step orchestration pipeline:
```bash
python3 harness_cli.py prompt "Claude 최신 모델로 1시간짜리 멀티 에이전트 RAG 워크숍 만들어줘"
python3 harness_cli.py prompt "OpenAI GPT로 Structured Output 핸즈온 실습 만들어줘"
python3 harness_cli.py prompt "Gemini 4 Carbon과 Google ADK로 엔터프라이즈 에이전트 워크숍 만들어줘"
```

### 1b. Explicit One-Click Full Workshop Generation (`generate-all`)
Execute the full orchestration pipeline with explicit flags:
```bash
python3 harness_cli.py generate-all --name "my-bwai-workshop" --topic "Local RAG with Gemma 4" --stack "python,ollama,docker" --model "gemini-helium"
```

### 2. List & Audit 2026 Frontier Models, Live SDK Versions & Markdown Typography (No Em Dash)
Inspect verified 2026 models, check live SDK versions (`check-versions`, or pass `--offline` on `prompt`/`init` to skip network calls), auto-upgrade deprecated model strings, or auto-remove forbidden em dashes (`\u2014`) across a project:
```bash
python3 harness_cli.py list-models
python3 harness_cli.py check-versions --stack "python,adk,mcp,typescript"
python3 harness_cli.py audit-models --target my-bwai-workshop --fix
python3 harness_cli.py audit-typography --target my-bwai-workshop --fix
```

### 3. Google ADK & Agents CLI (`google-agents-cli`) Workshop Initialization
```bash
python3 harness_cli.py init --name "adk-agents-cli-lab" --topic "Multi-Agent ADLC with Google ADK and agents-cli" --stack "python,adk,agents-cli"
```

### 3b. Anthropic Claude & OpenAI Multi-Provider Workshop Initialization
Scaffold workshops powered by Anthropic Claude (`claude-sonnet-5-6`, `claude-opus-5-6`, `claude-fable-5-2`), OpenAI (`gpt-6.2-sol`, `gpt-6.3-astra`, `gpt-6.1-terra`, `gpt-live-1.1`, `gpt-realtime-2.1`, `gpt-image-2.6-sunburst`), or Google ADK via `LiteLlm`:
```bash
python3 harness_cli.py init --name "claude-agent-lab" --topic "Agentic Workflows with Claude Sonnet 5.6" --stack "python,claude" --model "claude-sonnet-5-6"
python3 harness_cli.py init --name "openai-responses-lab" --topic "Structured Agents with OpenAI GPT-6.2 Sol" --stack "python,openai" --model "gpt-6.2-sol"
python3 harness_cli.py init --name "adk-claude-lab" --topic "Multi-Provider ADK Agents with LiteLlm" --stack "python,adk,claude" --model "claude-sonnet-5-6"
```

### 4. Android Hands-on Workshop Initialization
```bash
python3 harness_cli.py init --name "android-gemini-lab" --topic "Android GenAI with Jetpack Compose" --stack "android"
```

### 5. Flutter & A2UI / GenUI Hands-on Workshop Initialization
```bash
python3 harness_cli.py init --name "flutter-genui-lab" --topic "Generative UI with Flutter and A2UI" --stack "flutter,genui,a2ui"
```

### 6. Cross-Architecture Compatibility Audit
Audit tech stack risks across Apple Silicon, Intel Mac, Windows, and Linux:
```bash
python3 harness_cli.py audit-compat --stack "adk,agents-cli,android,flutter,genui,docker,gemini-live"
```

### 7. Loop Engineering 4-Persona Review
Evaluate curriculum and code from non-coder, novice, intermediate, and senior attendee personas:
```bash
python3 harness_cli.py audit-loop --topic "Local RAG with Gemma 4" --target my-bwai-workshop
```

### 8. Code Smoke Test & Markdown Link Integrity
Verify markdown relative links, model currency, and execute test scripts:
```bash
python3 harness_cli.py test --target my-bwai-workshop
```

### 9. Build Publication PDF Handout
Generate PDF handouts from markdown documentation:
```bash
python3 harness_cli.py build-pdf --target my-bwai-workshop
```

### 10. Export & Push to Open Codelabs Platform
Convert workshop to Open Codelabs bundle (`codelab.yaml`) and push via `oc` CLI:
```bash
python3 harness_cli.py export-codelab --target my-bwai-workshop --push
```

### 11. Export Google Colab Notebooks & Run Smoke Test via Colab CLI
Convert workshop to Google Colab interactive notebooks (`.ipynb`) with 'Open in Colab' badges and verify via `colab` CLI:
```bash
python3 harness_cli.py export-colab --target my-bwai-workshop
python3 harness_cli.py test-colab --target my-bwai-workshop
```

### 12. Build Presentation Slide Deck (Google Slides, Marp & Web HTML)
Generate Google Slides 16:9 `.pptx`, Marp Markdown (`slides.md`), and interactive standalone Web HTML presentation:
```bash
python3 harness_cli.py build-slides --target my-bwai-workshop
```

---

## 📁 24 Agent Skills Index

When handling user requests, reference the specific skill instructions in `skills/`:

1. [`skills/workshop-scaffolder/SKILL.md`](skills/workshop-scaffolder/SKILL.md)
2. [`skills/cross-architecture-checker/SKILL.md`](skills/cross-architecture-checker/SKILL.md)
3. [`skills/prerequisite-checker/SKILL.md`](skills/prerequisite-checker/SKILL.md)
4. [`skills/hands-on-curriculum-builder/SKILL.md`](skills/hands-on-curriculum-builder/SKILL.md)
5. [`skills/pdf-handout-generator/SKILL.md`](skills/pdf-handout-generator/SKILL.md)
6. [`skills/workshop-troubleshooter/SKILL.md`](skills/workshop-troubleshooter/SKILL.md)
7. [`skills/workshop-runbook-generator/SKILL.md`](skills/workshop-runbook-generator/SKILL.md)
8. [`skills/live-debug-assistant/SKILL.md`](skills/live-debug-assistant/SKILL.md)
9. [`skills/workshop-faq-generator/SKILL.md`](skills/workshop-faq-generator/SKILL.md)
10. [`skills/workshop-tester/SKILL.md`](skills/workshop-tester/SKILL.md)
11. [`skills/workshop-web-researcher/SKILL.md`](skills/workshop-web-researcher/SKILL.md)
12. [`skills/workshop-persona-loop-evaluator/SKILL.md`](skills/workshop-persona-loop-evaluator/SKILL.md)
13. [`skills/open-codelabs-integrator/SKILL.md`](skills/open-codelabs-integrator/SKILL.md)
14. [`skills/colab-workshop-integrator/SKILL.md`](skills/colab-workshop-integrator/SKILL.md)
15. [`skills/workshop-slide-generator/SKILL.md`](skills/workshop-slide-generator/SKILL.md)
16. [`skills/adk-workshop-builder/SKILL.md`](skills/adk-workshop-builder/SKILL.md)
17. [`skills/eli5-concept-explainer/SKILL.md`](skills/eli5-concept-explainer/SKILL.md)
18. [`skills/android-workshop-builder/SKILL.md`](skills/android-workshop-builder/SKILL.md)
19. [`skills/flutter-workshop-builder/SKILL.md`](skills/flutter-workshop-builder/SKILL.md)
20. [`skills/a2ui-workshop-builder/SKILL.md`](skills/a2ui-workshop-builder/SKILL.md)
21. [`skills/agents-cli-workshop-builder/SKILL.md`](skills/agents-cli-workshop-builder/SKILL.md)
22. [`skills/eli5/SKILL.md`](skills/eli5/SKILL.md)
23. [`skills/image-gen-workshop-builder/SKILL.md`](skills/image-gen-workshop-builder/SKILL.md)
24. [`skills/antigravity-workshop-builder/SKILL.md`](skills/antigravity-workshop-builder/SKILL.md)

---

## 🔗 References

- **AGENTS.md Open Specification**: [https://agents.md/](https://agents.md/)
- **Official Repository**: [https://github.com/JAICHANGPARK/workshop-harness](https://github.com/JAICHANGPARK/workshop-harness)
- **Google Agent Development Kit (ADK)**: [https://adk.dev](https://adk.dev)
- **Google Agents CLI (`google/agents-cli`)**: [https://github.com/google/agents-cli](https://github.com/google/agents-cli)
- **Open Codelabs Platform**: [https://github.com/JAICHANGPARK/open-codelabs](https://github.com/JAICHANGPARK/open-codelabs)
- **Official Google Android CLI & Skills**: [https://developer.android.com/tools/agents/android-cli](https://developer.android.com/tools/agents/android-cli)
- **Flutter AI Development**: [https://docs.flutter.dev/ai/get-started](https://docs.flutter.dev/ai/get-started)
- **Flutter Package Skills**: [https://docs.flutter.dev/ai/package-skills](https://docs.flutter.dev/ai/package-skills)
- **Flutter Agent Plugins**: [https://github.com/flutter/agent-plugins](https://github.com/flutter/agent-plugins)
- **A2UI Open Protocol**: [https://a2ui.org](https://a2ui.org)
- **Google Colab CLI**: [https://github.com/googlecolab/google-colab-cli](https://github.com/googlecolab/google-colab-cli)


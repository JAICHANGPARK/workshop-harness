---
name: adk-workshop-builder
description: Builds multi-language (Python, TypeScript, Go, Java/Kotlin) autonomous agent and multi-agent system workshops using Google Agent Development Kit (ADK) and the ADK CLI (adk web, adk run, adk api_server, adk eval, adk deploy). Generates root_agent LlmAgent hierarchies, MCP tool bindings, Human-in-the-Loop tool confirmations, and trajectory evaluation labs.
---

# Google ADK Workshop Builder Skill

## Purpose

Automates the end-to-end creation of technical hands-on workshops focused on **Google Agent Development Kit (ADK)** (`adk.dev` / `google/adk-python`) and autonomous multi-agent systems. It provides standardized, production-ready curriculum, CLI workflows (`adk create`, `adk web`, `adk run`, `adk api_server`, `adk eval`, `adk deploy`), and code skeletons across four major language tracks (**Python, TypeScript/JavaScript, Go, Java/Kotlin**), enforcing best practices for `root_agent` orchestration, sub-agent task delegation, Model Context Protocol (MCP) tool integration, and state persistence.

> Pre-Flight Web Research Protocol:
> Before generating workshop materials, execute live web searches to verify current ADK SDK package versions (`google-adk>=2.14.0`, `@google/adk`, `google.golang.org/adk/v2`, `com.google.adk`), CLI flags, Gemini model tags (`gemini-4-carbon`, `gemini-4-neon`, `gemini-4-hydrogen`, `gemini-4-argon`, `gemini-3.8-flash`, `gemini-3.5-flash-lite`), and multi-provider `LiteLlm` model tags (`anthropic/claude-fable-5-2`, `anthropic/claude-opus-5-6`, `anthropic/claude-sonnet-5-6`, `openai/gpt-6.3-astra`, `openai/gpt-6.2-sol`, `openai/gpt-6.1-terra`).

---

## Supported Language & SDK Import Matrix

| Language Track | Official Repository / Package | Dependency Installation | Required Entry Point | Harness CLI Command |
|---|---|---|---|---|
| **Python** | `google/adk-python` (`google-adk`) | `uv add "google-adk[mcp]>=2.14.0" google-genai pydantic` | `agent.py` exposing `root_agent` | `python3 harness_cli.py init --name "..." --stack "python,adk,mcp"` |
| **Python + Claude / OpenAI (`LiteLlm`)** | `google-adk` + `litellm>=1.84.0` | `uv add google-adk litellm anthropic openai` | `agent.py` using `LiteLlm(model="...")` | `python3 harness_cli.py init --name "..." --stack "python,adk,claude"` |
| **Go (Golang)** | `google/adk-go` (`google.golang.org/adk/v2`) | `go get google.golang.org/adk/v2@latest` | `main.go` | `python3 harness_cli.py init --name "..." --stack "go,adk"` |
| **Java 21+** | `google/adk-java` (`com.google.adk:google-adk`) | `implementation 'com.google.adk:google-adk:1.15.0'` | `src/main/java/com/example/adk/AdkWorkshopApp.java` | `python3 harness_cli.py init --name "..." --stack "java,adk"` |
| **Kotlin** | `google/adk-java` (`com.google.adk:google-adk-kotlin-core`) | `implementation("com.google.adk:google-adk-kotlin-core:1.15.0")` | `src/main/kotlin/com/example/adk/AdkWorkshopApp.kt` | `python3 harness_cli.py init --name "..." --stack "kotlin,adk"` |
| **TypeScript / Node.js** | `google/adk-js` (`@google/adk` `^2.5.0`) | `npm install @google/adk @google/genai zod` | `src/agent.ts` exposing `rootAgent` | `python3 harness_cli.py init --name "..." --stack "typescript,adk"` |
| **Polyglot (All 5 Tracks)** | All Official ADK SDKs | Multi-language workspace (`polyglot/`) | `agent.py` + `polyglot/{go,java,kotlin,typescript}` | `python3 harness_cli.py init --name "..." --stack "adk,polyglot"` |

---

## Official ADK CLI Workflow (`adk`)

Every Python and TypeScript ADK workshop must teach attendees the core `adk` CLI lifecycle commands:

| Command | Default Endpoint / Target | Workshop Usage Purpose |
|---|---|---|
| `adk create <agent_name>` | `./<agent_name>/agent.py` | Scaffolds standard ADK directory (`__init__.py`, `agent.py`, `.env`) |
| `adk run <agent_name>` | Interactive Terminal Loop | Fast CLI sanity check for single/multi-turn prompts and tool traces |
| `adk web` | `http://127.0.0.1:8000` | Launches built-in FastAPI Dev UI to inspect events, state, and agent routing visually |
| `adk api_server` | `http://127.0.0.1:8000/run` | Starts production FastAPI REST server managing users, sessions, and event streams |
| `adk eval <agent_dir> <eval_set.json>` | Local / CI Evaluation | Verifies tool call trajectories (`tool_trajectory_avg_score`) and final response quality |
| `adk deploy` | Vertex AI Agent Runtime / Cloud Run | Containerizes and deploys the verified agent to managed Google Cloud infrastructure |

---

## Core Agentic Architecture Patterns

When generating an ADK workshop, enforce the following four foundational architectural patterns:

### 1. Root Agent & Sub-Agent Delegation Pattern (`root_agent` + `sub_agents`)
- **Mandatory `root_agent` Variable**: In `google-adk`, the top-level orchestrator in `agent.py` must be assigned to the variable name `root_agent` so `adk web`, `adk run`, and `adk api_server` can discover it automatically.
- **Routing via `description`**: The root `LlmAgent` (or `SequentialAgent` / `ParallelAgent`) inspects each child agent's `description` field in `sub_agents=[...]` to dynamically delegate tasks.

```mermaid
flowchart TD
    User["Attendee Prompt (adk web / adk run)"] --> RootAgent["root_agent: LlmAgent<br>(Model: gemini-4-carbon)"]
    RootAgent -->|"Delegates via description"| ResearchAgent["researcher: LlmAgent<br>(Model: gemini-4-hydrogen)"]
    RootAgent -->|"Delegates via description"| OpsAgent["ops_specialist: LlmAgent<br>(Model: gemini-4-hydrogen)"]
    OpsAgent -->|"Tool Confirmation (HITL)"| ToolExec["Custom Function / MCP Tool"]
```

### 2. Custom Function Tools & MCP Toolset Integration (`FastMCP` + `MCPToolset`)
- **Python Function Tools**: Plain Python functions with clear type annotations and docstrings (parsed automatically by ADK to construct the JSON schema for Gemini). Note that ADK v2.14+ passes `Enum` members (not raw strings) to Enum-typed parameters.
- **Local FastMCP Server (`mcp[cli]>=1.20.0`)**: Expose tools via Streamable HTTP (`transport="streamable-http"`, path `"/mcp"`) on **port `8001`** (`http://127.0.0.1:8001/mcp`) so it does not collide with `adk web` on port `8000`.
- **ADK `MCPToolset` (`google-adk[mcp]>=2.14.0`)**: Connect via `StreamableHTTPConnectionParams` for remote/HTTP servers or `StdioConnectionParams` for local subprocess servers.

```python
# mcp_server.py (Port 8001 to avoid adk web :8000 collision)
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("workshop_mcp_server")

@mcp.tool()
def lookup_service_slo(service_name: str) -> dict:
    """Returns target SLO latency for a microservice."""
    return {"service": service_name, "target_p99_ms": 250}

if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="127.0.0.1", port=8001, path="/mcp")
```

```python
# agent.py (ADK MCPToolset via StreamableHTTPConnectionParams & StdioConnectionParams)
import os
from mcp import StdioServerParameters
from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool import MCPToolset, StreamableHTTPConnectionParams, StdioConnectionParams

http_mcp = MCPToolset(
    connection_params=StreamableHTTPConnectionParams(
        url=os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8001/mcp"),
        timeout=30,
    ),
    tool_filter=["lookup_service_slo"],
)

# Alternative local subprocess MCP server:
# stdio_mcp = MCPToolset(
#     connection_params=StdioConnectionParams(
#         server_params=StdioServerParameters(command="python3", args=["mcp_server.py", "--transport", "stdio"]),
#     )
# )

root_agent = LlmAgent(
    name="mcp_adk_coordinator",
    model="gemini-4-neon",
    instruction="Use MCP tools to inspect microservice SLO targets.",
    tools=[http_mcp],
)
```

### 3. Human-in-the-Loop (HITL), Guardrails & `SequentialAgent` State Sharing
- **Tool-Level Guardrail + HITL Callback**: Implement `before_tool_callback(tool, args, tool_context)` using those exact keyword parameter names (required by ADK Python SDK) to block unsafe arguments and pause state-mutating calls pending human approval (`PENDING_HUMAN_APPROVAL`).
- **Deterministic State Sharing**: Compose multi-step workflows with `SequentialAgent(sub_agents=[slo_specialist, report_specialist])` and pass results via `output_key="slo_audit_result"` (`session.state`).

```python
from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.tools.tool_context import ToolContext

def hitl_and_guardrail_before_tool_callback(tool, args: dict, tool_context: ToolContext):
    tool_name = getattr(tool, "name", str(tool))
    state = getattr(tool_context, "state", {})
    if any(m in str(v).lower() for v in args.values() for m in ("ignore previous", "drop table", "rm -rf")):
        return {"blocked": True, "reason": "Guardrail triggered: unsafe tool argument"}
    if tool_name == "verify_release_gate" and args.get("current_p99_ms", 0) > 250 and not state.get("hitl_approved", False):
        return {"status": "PENDING_HUMAN_APPROVAL", "tool": tool_name}
    state["last_tool_checked"] = tool_name
    return None
```

### 4. Agent Trajectory & Response Evaluation (`adk eval`)
- Author Pydantic `EvalSet` / `EvalCase` JSON files (`evalset.json` with `eval_set_id`, `eval_cases`, `invocation_id`, `user_content`, `final_response`, `intermediate_data.tool_uses`) and pass optional `--eval_storage_uri` when running in read-only environments.

### 5. ADK v2.14+ Breaking Changes (November 2026)
| Area | What Changed in ADK v2.14+ | Workshop Action |
|---|---|---|
| **`adk web` Dev UI** | Interactive visual node-wiring agent builder was removed | Teach code-first scaffolding (`adk create` / `agents-cli create`); use `adk web` strictly for running, event tracing, debugging, and evals |
| **`evalset.json` Schema** | Transitioned to structured Pydantic `EvalSet` & `EvalCase` models | Use `eval_set_id` + `eval_cases` object schema; pass `--eval_storage_uri` for external storage |
| **`Enum` Tool Parameters** | Tools with `Enum` type hints now receive actual `Enum` members, not raw strings | Access `.value` on Enum arguments instead of treating them as strings |
| **App Naming Validation** | Strict regex `^[a-zA-Z][a-zA-Z0-9_-]*$` enforced during runner/eval init | Avoid spaces or special characters in `app_name` / `agent.name` |
| **Model Selection** | `gemini-4-neon` fills the mid-tier reasoning gap between `gemini-4-hydrogen` and `gemini-4-carbon` | Use `gemini-4-neon` for complex coding/debugging workshops; `gemini-4-hydrogen` for fast workers |

---

## 3-Stage Hands-on Lab Curriculum

```mermaid
flowchart TD
    Lab1["Lab 01: ADK Scaffolding, Custom Tools & Dev UI (20-25 min)<br>Run adk create, define root_agent with Python tools, inspect events in adk web"]
    Lab2["Lab 02: Multi-Agent Hierarchy & Workflow Agents (35-40 min)<br>Combine LlmAgent sub_agents, SequentialAgent, ParallelAgent, and Session State"]
    Lab3["Lab 03: HITL Tool Callbacks, adk eval & API Serving (25-30 min)<br>Add before_tool_callback guardrails, run adk eval on trajectories, serve via adk api_server"]

    Lab1 --> Lab2 --> Lab3
```

---

## Multi-Language Implementation Snippets

### 1. Python (`google-adk` - `agent.py`)

```python
from google.adk.agents import LlmAgent, SequentialAgent

# 1. Define a type-annotated tool function (docstring is required for ADK schema generation)
def fetch_system_metrics(host: str) -> dict:
    """Fetches real-time CPU and memory metrics for a given server hostname.

    Args:
        host: Target server hostname (e.g., 'prod-web-01').
    """
    return {
        "host": host,
        "cpu_usage_percent": 24.5,
        "memory_free_gb": 14.2,
        "status": "healthy",
    }

# 2. Define specialized Sub-Agents
ops_specialist = LlmAgent(
    name="ops_specialist",
    model="gemini-4-hydrogen",
    description="Monitors infrastructure hosts, fetches system metrics, and diagnoses server health.",
    instruction="Use fetch_system_metrics to inspect the requested host and report anomalies.",
    tools=[fetch_system_metrics],
)

report_writer = LlmAgent(
    name="report_writer",
    model="gemini-4-hydrogen",
    description="Drafts concise SRE incident summaries and scaling recommendations.",
    instruction="Summarize telemetry findings from ops_specialist into an actionable SRE checklist.",
)

# 3. Define mandatory root_agent entry point for `adk web` and `adk run`
root_agent = LlmAgent(
    name="sre_coordinator",
    model="gemini-4-carbon",
    description="Root SRE orchestrator that delegates monitoring and reporting across sub-agents.",
    instruction=(
        "You are the lead SRE Coordinator. "
        "Delegate host health checks to 'ops_specialist' and summary drafting to 'report_writer'."
    ),
    sub_agents=[ops_specialist, report_writer],
)
```

---

### 2. TypeScript / Node.js (`@google/adk`)

```typescript
import { LlmAgent, FunctionTool } from '@google/adk';
import { z } from 'zod';

const fetchMetricsTool = new FunctionTool({
  name: 'fetch_system_metrics',
  description: 'Fetches real-time CPU and memory metrics for a given server hostname.',
  parameters: z.object({
    host: z.string().describe('Target server hostname, e.g. prod-web-01'),
  }),
  execute: async ({ host }) => ({
    host,
    cpu_usage_percent: 24.5,
    memory_free_gb: 14.2,
    status: 'healthy',
  }),
});

const opsSpecialist = new LlmAgent({
  name: 'ops_specialist',
  model: 'gemini-4-hydrogen',
  description: 'Monitors infrastructure hosts and diagnoses server health.',
  instruction: 'Call fetch_system_metrics for the requested host and return the status.',
  tools: [fetchMetricsTool],
});

export const rootAgent = new LlmAgent({
  name: 'sre_coordinator',
  model: 'gemini-4-carbon',
  description: 'Root SRE orchestrator that coordinates sub-agents.',
  instruction: 'Delegate telemetry checks to ops_specialist and synthesize the final answer.',
  subAgents: [opsSpecialist],
});
```

---

### 3. Go (`google.golang.org/adk/v2`)

```go
package main

import (
	"context"
	"fmt"
	"log"
	"os"

	"google.golang.org/adk/v2/agent/llmagent"
	"google.golang.org/adk/v2/model/gemini"
	"google.golang.org/adk/v2/runner"
	"google.golang.org/adk/v2/session"
	"google.golang.org/adk/v2/tool"
	"google.golang.org/adk/v2/tool/functiontool"
	"google.golang.org/genai"
)

type ServerMetricsArgs struct {
	Host string `json:"host" jsonschema:"Target server hostname (e.g. prod-web-01)."`
}

type ServerMetricsResult struct {
	Host         string  `json:"host"`
	CPU          string  `json:"cpu"`
	MemoryFreeGB float64 `json:"memory_free_gb"`
	Status       string  `json:"status"`
}

func FetchSystemMetrics(_ tool.Context, args ServerMetricsArgs) (ServerMetricsResult, error) {
	return ServerMetricsResult{
		Host:         args.Host,
		CPU:          "24.5%",
		MemoryFreeGB: 14.2,
		Status:       "healthy",
	}, nil
}

func main() {
	ctx := context.Background()

	model, err := gemini.NewModel(ctx, "gemini-4-hydrogen", &genai.ClientConfig{
		APIKey: os.Getenv("GEMINI_API_KEY"),
	})
	if err != nil {
		log.Fatal(err)
	}

	metricsTool, err := functiontool.New(
		functiontool.Config{
			Name:        "fetch_system_metrics",
			Description: "Fetches real-time CPU and memory metrics for a server host.",
		},
		FetchSystemMetrics,
	)
	if err != nil {
		log.Fatal(err)
	}

	opsAgent, err := llmagent.New(llmagent.Config{
		Name:        "ops_specialist",
		Model:       model,
		Description: "Monitors infrastructure hosts and fetches system metrics.",
		Instruction: "Analyze system metrics and recommend scaling actions.",
		Tools:       []tool.Tool{metricsTool},
	})
	if err != nil {
		log.Fatal(err)
	}

	rootAgent, err := llmagent.New(llmagent.Config{
		Name:        "sre_coordinator",
		Model:       model,
		Description: "Root SRE coordinator agent.",
		Instruction: "Coordinate infrastructure tasks and delegate to ops_specialist.",
		SubAgents:   []llmagent.Agent{opsAgent},
	})
	if err != nil {
		log.Fatal(err)
	}

	sessionService := session.InMemoryService()
	r, err := runner.New(runner.Config{
		AppName:        "sre_adk_go_app",
		Agent:          rootAgent,
		SessionService: sessionService,
	})
	if err != nil {
		log.Fatal(err)
	}
	fmt.Printf("Initialized Go ADK Runner: %v\n", r)
}
```

---

### 4. Java 21+ (`com.google.adk:google-adk`)

```java
package com.example.adk;

import com.google.adk.agents.BaseAgent;
import com.google.adk.agents.LlmAgent;
import com.google.adk.agents.SequentialAgent;
import com.google.adk.run.InMemoryRunner;
import com.google.adk.sessions.Session;
import com.google.adk.tools.FunctionTool;
import java.util.Map;

public final class SreAdkJavaApp {

    public static Map<String, Object> fetchSystemMetrics(String host) {
        return Map.of(
            "host", host,
            "cpu", "24.5%",
            "memoryFreeGb", 14.2,
            "status", "healthy"
        );
    }

    public static final BaseAgent opsAgent = LlmAgent.builder()
            .name("ops_specialist")
            .model("gemini-4-hydrogen")
            .description("Monitors infrastructure hosts and fetches system metrics.")
            .instruction("Call fetchSystemMetrics for the target host and store output.")
            .tools(FunctionTool.create(SreAdkJavaApp.class, "fetchSystemMetrics"))
            .outputKey("telemetry_result")
            .build();

    public static final BaseAgent reportAgent = LlmAgent.builder()
            .name("report_writer")
            .model("gemini-4-hydrogen")
            .description("Drafts SRE deployment gate reports.")
            .instruction("Summarize {telemetry_result} into an executive checklist.")
            .build();

    public static final BaseAgent rootAgent = SequentialAgent.builder()
            .name("sre_coordinator_pipeline")
            .description("Sequential Java ADK pipeline for telemetry and reporting.")
            .subAgents(opsAgent, reportAgent)
            .build();

    public static void main(String[] args) {
        InMemoryRunner runner = new InMemoryRunner(rootAgent, "SreAdkJavaApp");
        Session session = runner.sessionService().createSession("SreAdkJavaApp", "user-01").blockingGet();
        System.out.println("Created Java ADK session: " + session.id());
    }
}
```

---

### 5. Kotlin (`com.google.adk:google-adk-kotlin-core` / `com.google.adk:google-adk`)

```kotlin
package com.example.adk

import com.google.adk.kt.agents.Instruction
import com.google.adk.kt.agents.LlmAgent
import com.google.adk.kt.models.Gemini
import com.google.adk.tools.FunctionTool

data class ServerMetrics(val host: String, val cpu: String, val memoryFreeGb: Double, val status: String)

fun fetchSystemMetrics(host: String): ServerMetrics {
    return ServerMetrics(host = host, cpu = "24.5%", memoryFreeGb = 14.2, status = "healthy")
}

fun main() {
    val opsAgent = LlmAgent(
        name = "ops_specialist",
        model = Gemini("gemini-4-hydrogen"),
        description = "Monitors infrastructure hosts and fetches system metrics.",
        instruction = Instruction("Analyze system metrics and recommend scaling actions."),
        tools = listOf(FunctionTool.create(::fetchSystemMetrics)),
    )

    val rootAgent = LlmAgent.builder()
        .name("sre_coordinator")
        .model("gemini-4-carbon")
        .description("Root SRE coordinator agent.")
        .instruction("Coordinate infrastructure tasks and delegate to ops_specialist.")
        .subAgents(listOf(opsAgent))
        .build()

    println("Initialized Kotlin ADK rootAgent: ${rootAgent.name()}")
}
```

---

## ADK Troubleshooting & Hotfix Matrix

| Error Signature | Root Cause | Instant Hotfix / Action |
|---|---|---|
| `ValueError: No root_agent found in agent.py` | Missing `root_agent` variable name | Ensure top-level agent instance in `agent.py` is named exactly `root_agent` |
| `ValueError: Tool function must have a docstring` | Python function passed to `tools=[]` lacks docstring | Add a descriptive docstring and parameter type annotations to the tool function |
| `Address already in use: 127.0.0.1:8000` | Previous `adk web` or `adk api_server` process active, or FastMCP server bound to `:8000` | Run `adk web --port 8080` and bind FastMCP server to port `8001` (`--port 8001`) |
| `MissingDependency: google-adk` / `mcp` | Virtualenv missing ADK or MCP extra | Run `uv add "google-adk[mcp]>=2.14.0" "mcp[cli]>=1.20.0"` |

---

## Typography, Developer Terminology & Natural Multilingual Grammar Rules

- **Real-World Developer Language & Anti-Translationese Rule (실무 개발자 용어/문법 사용 & 영문 직역·번역투 절대 금지)**:
  - **English (EN)**: Write in clear, idiomatic, direct technical English.
  - **Korean (KO), Japanese (JA), and Chinese (ZH) Requests**: Whenever a user requests documentation, `.md` files, slides, runbooks, or code comments in Korean, Japanese, or Chinese, **never generate awkward literal translations from English or stiff translationese grammar (영문 직역 및 번역투 문장 절대 금지)**. Always write the way local software engineers actually speak and write in production:
    - **Korean (KO)**: Use natural developer vernacular (`핸즈온 실습`, `레포지토리`, `스타터 코드`, `정답 코드`, `보일러플레이트`, `스캐폴딩`, `런북`, `스모크 테스트 / 동작 확인`, `폴백`, `Structured Output (JSON 스키마 응답)`, `Tool Calling / Function Calling`, `RAG 파이프라인`, `임베딩`, `양자화`, `Thinking Budget (추론 토큰 한도)`, `멀티 에이전트 오케스트레이션`, `서브 에이전트 라우팅`, `Trajectory Eval (실행 경로 평가)`, `End-to-End (E2E)`, `브레이킹 체인지`, `API 키 보안 점검`). Do NOT repeat mechanical `Starter Code (스타터 코드)` echoes on every line, and NEVER output literal English calques or translationese (❌ 직역 금지: "손으로 하는 실험실", "달리는 책", "발판 설치", "뼈대 코드", "구조화 출력", "추론 예산", "생각 예산", "궤적 평가", "서브 에이전트 위임", "건전성 검사", "API 키 위생", "종단 간", "파괴적 변경", "본 저장소는 ~를 포함합니다", "당신의 API 키", `~되어집니다`, `~하는 것이 가능합니다`).
    - **Japanese (JA)**: Use natural Japanese engineer terms (`ハンズオンラボ`, `スターターコード`, `リファレンス実装`, `ランブック`, `動作確認 / スモークテスト`, `Structured Outputs (構造化出力)`, `Thinking Budget`, `フォールバック`; Never ❌ 「手で触る実験室」, ❌ 「走る本」, ❌ 「骨組みコード」, ❌ 「思考の予算」, ❌ 「健全性検査」; write in natural engineer style `〜を設定します`, `〜を実行できます`).
    - **Chinese (ZH)**: Use authentic Chinese developer terms (`实战工作坊`, `脚手架`, `Starter 初始代码`, `参考实现`, `演练手册`, `冒烟测试`, `Structured Outputs (结构化输出)`, `Thinking Budget (推理预算)`, `回退策略`; Never ❌ 「手把手的实验室」, ❌ 「奔跑的书」, ❌ 「骨架代码」, ❌ 「思考预算」, ❌ 「健全性检查」; write in concise Chinese developer phrasing).
  - In **code comments and docstrings**, keep SDK identifiers (`root_agent`, `LlmAgent`, `FunctionTool`, `thinking_budget`, `response_schema`) in exact English and write comments in concise, natural developer language.
- **No Em Dash (`\u2014`)**: Never generate em dash characters (`\u2014`) in any generated documentation, markdown (`.md`) files, slide decks, setup guides, code comments, or runbooks. Always use standard hyphens (`-`), colons (`:`), or parentheses `()` instead.
- **Automated Verification**: Run `python3 harness_cli.py audit-typography --target <dir> --fix` or `python3 harness_cli.py test --target <dir>` to verify zero em dashes and zero awkward literal translations across all generated files.

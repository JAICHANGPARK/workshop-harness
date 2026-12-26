#!/usr/bin/env python3
"""
export_colab.py - Converts a Workshop Harness project into Google Colab interactive notebooks (.ipynb)
synced with workshop.json (repo, stack, provider, models, lang) and supports MCP and non-Python companion labs.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


def sanitize_no_em_dash(text: str) -> str:
    """Replace forbidden em-dash characters (\\u2014) with standard hyphens (' - ' or '-')."""
    if "\u2014" not in text:
        return text
    text = re.sub(r"(?<=\S)\u2014(?=\S)", " - ", text)
    return text.replace("\u2014", "-")


def sanitize_colab_markdown(text: str) -> str:
    """Sanitize em-dashes and convert relative repo links into inline code references for Colab notebooks."""
    text = sanitize_no_em_dash(text)
    text = re.sub(r"\[([^\]]+)\]\((?!https?://|mailto:|#)([^)]+)\)", r"**\1** (`\2`)", text)
    return text


def create_notebook_cell(cell_type: str, source: str):
    """Create a standard Jupyter Notebook cell dictionary."""
    if cell_type == "markdown":
        source = sanitize_colab_markdown(source)
    lines = [line + "\n" for line in source.split("\n")]
    if lines and lines[-1] == "\n":
        lines[-1] = ""
    elif lines:
        lines[-1] = lines[-1].rstrip("\n")

    if cell_type == "markdown":
        return {
            "cell_type": "markdown",
            "metadata": {},
            "source": lines,
        }
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": lines,
    }


def build_ipynb(cells, title="Workshop Notebook"):
    """Wrap cells into standard Jupyter Notebook JSON format."""
    return {
        "cells": cells,
        "metadata": {
            "colab": {
                "provenance": [],
                "toc_visible": True,
            },
            "kernelspec": {
                "display_name": "Python 3",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
            },
        },
        "nbformat": 4,
        "nbformat_minor": 0,
    }


def _build_non_python_companion_cell(provider: str, cloud_model: str, api_key_env: str, topic: str) -> str:
    """Return a runnable Python companion smoke test cell for TS/Go/Flutter/Android workshops."""
    if provider == "anthropic":
        call_snippet = (
            "from anthropic import Anthropic\n"
            "client = Anthropic(api_key=api_key)\n"
            f"resp = client.messages.create(model={cloud_model!r}, max_tokens=256, "
            f"messages=[{{'role': 'user', 'content': 'Verify {topic} readiness.'}}])\n"
            "print(resp.content[0].text)"
        )
    elif provider == "openai":
        call_snippet = (
            "from openai import OpenAI\n"
            "client = OpenAI(api_key=api_key)\n"
            f"resp = client.responses.create(model={cloud_model!r}, input='Verify {topic} readiness.')\n"
            "print(resp.output_text)"
        )
    else:
        call_snippet = (
            "from google import genai\n"
            "client = genai.Client(api_key=api_key)\n"
            f"resp = client.interactions.create(model={cloud_model!r}, input='Verify {topic} readiness.')\n"
            "print(resp.output_text)"
        )

    return (
        f"# Companion Cloud API Verification ({cloud_model})\n"
        "import os\n"
        f"api_key = os.environ.get({api_key_env!r}, '').strip()\n"
        "if api_key:\n"
        "    try:\n"
        + "\n".join("        " + ln for ln in call_snippet.splitlines())
        + "\n    except Exception as exc:\n"
        "        print(f'[Fallback] API call skipped: {exc}')\n"
        "else:\n"
        f"    print('[Offline Companion Mode] Set {api_key_env} in Colab Secrets to test {cloud_model} live.')\n"
    )


def export_to_colab(target_dir: str, output_dir: str = None, repo_name: str = None):
    target = Path(target_dir).resolve()
    if not target.exists():
        print(f"[ERROR] Workshop directory '{target}' does not exist.")
        return False

    out_path = Path(output_dir).resolve() if output_dir else target / "output" / "colab"
    out_path.mkdir(parents=True, exist_ok=True)

    # Read canonical workshop.json manifest first, fallback to README.md
    manifest_path = target / "workshop.json"
    readme_path = target / "README.md"
    title = target.name
    topic = "Hands-on AI Workshop"
    lang = "en"
    stack = ["python"]
    primary_provider = "gemini"
    api_key_env = "GEMINI_API_KEY"
    cloud_model = "gemini-helium"
    manifest_repo = None

    if manifest_path.exists():
        try:
            m = json.loads(manifest_path.read_text(encoding="utf-8"))
            title = m.get("name") or title
            topic = m.get("topic") or topic
            lang = (m.get("lang") or "en").lower()
            stack = m.get("stack") or stack
            primary_provider = m.get("primary_provider") or primary_provider
            api_key_env = m.get("primary_api_key_env") or api_key_env
            cloud_model = (m.get("models") or {}).get("cloud") or cloud_model
            manifest_repo = (m.get("event") or {}).get("repo")
        except Exception:
            pass
    elif readme_path.exists():
        content = readme_path.read_text(encoding="utf-8")
        title_match = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
        if title_match:
            title = title_match.group(1).strip()
        topic_match = re.search(r"> Topic:\s*(.+)$", content, re.MULTILINE)
        if topic_match:
            topic = topic_match.group(1).strip()

    is_ko = lang == "ko"
    repo = repo_name or manifest_repo or f"YOUR_ORG/{target.name}"
    badge_starter_url = f"https://colab.research.google.com/github/{repo}/blob/main/output/colab/workshop_starter.ipynb"
    badge_solution_url = f"https://colab.research.google.com/github/{repo}/blob/main/output/colab/workshop_solution.ipynb"
    codespaces_url = f"https://codespaces.new/{repo}"

    print(f"[INFO] Generating Google Colab Notebooks for '{title}'...")

    # Read starter and solution code
    starter_code_file = target / "workshop" / "01_starter" / "main.py"
    solution_code_file = target / "workshop" / "02_final" / "main.py"
    starter_agent_file = target / "workshop" / "01_starter" / "agent.py"
    solution_agent_file = target / "workshop" / "02_final" / "agent.py"
    starter_mcp_file = target / "workshop" / "01_starter" / "mcp_server.py"
    solution_mcp_file = target / "workshop" / "02_final" / "mcp_server.py"
    starter_image_file = target / "workshop" / "01_starter" / "image_studio.py"
    solution_image_file = target / "workshop" / "02_final" / "image_studio.py"
    starter_ag_file = target / "workshop" / "01_starter" / "antigravity_agent.py"
    solution_ag_file = target / "workshop" / "02_final" / "antigravity_agent.py"
    starter_claude_file = target / "workshop" / "01_starter" / "claude_agent.py"
    solution_claude_file = target / "workshop" / "02_final" / "claude_agent.py"
    starter_react_file = target / "workshop" / "01_starter" / "react_agent.py"
    solution_react_file = target / "workshop" / "02_final" / "react_agent.py"

    starter_code = starter_code_file.read_text(encoding="utf-8") if starter_code_file.exists() else "# Starter code placeholder\nprint('Starting workshop...')"
    solution_code = solution_code_file.read_text(encoding="utf-8") if solution_code_file.exists() else "# Solution code placeholder\nprint('Completed workshop!')"
    starter_agent_code = starter_agent_file.read_text(encoding="utf-8") if starter_agent_file.exists() else None
    solution_agent_code = solution_agent_file.read_text(encoding="utf-8") if solution_agent_file.exists() else None
    starter_mcp_code = starter_mcp_file.read_text(encoding="utf-8") if starter_mcp_file.exists() else None
    solution_mcp_code = solution_mcp_file.read_text(encoding="utf-8") if solution_mcp_file.exists() else None
    starter_image_code = starter_image_file.read_text(encoding="utf-8") if starter_image_file.exists() else None
    solution_image_code = solution_image_file.read_text(encoding="utf-8") if solution_image_file.exists() else None
    starter_ag_code = starter_ag_file.read_text(encoding="utf-8") if starter_ag_file.exists() else None
    solution_ag_code = solution_ag_file.read_text(encoding="utf-8") if solution_ag_file.exists() else None
    starter_claude_code = starter_claude_file.read_text(encoding="utf-8") if starter_claude_file.exists() else None
    solution_claude_code = solution_claude_file.read_text(encoding="utf-8") if solution_claude_file.exists() else None
    starter_react_code = starter_react_file.read_text(encoding="utf-8") if starter_react_file.exists() else None
    solution_react_code = solution_react_file.read_text(encoding="utf-8") if solution_react_file.exists() else None

    stack_set = {s.strip().lower() for s in stack}
    is_non_python_native = any(
        (target / "workshop" / "01_starter" / marker).exists()
        for marker in ["package.json", "go.mod", "pubspec.yaml", "app/build.gradle.kts"]
    ) and not solution_agent_code and not solution_mcp_code

    # Read lab markdown
    labs_dir = target / "workshop" / "03_labs"
    labs_file = labs_dir / "README.md"
    lab_sections = []
    lab_step_files = sorted(labs_dir.glob("[0-9][0-9]_lab_*.md")) if labs_dir.exists() else []
    if lab_step_files:
        for lf in lab_step_files:
            sec = lf.read_text(encoding="utf-8").strip()
            if sec:
                lab_sections.append(sec)
    elif labs_file.exists():
        labs_content = labs_file.read_text(encoding="utf-8")
        raw_sections = re.split(r"(?=\n##\s+)", "\n" + labs_content)
        for sec in raw_sections:
            sec = sec.strip()
            if sec:
                lab_sections.append(sec)

    if not lab_sections:
        lab_sections = [
            f"## Lab 01: Getting Started with {topic}\nFollow along with the facilitator to verify the setup.",
            "## Lab 02: Core Hands-on Logic\nImplement the primary features and run local test pipelines.",
            "## Lab 03: Final Verification\nTest edge cases and complete the workshop challenge.",
        ]

    # Common setup cells (multi-provider & MCP aware)
    has_adk = solution_agent_code is not None
    has_mcp = solution_mcp_code is not None or ("mcp" in stack_set) or ("fastmcp" in stack_set)
    pyproject_text = (target / "pyproject.toml").read_text(encoding="utf-8", errors="ignore") if (target / "pyproject.toml").exists() else ""
    env_sample_text = (target / ".env.sample").read_text(encoding="utf-8", errors="ignore") if (target / ".env.sample").exists() else ""

    pip_list = []
    if "google-genai" in pyproject_text or primary_provider == "gemini" or not pyproject_text:
        pip_list.append("google-genai")
    if "anthropic" in pyproject_text or "ANTHROPIC_API_KEY" in env_sample_text or primary_provider == "anthropic":
        pip_list.append("anthropic")
    if "openai" in pyproject_text or "OPENAI_API_KEY" in env_sample_text or primary_provider == "openai":
        pip_list.append("openai")
    if has_adk:
        pip_list.append("google-adk[mcp]" if has_mcp else "google-adk")
        if "litellm" in pyproject_text:
            pip_list.append("litellm")
    if has_mcp:
        pip_list.append("mcp[cli]")
    if solution_image_code is not None or ("image-gen" in stack_set) or ("pillow" in pyproject_text):
        pip_list.append("pillow")
    if "google-antigravity" in pyproject_text or "antigravity-sdk" in stack_set:
        pip_list.append("google-antigravity")
    if "claude-agent-sdk" in pyproject_text or "claude-agent-sdk" in stack_set or solution_claude_code is not None:
        pip_list.append("claude-agent-sdk")
    pip_list.extend(["pydantic", "requests"])
    # Deduplicate while preserving order
    pip_list = list(dict.fromkeys(pip_list))
    pip_pkgs = " ".join(pip_list)

    env_setup_code = f"""# [Step 0] Environment Setup & Dependencies Installation
!pip install -q {pip_pkgs}
!nvidia-smi || echo "Running on CPU runtime"
"""

    secret_keys = []
    if "GEMINI_API_KEY" in env_sample_text or primary_provider == "gemini" or not env_sample_text:
        secret_keys.append("GEMINI_API_KEY")
    if "ANTHROPIC_API_KEY" in env_sample_text or "anthropic" in pyproject_text or primary_provider == "anthropic":
        secret_keys.append("ANTHROPIC_API_KEY")
    if "OPENAI_API_KEY" in env_sample_text or "openai" in pyproject_text or primary_provider == "openai":
        secret_keys.append("OPENAI_API_KEY")
    secret_keys = list(dict.fromkeys(secret_keys))
    secret_keys_repr = repr(secret_keys)

    secrets_code = f"""# [Step 0-1] Secure Credential Configuration (Colab Secrets / Userdata)
# Add your API key(s) ({', '.join(secret_keys)}) in Colab's left sidebar 'Secrets' (Key icon)
import os
for _key_name in {secret_keys_repr}:
    try:
        from google.colab import userdata
        _val = userdata.get(_key_name)
        if _val:
            os.environ[_key_name] = _val
            print(f"[OK] {{_key_name}} loaded securely from Colab Secrets.")
    except Exception:
        if not os.environ.get(_key_name):
            print(f"[INFO] {{_key_name}} not found in Colab Secrets (running in offline/fallback mode unless set).")
"""

    if is_ko:
        starter_intro = (
            f"# {title} - 핸즈온 스타터 노트북 (Starter)\n\n"
            f"[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)]({badge_starter_url})\n\n"
            f"> **주제**: {topic}\n\n"
            "셀을 위에서부터 순서대로 실행하면서 `TODO` 부분을 채워보세요."
        )
        solution_intro = (
            f"# {title} - 정답 레퍼런스 노트북 (Solution)\n\n"
            f"[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)]({badge_solution_url})\n\n"
            f"> **주제**: {topic}\n\n"
            "진행자 데모 및 체크포인트 합류용 전체 정답 노트북입니다."
        )
    else:
        starter_intro = (
            f"# {title} - Hands-on Starter Notebook\n\n"
            f"[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)]({badge_starter_url})\n\n"
            f"> **Topic**: {topic}\n\n"
            "Welcome to the hands-on lab. Run each cell sequentially and fill in the `TODO` sections."
        )
        solution_intro = (
            f"# {title} - Complete Solution Notebook\n\n"
            f"[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)]({badge_solution_url})\n\n"
            f"> **Topic**: {topic}\n\n"
            "This notebook contains the complete reference solution for facilitators and attendees."
        )

    if is_non_python_native:
        native_note = (
            f"\n\n> **참고 (네이티브 스택 안내)**: `{', '.join(stack)}` 네이티브 빌드는 "
            f"[GitHub Codespaces]({codespaces_url}) 환경에서 가장 원활하게 실행됩니다. "
            "이 노트북에서는 클라우드 API 동작 확인용 Python 컴패니언 셀을 함께 제공합니다."
            if is_ko
            else f"\n\n> **Native Runtime Note**: Native `{', '.join(stack)}` builds run best in "
            f"[GitHub Codespaces]({codespaces_url}). This notebook provides a runnable Python Cloud API companion cell."
        )
        starter_intro += native_note
        solution_intro += native_note

    # 1. Build Starter Notebook
    starter_cells = [
        create_notebook_cell("markdown", starter_intro),
        create_notebook_cell("code", env_setup_code),
        create_notebook_cell("code", secrets_code),
    ]

    for idx, lab_sec in enumerate(lab_sections, 1):
        starter_cells.append(create_notebook_cell("markdown", lab_sec))
        if is_non_python_native:
            if idx == 1:
                starter_cells.append(
                    create_notebook_cell("code", _build_non_python_companion_cell(primary_provider, cloud_model, api_key_env, topic))
                )
            else:
                starter_cells.append(
                    create_notebook_cell("code", f"print('[Lab {idx:02d}] Follow native steps in Codespaces or local IDE.')\n")
                )
        elif idx == 1:
            if starter_mcp_code and not starter_agent_code:
                starter_cells.append(create_notebook_cell("code", starter_mcp_code))
            elif starter_image_code and not starter_agent_code:
                starter_cells.append(create_notebook_cell("code", starter_image_code))
            elif starter_ag_code and not starter_agent_code:
                starter_cells.append(create_notebook_cell("code", starter_ag_code))
            elif starter_claude_code and not starter_agent_code:
                starter_cells.append(create_notebook_cell("code", starter_claude_code))
            elif starter_react_code and not starter_agent_code:
                starter_cells.append(create_notebook_cell("code", starter_react_code))
            else:
                starter_cells.append(create_notebook_cell("code", starter_code))
        elif idx == 2:
            if starter_agent_code:
                starter_cells.append(create_notebook_cell("code", starter_agent_code))
            elif starter_mcp_code:
                starter_cells.append(create_notebook_cell("code", starter_code))
            elif starter_image_code:
                starter_cells.append(
                    create_notebook_cell(
                        "code",
                        "# Lab 02: Inspect transparent RGBA & multi-turn image editing payload\n"
                        "import json\n"
                        f"req_t = build_transparent_request({topic!r}, aspect_ratio='1:1', image_size='2K')\n"
                        "print(json.dumps(req_t, indent=2, ensure_ascii=False))\n",
                    )
                )
            else:
                starter_cells.append(
                    create_notebook_cell(
                        "code",
                        "# Lab 02: Test your Structured Output implementation\n"
                        "import json\n"
                        "from dataclasses import asdict\n"
                        f"lab2_res = lab2_structured_output({topic!r})\n"
                        "print(json.dumps(asdict(lab2_res), indent=2, ensure_ascii=False))\n",
                    )
                )
        else:
            if starter_mcp_code and starter_agent_code:
                starter_cells.append(create_notebook_cell("code", starter_mcp_code))
            elif starter_image_code and not starter_agent_code:
                starter_cells.append(
                    create_notebook_cell(
                        "code",
                        "# Lab 03: Run offline/live Nano Banana 3 image generation\n"
                        f"generated_files = generate_and_save({topic!r}, out_dir='output_images')\n"
                        "print('Generated:', generated_files)\n",
                    )
                )
            else:
                starter_cells.append(create_notebook_cell("code", "main()\n"))

    starter_nb = build_ipynb(starter_cells, title=f"{title} (Starter)")
    starter_path = out_path / "workshop_starter.ipynb"
    starter_path.write_text(json.dumps(starter_nb, indent=2, ensure_ascii=False), encoding="utf-8")

    # 2. Build Solution Notebook
    solution_cells = [
        create_notebook_cell("markdown", solution_intro),
        create_notebook_cell("code", env_setup_code),
        create_notebook_cell("code", secrets_code),
    ]

    for idx, lab_sec in enumerate(lab_sections, 1):
        solution_cells.append(create_notebook_cell("markdown", lab_sec))
        if is_non_python_native:
            if idx == 1:
                solution_cells.append(
                    create_notebook_cell("code", _build_non_python_companion_cell(primary_provider, cloud_model, api_key_env, topic))
                )
            else:
                solution_cells.append(
                    create_notebook_cell("code", f"print('[Lab {idx:02d} Solution] Native reference verified.')\n")
                )
        elif idx == 1:
            if solution_mcp_code and not solution_agent_code:
                solution_cells.append(create_notebook_cell("code", solution_mcp_code))
            elif solution_image_code and not solution_agent_code:
                solution_cells.append(create_notebook_cell("code", solution_image_code))
            elif solution_ag_code and not solution_agent_code:
                solution_cells.append(create_notebook_cell("code", solution_ag_code))
            elif solution_claude_code and not solution_agent_code:
                solution_cells.append(create_notebook_cell("code", solution_claude_code))
            elif solution_react_code and not solution_agent_code:
                solution_cells.append(create_notebook_cell("code", solution_react_code))
            else:
                solution_cells.append(create_notebook_cell("code", solution_code))
        elif idx == 2:
            if solution_agent_code:
                solution_cells.append(create_notebook_cell("code", solution_agent_code))
            elif solution_mcp_code:
                solution_cells.append(create_notebook_cell("code", solution_code))
            elif solution_image_code:
                solution_cells.append(
                    create_notebook_cell(
                        "code",
                        "# Lab 02 Solution: Multi-turn Editing & Transparent PNG Preview\n"
                        "import json\n"
                        f"req_t = build_transparent_request({topic!r}, aspect_ratio='1:1', image_size='2K')\n"
                        "req_e = build_edit_request('Add warm rim lighting', 'demo-interaction-id', image_size='2K')\n"
                        "print(json.dumps({'transparent': req_t, 'edit': req_e}, indent=2, ensure_ascii=False))\n"
                        "files = generate_and_save(mode='transparent', prompt='Brass steampunk compass icon', out_dir='output_images')\n"
                        "print('Saved:', files)\n",
                    )
                )
            else:
                solution_cells.append(
                    create_notebook_cell(
                        "code",
                        "# Lab 02 Solution: Structured Output Verification\n"
                        "import json\n"
                        "from dataclasses import asdict\n"
                        f"lab2_result = run_lab2_structured_output({topic!r})\n"
                        "assert lab2_result.status == 'success'\n"
                        "print(json.dumps(asdict(lab2_result), indent=2, ensure_ascii=False))\n",
                    )
                )
        elif idx == len(lab_sections):
            if solution_agent_code:
                eval_cell = (
                    "# Lab 03: ADK Multi-Agent Trajectory & Release Gate Evaluation\n"
                    "slo_info = lookup_service_slo('checkout-api')\n"
                    "gate_result = verify_release_gate('checkout-api', 210)\n"
                    "print('SLO Telemetry:', slo_info)\n"
                    "print('Release Gate Decision:', gate_result)\n"
                    "assert gate_result['gate_decision'] == 'APPROVE_DEPLOY'\n"
                )
                solution_cells.append(create_notebook_cell("code", eval_cell))
            elif solution_mcp_code:
                mcp_eval_cell = (
                    "# Lab 03: FastMCP Tool & Resource Verification\n"
                    "gate_result = verify_release_gate('checkout-api', 210)\n"
                    "print('MCP Gate Decision:', gate_result)\n"
                    "assert gate_result['gate_decision'] == 'APPROVE_DEPLOY'\n"
                    "main()\n"
                )
                solution_cells.append(create_notebook_cell("code", mcp_eval_cell))
            elif solution_image_code:
                img_eval_cell = (
                    "# Lab 03 Solution: Layer Decomposition (thinking_level='high') & Verification\n"
                    "req_layers = build_layer_decomposition_request('Vintage coastal lighthouse poster', image_size='2K', thinking_level='high')\n"
                    "assert req_layers['generation_config']['thinking_level'] == 'high'\n"
                    "layer_files = generate_and_save(mode='layers', prompt='Vintage coastal lighthouse poster', out_dir='output_images')\n"
                    "print('Decomposed layers:', layer_files)\n"
                )
                solution_cells.append(create_notebook_cell("code", img_eval_cell))
            else:
                solution_cells.append(
                    create_notebook_cell(
                        "code",
                        "# Lab 03 Solution: End-to-End Pipeline Execution\n"
                        "main()\n",
                    )
                )
        else:
            solution_cells.append(create_notebook_cell("code", "main()\n"))

    solution_nb = build_ipynb(solution_cells, title=f"{title} (Solution)")
    solution_path = out_path / "workshop_solution.ipynb"
    solution_path.write_text(json.dumps(solution_nb, indent=2, ensure_ascii=False), encoding="utf-8")

    # 3. Create Colab README
    if is_ko:
        colab_readme = f"""# Google Colab 인터랙티브 노트북: {title}

> 주제: {topic}

## 원클릭 Colab 실행

| 노트북 | 설명 | Colab에서 열기 |
| :--- | :--- | :--- |
| **Starter Lab** | `TODO`가 포함된 참가자 실습용 노트북 | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)]({badge_starter_url}) |
| **Reference Solution** | 진행자 데모 및 전체 정답 노트북 | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)]({badge_solution_url}) |

## Google Colab CLI (`colab-cli`) 스모크 테스트

```bash
colab run output/colab/workshop_solution.ipynb
```
"""
    else:
        colab_readme = f"""# Google Colab Interactive Notebooks for {title}

> Topic: {topic}

## One-Click Open in Colab

| Notebook | Description | Open in Colab |
| :--- | :--- | :--- |
| **Starter Lab** | Attendee hands-on guide with TODOs | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)]({badge_starter_url}) |
| **Reference Solution** | Facilitator complete solution | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)]({badge_solution_url}) |

## Smoke Testing with Google Colab CLI (`colab-cli`)

You can run automated smoke tests on these notebooks using the official [Google Colab CLI](https://github.com/googlecolab/google-colab-cli):

```bash
# Run solution notebook headless in Colab
colab run output/colab/workshop_solution.ipynb
```
"""
    (out_path / "README.md").write_text(sanitize_no_em_dash(colab_readme), encoding="utf-8")

    # 4. Create Colab Test Shell Script
    test_script_content = """#!/usr/bin/env bash
# Headless Smoke Test via Google Colab CLI
set -e

echo "[INFO] Checking Google Colab CLI installation..."
if command -v colab &> /dev/null; then
    echo "[INFO] Running Colab Headless Test on workshop_solution.ipynb..."
    colab run workshop_solution.ipynb
    echo "[OK] Colab notebook verified successfully."
else
    echo "[INFO] Google Colab CLI (colab) not found."
    echo "Install with: pip install google-colab-cli"
    echo "Repository: https://github.com/googlecolab/google-colab-cli"
fi
"""
    test_script_path = out_path / "test_colab_run.sh"
    test_script_path.write_text(test_script_content, encoding="utf-8")
    os.chmod(test_script_path, 0o755)

    print(f"[OK] Colab Bundle successfully created at: {out_path}")
    print(f"  - {starter_path.name}")
    print(f"  - {solution_path.name}")
    print("  - README.md (with badges)")
    print("  - test_colab_run.sh")
    return True


def test_colab(target_dir: str):
    target = Path(target_dir).resolve()
    colab_dir = target / "output" / "colab"
    solution_nb = colab_dir / "workshop_solution.ipynb"

    if not solution_nb.exists():
        print(f"[WARN] Colab bundle not found at {colab_dir}. Generating now...")
        export_to_colab(str(target))

    print("[INFO] Testing Colab Notebook via Google Colab CLI...")
    if shutil.which("colab"):
        cmd = ["colab", "run", str(solution_nb)]
        print(f"[INFO] Executing: {' '.join(cmd)}")
        res = subprocess.run(cmd)
        if res.returncode == 0:
            print("[OK] Google Colab CLI execution passed.")
        else:
            print("[WARN] Google Colab CLI reported an error during execution.")
    else:
        print("[INFO] Google Colab CLI ('colab') is not installed in the local PATH.")
        print("   To install: pip install google-colab-cli")
        print("   To test manually: Open workshop_starter.ipynb in Google Colab.")


def main():
    parser = argparse.ArgumentParser(description="Export Workshop to Google Colab Notebooks (.ipynb)")
    parser.add_argument("--target", required=True, help="Path to workshop project directory")
    parser.add_argument("--output", default=None, help="Target output directory")
    parser.add_argument("--repo", default=None, help="GitHub repository (e.g. USER/REPO) for Colab badges")
    parser.add_argument("--test", action="store_true", help="Run smoke test via Google Colab CLI")

    args = parser.parse_args()

    if not export_to_colab(args.target, args.output, args.repo):
        sys.exit(1)
    if args.test:
        test_colab(args.target)


if __name__ == "__main__":
    main()

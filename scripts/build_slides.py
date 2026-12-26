#!/usr/bin/env python3
"""
build_slides.py - Generates presentation slide decks (Marp Markdown, 16:9 PPTX & Standalone Web Presentation HTML)
synced with workshop.json (duration, stack, provider, language, event metadata), including presenter timer & speaker notes.
"""

import argparse
import html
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


def _build_timeline(duration_minutes: int) -> list:
    """Calculate proportional session timeline blocks (mirrors harness/facilitator.py:build_session_timeline)."""
    total = max(30, int(duration_minutes or 60))
    has_break = total >= 90
    break_min = 10 if total >= 120 else (5 if has_break else 0)
    usable = total - break_min

    opening = max(5, round(usable * 0.15))
    lab1 = max(10, round(usable * 0.25))
    lab2 = max(15, round(usable * 0.33))
    qa = max(5, round(usable * 0.10))
    lab3 = max(5, usable - (opening + lab1 + lab2 + qa))

    blocks = []
    cur = 0
    for key, span in [("opening", opening), ("lab1", lab1), ("lab2", lab2)]:
        blocks.append({"key": key, "start": cur, "end": cur + span, "minutes": span})
        cur += span
    if has_break:
        blocks.append({"key": "break", "start": cur, "end": cur + break_min, "minutes": break_min})
        cur += break_min
    for key, span in [("lab3", lab3), ("qa", qa)]:
        blocks.append({"key": key, "start": cur, "end": cur + span, "minutes": span})
        cur += span
    return blocks


def _resolve_stack_command(stack: list) -> str:
    """Return stack-appropriate primary run command for slide code blocks."""
    stack_set = {s.strip().lower() for s in (stack or []) if s.strip()}
    is_adk = any(k in stack_set for k in ["adk", "agents-cli", "google-adk", "google-agents-cli"])
    has_mcp = any(k in stack_set for k in ["mcp", "fastmcp"])
    is_ts = any(k in stack_set for k in ["typescript", "ts", "node", "javascript"]) and not is_adk
    is_go = any(k in stack_set for k in ["go", "golang"]) and not is_adk
    is_flutter = any(k in stack_set for k in ["flutter", "dart", "genui", "a2ui"])
    is_android = any(k in stack_set for k in ["android", "compose", "jetpack"])
    has_image = any(k in stack_set for k in ["image-gen", "nano-banana", "image"])
    has_openai_realtime = any(k in stack_set for k in ["openai-realtime", "openai-live"])
    has_openai_agents = "openai-agents" in stack_set and not is_adk
    has_claude_agent_sdk = "claude-agent-sdk" in stack_set and not is_adk
    has_agent_loop = "agent-loop" in stack_set and not is_adk
    has_antigravity = any(k in stack_set for k in ["antigravity", "agy-cli", "antigravity-sdk"]) and not is_adk and not has_mcp

    if is_flutter:
        return "cd workshop/01_starter && flutter run -d chrome"
    if is_android:
        return "cd workshop/01_starter && ./gradlew assembleDebug"
    if is_ts:
        return "cd workshop/01_starter && npm install && npm start"
    if is_go:
        return "cd workshop/01_starter && go run ."
    if is_adk:
        if has_mcp:
            return "python3 workshop/02_final/mcp_server.py --port 8001 &\ncd workshop/02_final && adk web --port 8000"
        return "python3 workshop/01_starter/main.py\n# or: cd workshop/02_final && adk web --port 8000"
    if has_mcp:
        return "python3 workshop/01_starter/mcp_server.py --check && python3 workshop/01_starter/main.py"
    if has_openai_realtime:
        return "python3 workshop/01_starter/realtime_session.py --check && python3 workshop/01_starter/main.py"
    if has_openai_agents:
        return "python3 workshop/01_starter/openai_agent.py --check && python3 workshop/01_starter/main.py"
    if has_claude_agent_sdk:
        return "python3 workshop/01_starter/claude_agent.py --check && python3 workshop/01_starter/main.py"
    if has_agent_loop:
        return "python3 workshop/01_starter/react_agent.py --check && python3 workshop/01_starter/main.py"
    if has_image:
        return "python3 workshop/01_starter/image_studio.py --check && python3 workshop/01_starter/main.py"
    if has_antigravity:
        return "agy --version\npython3 workshop/01_starter/antigravity_agent.py --check && python3 workshop/01_starter/main.py"
    return "python3 workshop/01_starter/main.py"


def _extract_lab_title_and_summary(lab_markdown: str, idx: int):
    """Extract clean lab title and summary lines without fenced code blocks or broken relative links."""
    lab_title_match = re.search(r"^#{1,2}\s+(.+)$", lab_markdown, re.MULTILINE)
    lab_title = lab_title_match.group(1).strip() if lab_title_match else f"Lab {idx:02d}"

    clean_body = re.sub(r"^#{1,2}\s+.+$", "", lab_markdown, count=1, flags=re.MULTILINE)
    clean_body = re.sub(r"```[\s\S]*?```", "", clean_body)
    clean_body = re.sub(r"\[([^\]]+)\]\((?!https?://|mailto:|#)([^)]+)\)", r"**\1** (`\2`)", clean_body)

    summary_lines = []
    for raw_line in clean_body.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#"):
            heading_text = line.lstrip("#").strip()
            if heading_text:
                summary_lines.append(f"- **{heading_text}**")
        else:
            summary_lines.append(line)
        if len(summary_lines) >= 6:
            break

    return lab_title, summary_lines


def _build_troubleshooting_rows(stack: list, api_key_env: str, local_model: str, lang: str) -> list:
    """Return stack- and provider-aware troubleshooting rows as (symptom, hotfix)."""
    stack_set = {s.strip().lower() for s in (stack or []) if s.strip()}
    is_adk = any(k in stack_set for k in ["adk", "agents-cli", "google-adk", "google-agents-cli"])
    has_mcp = any(k in stack_set for k in ["mcp", "fastmcp"])
    has_local = any(k in stack_set for k in ["ollama", "gemma", "embeddinggemma", "lmstudio", "mlx"])
    has_image = any(k in stack_set for k in ["image-gen", "nano-banana", "image"])
    has_antigravity = any(k in stack_set for k in ["antigravity", "agy-cli", "antigravity-sdk"])

    if lang == "ko":
        rows = [
            ("API 키 누락 / 401", f"cp .env.sample .env 후 {api_key_env} 입력"),
            ("429 Rate Limit", f"2초 대기 또는 로컬 Ollama({local_model}) / Colab 전환"),
        ]
        if is_adk or has_mcp:
            rows.append(("포트 8000 / 8001 충돌", "adk web --port 8080 / mcp_server.py --port 8002"))
        elif has_image:
            rows.append(("403 유료 티어 / Quota", "image_studio.py --check 오프라인 폴백 또는 gemini-nano-banana-2.1 전환"))
            rows.append(("4K/8K 타임아웃 / 과금", "image_size='2K', timeout=300_000 설정 및 레이어 3-4개 제한"))
        elif has_antigravity:
            rows.append(("command not found: agy", "source ~/.zshrc 또는 Antigravity 데스크톱 앱 / Codespaces 전환"))
            rows.append(("Gemini 4 Neon / /credits", "모든 플랜 지원 gemini-helium 사용 (Workspace는 gemini.admin.google.com)"))
        elif has_local:
            rows.append(("포트 11434 응답 없음", "ollama serve 실행 후 curl localhost:11434/api/version"))
        else:
            rows.append(("로컬 설치 지연 / 보안 차단", "GitHub Codespaces (.devcontainer) 또는 Colab 실행"))
        return rows

    rows = [
        ("API Key Missing / 401", f"cp .env.sample .env and set {api_key_env}"),
        ("429 Rate Limit", f"Wait 2s or switch to Ollama ({local_model}) / Colab"),
    ]
    if is_adk or has_mcp:
        rows.append(("Port 8000 / 8001 Busy", "adk web --port 8080 / mcp_server.py --port 8002"))
    elif has_image:
        rows.append(("403 Paid-Tier / Quota", "Run image_studio.py --check offline fallback or switch to gemini-nano-banana-2.1"))
        rows.append(("4K/8K Timeout / Billing", "Keep image_size='2K', timeout=300_000, and 3-4 layers max"))
    elif has_antigravity:
        rows.append(("command not found: agy", "Run source ~/.zshrc or switch to Antigravity App / Codespaces"))
        rows.append(("Gemini 4 Neon / /credits", "Use gemini-helium (Workspace credits use gemini.admin.google.com)"))
    elif has_local:
        rows.append(("Port 11434 Unreachable", "Run: ollama serve"))
    else:
        rows.append(("Install Blocked / Low RAM", "Launch GitHub Codespaces or Google Colab"))
    return rows


def generate_slides(target_dir: str, output_dir: str = None, export_pdf: bool = False):
    target = Path(target_dir).resolve()
    if not target.exists():
        print(f"[ERROR] Workshop directory '{target}' does not exist.")
        return False

    out_path = Path(output_dir).resolve() if output_dir else target / "output" / "slides"
    out_path.mkdir(parents=True, exist_ok=True)

    # Read canonical workshop.json manifest first, fallback to README.md
    manifest_path = target / "workshop.json"
    readme_path = target / "README.md"
    title = target.name
    topic = "Hands-on Technical Workshop"
    lang = "en"
    stack = ["python"]
    duration_minutes = 60
    provider_label = "Google GenAI"
    api_key_env = "GEMINI_API_KEY"
    cloud_model = "gemini-helium"
    local_model = "gemma4:e4b"
    event_name = "Hands-on AI Workshop"
    facilitator = "Workshop Team"
    repo = f"YOUR_ORG/{target.name}"
    survey_url = "https://forms.gle/YOUR_SURVEY_ID"

    if manifest_path.exists():
        try:
            m = json.loads(manifest_path.read_text(encoding="utf-8"))
            title = m.get("name") or title
            topic = m.get("topic") or topic
            lang = (m.get("lang") or "en").lower()
            stack = m.get("stack") or stack
            duration_minutes = int(m.get("duration_minutes") or 60)
            provider_label = m.get("provider_label") or provider_label
            api_key_env = m.get("primary_api_key_env") or api_key_env
            models = m.get("models") or {}
            cloud_model = models.get("cloud") or cloud_model
            local_model = models.get("local") or local_model
            ev = m.get("event") or {}
            event_name = ev.get("event_name") or event_name
            facilitator = ev.get("facilitator") or facilitator
            repo = ev.get("repo") or repo
            survey_url = ev.get("survey_url") or survey_url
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
    repo_url = f"https://github.com/{repo}"
    codespaces_url = f"https://codespaces.new/{repo}"
    colab_url = f"https://colab.research.google.com/github/{repo}/blob/main/output/colab/workshop_starter.ipynb"
    stack_str = ", ".join(stack)
    run_cmd = _resolve_stack_command(stack)
    blocks = _build_timeline(duration_minutes)

    # Read lab sections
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
            "## Lab 01: Environment & Sanity Check\nVerify local AI environment and run initial sanity check.",
            "## Lab 02: Core Hands-on Logic\nImplement structured outputs, schema verification, and core pipeline.",
            "## Lab 03: Full Pipeline & Challenge\nRun end-to-end evaluation, benchmark metrics, and explore bonus challenge.",
        ]

    # Build timeline items synced with RUNBOOK.md
    stack_set = {s.strip().lower() for s in (stack or []) if s.strip()}
    is_adk = any(k in stack_set for k in ["adk", "agents-cli", "google-adk", "google-agents-cli"])
    has_mcp = any(k in stack_set for k in ["mcp", "fastmcp"])
    has_image = any(k in stack_set for k in ["image-gen", "nano-banana", "image"]) and not is_adk and not has_mcp and not cloud_model.startswith("gpt-image-")
    has_openai_image = any(k in stack_set for k in ["image-gen", "image"]) and cloud_model.startswith("gpt-image-")
    has_openai_realtime = any(k in stack_set for k in ["openai-realtime", "openai-live"]) or cloud_model.startswith(("gpt-live-", "gpt-realtime-"))
    has_antigravity = any(k in stack_set for k in ["antigravity", "agy-cli", "antigravity-sdk"]) and not is_adk and not has_mcp and not has_image and not has_openai_image and not has_openai_realtime
    if is_ko:
        key_labels = {
            "opening": "오프닝 및 개발 환경 점검",
            "lab1": (
                "Lab 01: OpenAI GPT-Image-2.6 투명 배경 PNG 생성"
                if has_openai_image
                else "Lab 01: OpenAI Realtime / GPT-Live-1.1 세션 설정"
                if has_openai_realtime
                else "Lab 01: Nano Banana 3 v1beta 연결 및 투명 배경 PNG 생성"
                if has_image
                else "Lab 01: agy CLI 워크플로 및 GEMINI.md 룰 작성"
                if has_antigravity
                else "Lab 01: 환경 설정 및 클라이언트 동작 확인"
            ),
            "lab2": (
                "Lab 02: 마크업 가이드 이미지 편집 (client.images.edit)"
                if has_openai_image
                else "Lab 02: 실시간 음성 Tool Calling 및 추론 제어"
                if has_openai_realtime
                else "Lab 02: previous_interaction_id 멀티턴 이미지 편집 및 해상도 제어"
                if has_image
                else "Lab 02: 커스텀 Skill, agy mcp 및 Orchestrator vs /swarm"
                if has_antigravity
                else "Lab 02: Structured Output 및 Tool Calling"
            ),
            "break": "휴식 및 중간 환경 복구",
            "lab3": (
                "Lab 03: SVG · 애니메이션 GIF 및 자동 검증"
                if has_openai_image
                else "Lab 03: End-to-End 음성 파이프라인 및 자동 검증"
                if has_openai_realtime
                else "Lab 03: 레이어 분해(Layer Decomposition) 및 자동 검증"
                if has_image
                else "Lab 03: google-antigravity Python SDK 자동화 및 검증"
                if has_antigravity
                else "Lab 03: End-to-End 파이프라인 및 검증"
            ),
            "qa": "Q&A, 핵심 정리 및 피드백 설문",
        }
    else:
        key_labels = {
            "opening": "Opening & Environment Verification",
            "lab1": (
                "Lab 01: OpenAI GPT-Image-2.6 Transparent PNG Generation"
                if has_openai_image
                else "Lab 01: OpenAI Realtime / GPT-Live-1.1 Session Setup"
                if has_openai_realtime
                else "Lab 01: Nano Banana 3 v1beta Setup & Transparent PNG"
                if has_image
                else "Lab 01: agy CLI Workflows & GEMINI.md Rules"
                if has_antigravity
                else "Lab 01: Environment Setup & Client Smoke Test"
            ),
            "lab2": (
                "Lab 02: Markup-Guided Image Editing (client.images.edit)"
                if has_openai_image
                else "Lab 02: Realtime Tool Calling & Reasoning Control"
                if has_openai_realtime
                else "Lab 02: Multi-Turn Editing (previous_interaction_id) & Resolution Control"
                if has_image
                else "Lab 02: Custom SKILL.md, agy mcp & Orchestrator vs /swarm"
                if has_antigravity
                else "Lab 02: Structured Outputs & Tool Integration"
            ),
            "break": "Break & Mid-Session Catch-Up",
            "lab3": (
                "Lab 03: SVG / Animated GIF Output & Verification"
                if has_openai_image
                else "Lab 03: End-to-End Voice Pipeline & Verification"
                if has_openai_realtime
                else "Lab 03: Layer Decomposition & Automated Verification"
                if has_image
                else "Lab 03: google-antigravity Python SDK & Verification"
                if has_antigravity
                else "Lab 03: End-to-End Pipeline & Verification"
            ),
            "qa": "Q&A, Wrap-Up & Feedback Survey",
        }
    agenda_items = [
        (f"{b['start']:02d}m - {b['end']:02d}m ({b['minutes']}m)", key_labels.get(b["key"], b["key"]))
        for b in blocks
    ]

    trouble_rows = _build_troubleshooting_rows(stack, api_key_env, local_model, lang)

    # Canonical slide model shared across Marp, Web HTML, PPTX, and Google Apps Script
    deck_slides = []

    # Slide 1: Title
    deck_slides.append({
        "kind": "lead",
        "badge": "핸즈온 기술 워크숍" if is_ko else "Hands-on Technical Lab",
        "title": title,
        "subtitle": topic,
        "bullets": (
            [f"행사: {event_name}", f"진행자: {facilitator}", f"진행 시간: {duration_minutes}분 | 스택: {stack_str}"]
            if is_ko
            else [f"Event: {event_name}", f"Facilitator: {facilitator}", f"Duration: {duration_minutes} min | Stack: {stack_str}"]
        ),
        "code": "",
        "notes": (
            f"참가자 착석 및 와이파이 연결 확인. 레포지토리({repo_url})와 클라우드 폴백 안내 준비."
            if is_ko
            else f"Greet attendees, confirm WiFi connectivity, and keep {repo_url} visible."
        ),
    })

    # Slide 2: Welcome / Lobby Check-In
    deck_slides.append({
        "kind": "content",
        "badge": "체크인" if is_ko else "Lobby Check-In",
        "title": "시작 전 웰컴 보드 및 접속 안내" if is_ko else "Welcome Board & Quick-Start Links",
        "subtitle": event_name,
        "bullets": (
            [
                f"GitHub 레포지토리: {repo_url}",
                f"설치 없이 바로 시작 (Codespaces): {codespaces_url}",
                f"설치 없이 바로 시작 (Colab): {colab_url}",
                "포스트잇 신호: 초록색(완료) / 빨간색(TA 지원 필요, 3분 이상 막히면 클라우드 전환)",
            ]
            if is_ko
            else [
                f"GitHub Repository: {repo_url}",
                f"Zero-Setup Cloud (Codespaces): {codespaces_url}",
                f"Zero-Setup Cloud (Colab): {colab_url}",
                "Sticky-Note Protocol: Green = Done / Red = Need TA (3-minute timebox rule)",
            ]
        ),
        "code": f"git clone {repo_url}.git\ncd {target.name} && ./scripts/check_env.sh",
        "notes": (
            "로컬 설치가 막힌 참가자는 3분 이상 기다리지 말고 즉시 Codespaces나 Colab으로 안내하도록 TA에게 요청."
            if is_ko
            else "Remind TAs of the 3-minute timebox rule: route blocked laptops to Codespaces or Colab."
        ),
    })

    # Slide 3: Agenda
    deck_slides.append({
        "kind": "content",
        "badge": "타임라인" if is_ko else "Schedule",
        "title": f"세션 타임라인 (총 {duration_minutes}분)" if is_ko else f"Session Agenda ({duration_minutes} Minutes)",
        "subtitle": "RUNBOOK.md 기준 실시간 진행 순서" if is_ko else "Synced with RUNBOOK.md timeline",
        "bullets": [f"[{slot}] {label}" for slot, label in agenda_items],
        "code": "",
        "notes": (
            "오늘 전체 진행 시간과 휴식/체크포인트 합류 시점을 미리 안내합니다."
            if is_ko
            else "Walk through the timebox per lab and call out checkpoint recovery."
        ),
    })

    # Slide 4: Prerequisites & Env Check
    deck_slides.append({
        "kind": "content",
        "badge": "환경 점검" if is_ko else "Setup",
        "title": "사전 준비 및 개발 환경 점검" if is_ko else "Prerequisites & Environment Check",
        "subtitle": f"{provider_label} ({cloud_model})",
        "bullets": (
            [
                "환경 점검 실행: ./scripts/check_env.sh (Windows: .\\scripts\\check_env.ps1)",
                f"API 키 설정: .env.sample을 .env로 복사 후 {api_key_env} 입력",
                f"로컬 폴백 모델: Ollama ({local_model}) 또는 Google Colab / Codespaces",
            ]
            if is_ko
            else [
                "Verify environment: ./scripts/check_env.sh (Windows: .\\scripts\\check_env.ps1)",
                f"Configure credentials: copy .env.sample to .env and set {api_key_env}",
                f"Fallback runtime: Local Ollama ({local_model}), Colab, or Codespaces",
            ]
        ),
        "code": f"cp .env.sample .env\n./scripts/check_env.sh",
        "notes": (
            "TA가 순회하며 check_env.sh 실패 케이스를 즉시 지원합니다."
            if is_ko
            else "Have TAs roam to unblock anyone whose check_env script fails."
        ),
    })

    # Slide 5: Architecture Overview
    deck_slides.append({
        "kind": "content",
        "badge": "아키텍처" if is_ko else "Architecture",
        "title": "핵심 아키텍처 및 데이터 흐름" if is_ko else "Architecture & Core Concepts",
        "subtitle": f"{provider_label} | {cloud_model} | {stack_str}",
        "bullets": (
            [
                f"클라우드 기본 모델: {cloud_model} ({api_key_env})",
                f"로컬 폴백 런타임: {local_model}",
                "타입 안전 JSON 스키마(Structured Output) 및 자동 무결성 검증",
            ]
            if is_ko
            else [
                f"Primary Cloud Model: {cloud_model} ({api_key_env})",
                f"Local Fallback Runtime: {local_model}",
                "Type-safe JSON Schema (Structured Output) and automated verification",
            ]
        ),
        "code": (
            "+-------------------+     +-------------------------+     +---------------------+\n"
            "|  Attendee Input   | --> |  AI Runtime / Agent     | --> |  Structured Output  |\n"
            f"|  ({stack[0] if stack else 'python'})         |     |  ({cloud_model})  |     |  (Schema + Verify)  |\n"
            "+-------------------+     +-------------------------+     +---------------------+"
        ),
        "notes": (
            "클라우드 API와 로컬 폴백이 어떻게 동일한 출력 스키마를 보장하는지 짚고 넘어갑니다."
            if is_ko
            else "Highlight how cloud and local fallback share the same typed output contract."
        ),
    })

    # Lab Slides
    for idx, lab in enumerate(lab_sections, 1):
        lab_title, summary_lines = _extract_lab_title_and_summary(lab, idx)
        clean_bullets = [re.sub(r"^[-*]\s+", "", ln).replace("**", "") for ln in summary_lines[:5]]
        deck_slides.append({
            "kind": "lab",
            "badge": f"Lab {idx:02d}",
            "title": lab_title,
            "subtitle": f"핸즈온 실습 {idx:02d}단계" if is_ko else f"Hands-on Lab Step {idx:02d}",
            "bullets": clean_bullets,
            "code": run_cmd,
            "notes": (
                f"Lab {idx:02d} 진행 중 3분 이상 막힌 참가자는 workshop/02_final 체크포인트로 합류시킵니다."
                if is_ko
                else f"During Lab {idx:02d}, move blocked attendees to workshop/02_final after 3 minutes."
            ),
        })

    # Troubleshooting Slide
    deck_slides.append({
        "kind": "table",
        "badge": "트러블슈팅" if is_ko else "Troubleshooting",
        "title": "현장 에러 즉석 대응 가이드" if is_ko else "Live Troubleshooting & Instant Hotfixes",
        "subtitle": f"스택별 긴급 복구 ({stack_str})" if is_ko else f"Quick recovery for {stack_str}",
        "bullets": [f"{sym} -> {fix}" for sym, fix in trouble_rows],
        "rows": trouble_rows,
        "code": "",
        "notes": (
            "에러 발생 시 빨간 포스트잇을 붙이면 TA가 바로 지원합니다."
            if is_ko
            else "Remind attendees to use red sticky notes if they hit any of these errors."
        ),
    })

    # Wrap-Up Slide
    deck_slides.append({
        "kind": "lead",
        "badge": "마무리" if is_ko else "Wrap-Up",
        "title": "수고하셨습니다! (Wrap-up & Next Steps)" if is_ko else "Congratulations & Wrap-up",
        "subtitle": "전체 파이프라인 구축과 검증을 완료했습니다." if is_ko else "You have built and verified the complete workshop pipeline.",
        "bullets": (
            [
                f"GitHub 레포지토리: {repo_url}",
                "참가자 PDF 핸드아웃: output/pdf/",
                "Colab 노트북: output/colab/",
                f"피드백 설문 참여: {survey_url}",
            ]
            if is_ko
            else [
                f"GitHub Repository: {repo_url}",
                "PDF Handout: output/pdf/",
                "Colab Notebooks: output/colab/",
                f"Feedback Survey: {survey_url}",
            ]
        ),
        "code": "",
        "notes": (
            f"핵심 요약 후 설문 링크({survey_url}) 참여를 안내하고 Q&A를 진행합니다."
            if is_ko
            else f"Summarize takeaways, share the survey ({survey_url}), and open for Q&A."
        ),
    })

    print(f"[INFO] Generating Presentation Slide Decks for '{title}' ({duration_minutes}m, lang={lang})...")

    # 1. Generate Marp Markdown (slides.md)
    marp_parts = [
        f"""---
marp: true
theme: default
paginate: true
header: "**{title}** | {event_name}"
footer: "{event_name} | {facilitator}"
style: |
  section {{
    font-family: 'Inter', -apple-system, sans-serif;
    font-size: 25px;
    padding: 40px 60px;
    background-color: #0f172a;
    color: #f8fafc;
  }}
  h1 {{ color: #38bdf8; font-size: 42px; }}
  h2 {{ color: #818cf8; font-size: 32px; border-bottom: 2px solid #334155; padding-bottom: 10px; }}
  code {{ background: #1e293b; color: #38bdf8; }}
  pre {{ background: #1e293b; border: 1px solid #334155; border-radius: 8px; }}
  .badge {{ background: #4f46e5; color: white; padding: 4px 12px; border-radius: 9999px; font-size: 16px; }}
---
"""
    ]
    for s in deck_slides:
        lines = []
        if s["kind"] == "lead":
            lines.append("<!-- _class: lead -->")
            lines.append("<!-- _paginate: false -->")
            lines.append(f"# {s['title']}\n")
            lines.append(f"### {s['subtitle']}\n")
            lines.append(f"<span class=\"badge\">{s['badge']}</span>\n")
        else:
            lines.append(f"## {s['title']}\n")
            if s.get("subtitle"):
                lines.append(f"**{s['subtitle']}**\n")

        if s.get("rows"):
            col1 = "증상 / 에러" if is_ko else "Symptom / Error"
            col2 = "즉석 해결 방법" if is_ko else "Instant Hotfix"
            lines.append(f"| {col1} | {col2} |")
            lines.append("| :--- | :--- |")
            for sym, fix in s["rows"]:
                lines.append(f"| **{sym}** | `{fix}` |")
            lines.append("")
        else:
            for b in s["bullets"]:
                lines.append(f"* {b}")
            lines.append("")

        if s.get("code"):
            lang_hint = "text" if s["badge"] in ("아키텍처", "Architecture") else "bash"
            lines.append(f"```{lang_hint}\n{s['code']}\n```\n")

        if s.get("notes"):
            lines.append(f"<!-- Speaker Notes: {s['notes']} -->\n")

        marp_parts.append("\n".join(lines))

    marp_file = out_path / "slides.md"
    marp_file.write_text(sanitize_no_em_dash("\n---\n\n".join(marp_parts)), encoding="utf-8")

    # 2. Generate Standalone Web Presentation HTML (index.html) with Speaker Notes & Countdown Timer
    html_slides_blocks = []
    notes_list = []
    for idx, s in enumerate(deck_slides, 1):
        active_class = "active" if idx == 1 else ""
        if s.get("rows"):
            col1 = "증상 / 에러" if is_ko else "Symptom"
            col2 = "즉석 해결" if is_ko else "Instant Hotfix"
            rows_html = "".join(
                f"<tr><td style='padding:10px; border-bottom:1px solid #1e293b;'><strong>{html.escape(sym)}</strong></td>"
                f"<td style='padding:10px; border-bottom:1px solid #1e293b;'><code>{html.escape(fix)}</code></td></tr>"
                for sym, fix in s["rows"]
            )
            body_html = f"<table style='width:100%; border-collapse:collapse; margin-top:10px;'><tr><th style='text-align:left; border-bottom:2px solid #334155; padding:10px;'>{col1}</th><th style='text-align:left; border-bottom:2px solid #334155; padding:10px;'>{col2}</th></tr>{rows_html}</table>"
        else:
            items_html = "".join(f"<li>{html.escape(b)}</li>" for b in s["bullets"])
            body_html = f"<ul>{items_html}</ul>"
            if s.get("code"):
                body_html += f"<pre><code>{html.escape(s['code'])}</code></pre>"

        notes_list.append(s.get("notes", ""))
        html_slides_blocks.append(f"""
        <div class="slide {active_class}" id="slide-{idx}" data-index="{idx}">
          <div class="slide-header">
            <span class="slide-badge">{html.escape(s['badge'])}</span>
            <span class="slide-number">{idx} / {len(deck_slides)}</span>
          </div>
          <h1 class="slide-title">{html.escape(s['title'])}</h1>
          <h3 class="slide-subtitle">{html.escape(s['subtitle'])}</h3>
          <div class="slide-body">{body_html}</div>
        </div>
        """)

    notes_json = json.dumps(notes_list, ensure_ascii=False)
    prev_label = "이전 (Left)" if is_ko else "Prev (Left)"
    next_label = "다음 (Right)" if is_ko else "Next (Right)"
    notes_btn_label = "노트 (N)" if is_ko else "Notes (N)"
    timer_btn_label = "타이머 (T)" if is_ko else "Timer (T)"
    full_label = "전체화면 (F)" if is_ko else "Fullscreen (F)"
    notes_title = "발표자 노트 (Speaker Notes)" if is_ko else "Speaker Notes"

    html_content = f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)} - Presentation Slides</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
  <style>
    :root {{
      --bg: #0b0f19;
      --card-bg: #111827;
      --text: #f8fafc;
      --text-muted: #94a3b8;
      --primary: #38bdf8;
      --accent: #818cf8;
      --border: #1e293b;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: 'Inter', sans-serif;
      background-color: var(--bg);
      color: var(--text);
      display: flex;
      flex-direction: column;
      height: 100vh;
      overflow: hidden;
    }}
    .presentation-container {{
      flex: 1;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 32px 40px;
      position: relative;
    }}
    .slide {{
      display: none;
      width: 100%;
      max-width: 1100px;
      min-height: 580px;
      background: var(--card-bg);
      border: 1px solid var(--border);
      border-radius: 20px;
      padding: 48px 68px;
      box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5);
      flex-direction: column;
      justify-content: space-between;
      animation: fadeIn 0.25s cubic-bezier(0.16, 1, 0.3, 1);
    }}
    .slide.active {{ display: flex; }}
    @keyframes fadeIn {{
      from {{ opacity: 0; transform: translateY(8px) scale(0.99); }}
      to {{ opacity: 1; transform: translateY(0) scale(1); }}
    }}
    .slide-header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }}
    .slide-badge {{
      background: rgba(56, 189, 248, 0.15);
      color: var(--primary);
      border: 1px solid rgba(56, 189, 248, 0.3);
      padding: 4px 14px;
      border-radius: 9999px;
      font-size: 0.85rem;
      font-weight: 600;
      letter-spacing: 0.04em;
    }}
    .slide-number {{ color: var(--text-muted); font-family: 'JetBrains Mono', monospace; font-size: 0.9rem; }}
    .slide-title {{ font-size: 2.4rem; font-weight: 800; color: #fff; line-height: 1.2; margin-bottom: 8px; }}
    .slide-subtitle {{ font-size: 1.25rem; font-weight: 600; color: var(--accent); margin-bottom: 24px; }}
    .slide-body {{ flex: 1; font-size: 1.1rem; line-height: 1.65; color: var(--text-muted); }}
    .slide-body ul {{ margin-left: 22px; margin-top: 8px; }}
    .slide-body li {{ margin-bottom: 10px; }}
    code {{
      font-family: 'JetBrains Mono', monospace;
      background: #1e293b;
      color: var(--primary);
      padding: 2px 8px;
      border-radius: 6px;
      font-size: 0.92em;
    }}
    pre {{
      background: #0f172a;
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px 16px;
      margin-top: 16px;
      overflow-x: auto;
      font-size: 0.9rem;
    }}
    pre code {{ background: none; padding: 0; }}
    .notes-drawer {{
      display: none;
      background: #0f172a;
      border-top: 1px solid #334155;
      padding: 12px 40px;
      font-size: 0.95rem;
      color: #cbd5e1;
    }}
    .notes-drawer.open {{ display: block; }}
    .controls-bar {{
      height: 66px;
      background: #070a11;
      border-top: 1px solid var(--border);
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0 32px;
      gap: 16px;
    }}
    .controls-left, .controls-right {{ display: flex; align-items: center; gap: 10px; }}
    .timer-pill {{
      font-family: 'JetBrains Mono', monospace;
      background: #1e293b;
      color: #38bdf8;
      padding: 6px 12px;
      border-radius: 8px;
      font-size: 0.9rem;
      font-weight: 700;
      cursor: pointer;
    }}
    .timer-pill.warn {{ color: #fbbf24; }}
    .timer-pill.expired {{ color: #f87171; }}
    .btn-ctrl {{
      background: #1e293b;
      border: 1px solid #334155;
      color: #fff;
      padding: 7px 14px;
      border-radius: 8px;
      font-size: 0.85rem;
      font-weight: 600;
      cursor: pointer;
    }}
    .btn-ctrl:hover {{ background: #334155; }}
    .progress-track {{
      flex: 1;
      max-width: 320px;
      height: 6px;
      background: #1e293b;
      border-radius: 9999px;
      overflow: hidden;
    }}
    .progress-fill {{
      height: 100%;
      background: linear-gradient(90deg, var(--primary), var(--accent));
      width: 10%;
      transition: width 0.2s ease;
    }}
  </style>
</head>
<body>
  <div class="presentation-container">
    {''.join(html_slides_blocks)}
  </div>

  <div class="notes-drawer" id="notesDrawer">
    <strong style="color:#38bdf8;">{notes_title}:</strong> <span id="notesText"></span>
  </div>

  <div class="controls-bar">
    <div class="controls-left">
      <span style="font-weight:700; color:var(--primary); font-size:0.95rem;">{html.escape(title)}</span>
      <span class="timer-pill" id="timerDisplay" onclick="toggleTimer()" title="Click or press T to start/pause, R to reset">{duration_minutes:02d}:00</span>
    </div>

    <div class="progress-track">
      <div class="progress-fill" id="progressFill"></div>
    </div>

    <div class="controls-right">
      <button class="btn-ctrl" onclick="toggleTimer()">{timer_btn_label}</button>
      <button class="btn-ctrl" onclick="toggleNotes()">{notes_btn_label}</button>
      <button class="btn-ctrl" onclick="prevSlide()">{prev_label}</button>
      <button class="btn-ctrl" onclick="nextSlide()">{next_label}</button>
      <button class="btn-ctrl" onclick="toggleFullScreen()">{full_label}</button>
    </div>
  </div>

  <script>
    let currentSlide = 1;
    const totalSlides = {len(deck_slides)};
    const speakerNotes = {notes_json};
    const initialSeconds = {duration_minutes * 60};
    let remainingSeconds = initialSeconds;
    let timerRunning = false;
    let timerInterval = null;

    function renderTimer() {{
      const el = document.getElementById('timerDisplay');
      const mins = Math.floor(Math.max(0, remainingSeconds) / 60);
      const secs = Math.max(0, remainingSeconds) % 60;
      el.textContent = String(mins).padStart(2, '0') + ':' + String(secs).padStart(2, '0');
      el.classList.remove('warn', 'expired');
      if (remainingSeconds <= 0) el.classList.add('expired');
      else if (remainingSeconds <= 600) el.classList.add('warn');
    }}

    function toggleTimer() {{
      if (timerRunning) {{
        clearInterval(timerInterval);
        timerRunning = false;
      }} else {{
        timerRunning = true;
        timerInterval = setInterval(() => {{
          if (remainingSeconds > 0) remainingSeconds -= 1;
          renderTimer();
        }}, 1000);
      }}
    }}

    function resetTimer() {{
      clearInterval(timerInterval);
      timerRunning = false;
      remainingSeconds = initialSeconds;
      renderTimer();
    }}

    function toggleNotes() {{
      document.getElementById('notesDrawer').classList.toggle('open');
    }}

    function showSlide(index) {{
      if (index < 1) index = 1;
      if (index > totalSlides) index = totalSlides;
      currentSlide = index;
      document.querySelectorAll('.slide').forEach(s => s.classList.remove('active'));
      const activeSlide = document.getElementById('slide-' + currentSlide);
      if (activeSlide) activeSlide.classList.add('active');
      document.getElementById('progressFill').style.width = ((currentSlide / totalSlides) * 100) + '%';
      document.getElementById('notesText').textContent = speakerNotes[currentSlide - 1] || '';
    }}

    function nextSlide() {{ if (currentSlide < totalSlides) showSlide(currentSlide + 1); }}
    function prevSlide() {{ if (currentSlide > 1) showSlide(currentSlide - 1); }}
    function toggleFullScreen() {{
      if (!document.fullscreenElement) document.documentElement.requestFullscreen();
      else if (document.exitFullscreen) document.exitFullscreen();
    }}

    document.addEventListener('keydown', (e) => {{
      if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') {{ e.preventDefault(); nextSlide(); }}
      else if (e.key === 'ArrowLeft' || e.key === 'PageUp') {{ e.preventDefault(); prevSlide(); }}
      else if (e.key === 'f' || e.key === 'F') toggleFullScreen();
      else if (e.key === 'n' || e.key === 'N') toggleNotes();
      else if (e.key === 't' || e.key === 'T') toggleTimer();
      else if (e.key === 'r' || e.key === 'R') resetTimer();
      else if (e.key === 'Home') showSlide(1);
      else if (e.key === 'End') showSlide(totalSlides);
    }});

    renderTimer();
    showSlide(1);
  </script>
</body>
</html>
"""
    html_file = out_path / "index.html"
    html_file.write_text(sanitize_no_em_dash(html_content), encoding="utf-8")

    # 3. Generate Native 16:9 PPTX for Google Slides (including ALL slides + Speaker Notes)
    pptx_file = out_path / "slides.pptx"
    has_pptx = False
    try:
        from pptx import Presentation
        from pptx.dml.color import RGBColor
        from pptx.enum.shapes import MSO_SHAPE
        from pptx.enum.text import PP_ALIGN
        from pptx.util import Inches, Pt

        prs = Presentation()
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)
        blank_slide_layout = prs.slide_layouts[6]

        BG_COLOR = RGBColor(15, 23, 42)
        TITLE_COLOR = RGBColor(56, 189, 248)
        SUB_COLOR = RGBColor(129, 140, 248)
        TEXT_COLOR = RGBColor(241, 245, 249)

        def add_bg(slide):
            shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
            shape.fill.solid()
            shape.fill.fore_color.rgb = BG_COLOR
            shape.line.fill.background()

        for s in deck_slides:
            slide = prs.slides.add_slide(blank_slide_layout)
            add_bg(slide)
            if s["kind"] == "lead":
                tb = slide.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(11.333), Inches(4.2))
                tf = tb.text_frame
                tf.word_wrap = True
                p1 = tf.paragraphs[0]
                p1.text = s["title"]
                p1.font.size = Pt(38)
                p1.font.bold = True
                p1.font.color.rgb = TITLE_COLOR
                p1.alignment = PP_ALIGN.CENTER

                p2 = tf.add_paragraph()
                p2.text = f"\n{s['subtitle']}"
                p2.font.size = Pt(22)
                p2.font.color.rgb = SUB_COLOR
                p2.alignment = PP_ALIGN.CENTER

                for b in s["bullets"]:
                    pb = tf.add_paragraph()
                    pb.text = f"\n{b}"
                    pb.font.size = Pt(15)
                    pb.font.color.rgb = TEXT_COLOR
                    pb.alignment = PP_ALIGN.CENTER
            else:
                tb = slide.shapes.add_textbox(Inches(0.9), Inches(0.7), Inches(11.5), Inches(6.1))
                tf = tb.text_frame
                tf.word_wrap = True
                p = tf.paragraphs[0]
                p.text = f"[{s['badge']}] {s['title']}"
                p.font.size = Pt(28)
                p.font.bold = True
                p.font.color.rgb = TITLE_COLOR

                if s.get("subtitle"):
                    ps = tf.add_paragraph()
                    ps.text = s["subtitle"]
                    ps.font.size = Pt(16)
                    ps.font.color.rgb = SUB_COLOR

                for b in s["bullets"][:6]:
                    pb = tf.add_paragraph()
                    pb.text = f"- {b}"
                    pb.font.size = Pt(18)
                    pb.font.color.rgb = TEXT_COLOR

                if s.get("code"):
                    pc = tf.add_paragraph()
                    pc.text = f"\n{s['code']}"
                    pc.font.size = Pt(13)
                    pc.font.color.rgb = SUB_COLOR

            if s.get("notes"):
                slide.notes_slide.notes_text_frame.text = sanitize_no_em_dash(s["notes"])

        prs.save(str(pptx_file))
        has_pptx = True
    except ImportError:
        pass

    # 4. Generate Full Multi-Slide Google Apps Script (create_google_slides.gs)
    gs_slides_payload = json.dumps(
        [
            {
                "kind": s["kind"],
                "title": f"[{s['badge']}] {s['title']}" if s["kind"] != "lead" else s["title"],
                "subtitle": s.get("subtitle", ""),
                "body": "\n".join([f"- {b}" for b in s["bullets"]] + ([f"\n{s['code']}"] if s.get("code") else [])),
                "notes": s.get("notes", ""),
            }
            for s in deck_slides
        ],
        ensure_ascii=False,
    )
    gas_content = f"""/**
 * Google Apps Script to build the full Google Slides deck directly in Google Drive.
 *
 * Instructions:
 * 1. Open https://script.google.com/
 * 2. Create a New Project, paste this code, and click 'Run' -> 'createWorkshopSlides'.
 * 3. A complete Google Slides presentation with speaker notes will be created in your Google Drive.
 */
function createWorkshopSlides() {{
  const deckTitle = {json.dumps(title + " - Presentation", ensure_ascii=False)};
  const slidesSpec = {gs_slides_payload};
  const deck = SlidesApp.create(deckTitle);

  slidesSpec.forEach((spec, idx) => {{
    const slide = idx === 0 ? deck.getSlides()[0] : deck.appendSlide(SlidesApp.PredefinedLayout.BLANK);
    slide.getBackground().setSolidFill("#0f172a");

    const titleBox = slide.insertTextBox(spec.title, 45, 35, 630, 65);
    titleBox.getText().getTextStyle().setFontSize(22).setForegroundColor("#38bdf8").setBold(true);

    if (spec.subtitle) {{
      const subBox = slide.insertTextBox(spec.subtitle, 45, 95, 630, 35);
      subBox.getText().getTextStyle().setFontSize(14).setForegroundColor("#818cf8");
    }}

    if (spec.body) {{
      const bodyBox = slide.insertTextBox(spec.body, 45, 135, 630, 240);
      bodyBox.getText().getTextStyle().setFontSize(13).setForegroundColor("#f8fafc");
    }}

    if (spec.notes) {{
      slide.getNotesPage().getSpeakerNotesShape().getText().setText(spec.notes);
    }}
  }});

  Logger.log("[OK] Google Slides created successfully (" + slidesSpec.length + " slides): " + deck.getUrl());
}}
"""
    gas_file = out_path / "create_google_slides.gs"
    gas_file.write_text(sanitize_no_em_dash(gas_content), encoding="utf-8")

    # 5. Generate Google Slides Integration Guide & README.md
    slides_readme = f"""# Presentation Slides for {title}

> Topic: {topic}
> Duration: {duration_minutes} minutes | Event: {event_name}

---

## 1. Google Slides Import Guide

### Option A: Native PPTX Import (Recommended)
1. Open **Google Slides ([slides.google.com](https://slides.google.com))**
2. Click **Blank presentation**
3. Select **File -> Import slides**
4. Upload **`output/slides/slides.pptx`** and click **Select all slides -> Import slides**
5. All slides and Speaker Notes are imported automatically.

### Option B: Google Apps Script Automation
1. Visit [script.google.com](https://script.google.com) and create a **New project**
2. Copy and paste the contents of `output/slides/create_google_slides.gs`
3. Click **Run** (`createWorkshopSlides`) to create the full deck in Google Drive.

---

## 2. Standalone Web Presentation (Zero-Setup HTML with Timer & Speaker Notes)

Present directly in any web browser:
```bash
open output/slides/index.html
```
Keyboard shortcuts:
- `Space` / `Right Arrow`: Next slide
- `Left Arrow`: Previous slide
- `N`: Toggle Speaker Notes drawer
- `T` / `R`: Start-Pause / Reset {duration_minutes}-minute countdown timer
- `F`: Toggle Fullscreen

---

## 3. Marp Markdown & PDF Compilation

```bash
npx @marp-team/marp-cli@latest output/slides/slides.md --pdf -o output/slides/slides.pdf
```
"""
    (out_path / "README.md").write_text(sanitize_no_em_dash(slides_readme), encoding="utf-8")

    print(f"[OK] Presentation Slides generated successfully at: {out_path}")
    print(f"  - {marp_file.name} (Marp Markdown)")
    print(f"  - {html_file.name} (Interactive Web Presentation with Timer & Notes)")
    if has_pptx:
        print(f"  - {pptx_file.name} (16:9 Google Slides / PowerPoint native .pptx with Speaker Notes)")
    print(f"  - {gas_file.name} (Full {len(deck_slides)}-Slide Google Apps Script)")
    print("  - README.md (with Google Slides import guide)")

    if export_pdf:
        if shutil.which("npx"):
            print("[INFO] Compiling slides to PDF via Marp CLI...")
            pdf_out = out_path / "slides.pdf"
            subprocess.run(["npx", "-y", "@marp-team/marp-cli@latest", str(marp_file), "--pdf", "-o", str(pdf_out)], check=False)
        else:
            print("[INFO] npx not found. Open index.html in browser and press Print to PDF.")
    return True


def main():
    parser = argparse.ArgumentParser(description="Build presentation slides from Workshop Harness project")
    parser.add_argument("--target", required=True, help="Path to workshop project directory")
    parser.add_argument("--output", default=None, help="Target output directory for slides")
    parser.add_argument("--export-pdf", action="store_true", help="Export Marp slides to PDF via marp-cli")
    args = parser.parse_args()
    if not generate_slides(args.target, args.output, args.export_pdf):
        sys.exit(1)


if __name__ == "__main__":
    main()

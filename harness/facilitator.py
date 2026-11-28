# -*- coding: utf-8 -*-
"""
harness/facilitator.py - Facilitator Kit, Dynamic Duration Runbook, TA Playbook & DevContainer Generator
"""

import json
from pathlib import Path


def build_session_timeline(duration_minutes: int) -> list:
    """Calculate proportional session timeline blocks (adds a break automatically for >= 90 min sessions)."""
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


def render_runbook(
    name: str,
    topic: str,
    stack_str: str,
    provider_label: str,
    primary_api_key_env: str,
    default_cloud_model: str,
    default_flagship_model: str,
    default_local_model: str,
    default_local_embedding_model: str,
    duration_minutes: int,
    lang: str,
) -> str:
    """Render facilitator & TA RUNBOOK.md with dynamic timeline, pre-stage checklist, and rate-limit plan."""
    blocks = build_session_timeline(duration_minutes)

    def _fmt_range(b: dict) -> str:
        return f"{b['start']:02d}m - {b['end']:02d}m"

    if lang == "ko":
        timeline_lines = []
        for b in blocks:
            r = _fmt_range(b)
            if b["key"] == "opening":
                timeline_lines.append(
                    f"### {r}: 오프닝 및 개발 환경 점검 ({b['minutes']}분)\n"
                    f"- **Facilitator**: `SETUP_GUIDE.md` 핵심 준비 사항과 전체 아키텍처를 소개하고 `./scripts/check_env.sh` 실행 화면을 시연합니다.\n"
                    f"- **TA**: 환경 체크 에러가 난 참가자를 1:1로 지원하고, 저사양/사내 보안 노트북 참가자는 Google Colab(`output/colab/workshop_starter.ipynb`) 또는 GitHub Codespaces(`.devcontainer/`)로 즉시 안내합니다."
                )
            elif b["key"] == "lab1":
                timeline_lines.append(
                    f"### {r}: Lab 01 - 환경 설정 및 클라이언트 동작 확인 ({b['minutes']}분)\n"
                    f"- **Facilitator**: `workshop/01_starter` 구조를 설명하고 `TODO: [Lab 01]` 연결 코드를 라이브로 작성합니다.\n"
                    f"- **TA**: `.env` 파일의 `{primary_api_key_env}` 입력 또는 로컬 Ollama(`ollama serve`, 포트 `11434`) 실행을 돕습니다."
                )
            elif b["key"] == "lab2":
                timeline_lines.append(
                    f"### {r}: Lab 02 - Structured Output (JSON 스키마 응답) 및 Tool Calling ({b['minutes']}분)\n"
                    f"- **Facilitator**: `prompt-pack/README.md`의 JSON 스키마 정의와 툴 콜링·서브 에이전트 라우팅을 시연합니다.\n"
                    f"- **TA**: 스키마 검증 에러, 429 Rate Limit, 포트 충돌을 빠르게 해결합니다. Lab 01에서 막힌 참가자는 `workshop/02_final` 체크포인트로 합류시킵니다."
                )
            elif b["key"] == "break":
                timeline_lines.append(
                    f"### {r}: 휴식 및 중간 환경 점검 ({b['minutes']}분)\n"
                    f"- **Facilitator / TA**: 진행이 늦어진 참가자의 환경을 복구하고 Lab 03 실행 준비를 확인합니다."
                )
            elif b["key"] == "lab3":
                timeline_lines.append(
                    f"### {r}: Lab 03 - End-to-End 파이프라인 실행 및 검증 ({b['minutes']}분)\n"
                    f"- **Facilitator**: `workshop/02_final` 정답 코드를 함께 리뷰하고 `python3 scripts/verify_workshop.py .` 검증을 실행합니다.\n"
                    f"- **TA**: 참가자별 최종 실행 결과를 확인하고 챌린지 과제를 안내합니다."
                )
            elif b["key"] == "qa":
                timeline_lines.append(
                    f"### {r}: Q&A, 핵심 정리 및 설문 ({b['minutes']}분)\n"
                    f"- **Facilitator**: 핵심 내용을 요약하고 PDF 핸드아웃(`output/pdf/`), GitHub 레포, 피드백 설문 링크를 공유합니다."
                )
        timeline_md = "\n\n".join(timeline_lines)
        return f"""# 진행자 및 TA 런북 (Runbook): {name}

- **세션 주제**: {topic}
- **세션 시간**: 총 {duration_minutes}분
- **기술 스택**: `{stack_str}`
- **기본 클라우드 프로바이더**: {provider_label} (`{primary_api_key_env}`)
- **사용 모델**: 클라우드 `{default_cloud_model}` | 코디네이터 `{default_flagship_model}` | 로컬 `{default_local_model}` | 로컬 멀티모달 임베딩 `{default_local_embedding_model}`
- **발표자 (Facilitator)**: 리드 진행자
- **현장 서포트 (TA)**: 실습 지원 TA 팀
- **관련 진행 자료**: [행사 공지 및 설문 템플릿](./docs/facilitator/EVENT_COMMS.md) | [TA 현장 대응 카드](./docs/facilitator/TA_PLAYBOOK.md) | [발표자 치트시트](./docs/facilitator/SPEAKER_CHEATSHEET.md)

---

## 무대 투입 10분 전 드라이런 체크리스트

- [ ] **시크릿 노출 방지**: 화면 공유 전 `.env` 탭을 닫고 터미널 환경 변수 출력 명령(`env`, `printenv`)을 실행하지 않도록 확인합니다.
- [ ] **가독성 확보**: IDE 및 터미널 폰트 크기를 `18pt - 20pt`로 키우고, 밝은 행사장에서는 라이트 테마를 고려합니다.
- [ ] **방해 금지 모드**: OS 알림(Slack, 메신저, 메일)을 모두 끕니다.
- [ ] **데모 예열**: `workshop/02_final` 정답 코드를 미리 한 번 실행해 API 키와 네트워크가 정상인지 확인합니다.
- [ ] **비상 플랜 확인**: 행사장 와이파이 장애 시 `output/colab/`, `.devcontainer/`, `scripts/bundle_offline_assets.sh` 폴백 경로를 열어 둡니다.

---

## 세션 타임라인 (총 {duration_minutes}분)

{timeline_md}

---

## API 비용, 크레딧 및 Rate Limit (429 / 403) 비상 대응

| 현장 상황 | 원인 | 즉시 대응 방법 |
| :--- | :--- | :--- |
| **HTTP 429 (Rate Limit)** | 행사장 공용 와이파이 동일 공인 IP 동시 호출 또는 무료 티어 RPM 초과 | 호출 간격(1-2초) 안내, 경량 모델(`gemini-4-hydrogen` / `gemini-3.8-flash`) 또는 로컬 Ollama(`{default_local_model}`)로 즉시 전환 |
| **HTTP 403 / Quota Exceeded** | 유료 모델(`{default_cloud_model}`, `{default_flagship_model}`) 사용 시 결제 수단(Billing) 미등록 | 사전 배포한 크레딧 쿠폰 적용 또는 무료 티어 지원 모델/로컬 모델로 전환 |
| **1인당 예상 API 비용** | 60-120분 실습 기준 평균 20-40회 요청 | 1인당 약 USD 0.05 - 0.30 수준 (50명 기준 총 USD 15 이내, 캐싱/경량 모델 병행 시 더 절감) |

---

## 중간 체크포인트 복구 전략

- Lab 01에서 환경 설정이 지연된 참가자는 시간을 지체하지 말고 아래 순서로 바로 합류시킵니다.
  1. **클라우드 즉시 합류**: GitHub Codespaces(`.devcontainer/devcontainer.json`) 또는 Google Colab(`output/colab/workshop_starter.ipynb`) 실행
  2. **정답 코드 점프**: `workshop/02_final` 디렉터리로 이동해 Lab 02/03부터 함께 실행
"""

    timeline_lines = []
    for b in blocks:
        r = _fmt_range(b)
        if b["key"] == "opening":
            timeline_lines.append(
                f"### {r}: Opening & Environment Verification ({b['minutes']} min)\n"
                f"- **Facilitator**: Walk through `SETUP_GUIDE.md`, architecture overview, and demo `./scripts/check_env.sh`.\n"
                f"- **TA**: Help attendees with setup errors; route low-RAM or locked-down corporate laptops to Google Colab (`output/colab/workshop_starter.ipynb`) or GitHub Codespaces (`.devcontainer/`)."
            )
        elif b["key"] == "lab1":
            timeline_lines.append(
                f"### {r}: Lab 01 - Environment Setup & Client Smoke Test ({b['minutes']} min)\n"
                f"- **Facilitator**: Explain `workshop/01_starter` layout and live-code `TODO: [Lab 01]`.\n"
                f"- **TA**: Assist with `{primary_api_key_env}` in `.env` or local Ollama server (`ollama serve` on port `11434`)."
            )
        elif b["key"] == "lab2":
            timeline_lines.append(
                f"### {r}: Lab 02 - Structured Outputs, Tool Calling & Agent Routing ({b['minutes']} min)\n"
                f"- **Facilitator**: Demo typed Output Schema (`prompt-pack/README.md`) and tool/sub-agent integration.\n"
                f"- **TA**: Resolve schema errors, HTTP 429 rate limits, or port collisions; jump blocked attendees to `workshop/02_final`."
            )
        elif b["key"] == "break":
            timeline_lines.append(
                f"### {r}: Break & Mid-Session Catch-Up ({b['minutes']} min)\n"
                f"- **Facilitator / TA**: Unblock lagging attendees and confirm everyone is ready for Lab 03."
            )
        elif b["key"] == "lab3":
            timeline_lines.append(
                f"### {r}: Lab 03 - End-to-End Pipeline & Verification ({b['minutes']} min)\n"
                f"- **Facilitator**: Walk through `workshop/02_final` and run `python3 scripts/verify_workshop.py .`.\n"
                f"- **TA**: Confirm completion checkpoints and guide fast finishers to challenge tasks."
            )
        elif b["key"] == "qa":
            timeline_lines.append(
                f"### {r}: Q&A, Wrap-Up & Feedback Survey ({b['minutes']} min)\n"
                f"- **Facilitator**: Summarize key takeaways and share PDF handouts (`output/pdf/`), repo link, and survey."
            )
    timeline_md = "\n\n".join(timeline_lines)
    return f"""# Facilitator & TA Runbook: {name}

- **Session Title**: {topic}
- **Session Duration**: {duration_minutes} Minutes
- **Tech Stack**: `{stack_str}`
- **Primary Cloud Provider**: {provider_label} (`{primary_api_key_env}`)
- **Primary Cloud Model**: `{default_cloud_model}` | **Coordinator**: `{default_flagship_model}` | **Local Model**: `{default_local_model}` | **Local Multimodal Embedding**: `{default_local_embedding_model}`
- **Facilitator**: Workshop Lead Facilitator
- **Teaching Assistants (TA)**: Roaming TA Team
- **Facilitator Kit**: [Event Comms & Survey](./docs/facilitator/EVENT_COMMS.md) | [TA Playbook](./docs/facilitator/TA_PLAYBOOK.md) | [Speaker Cheatsheet](./docs/facilitator/SPEAKER_CHEATSHEET.md)

---

## T-10 Min Pre-Stage Dry-Run Checklist

- [ ] **Secret Hygiene**: Close `.env` editor tabs before screen sharing and avoid running `env` / `printenv` on projector.
- [ ] **Readability**: Set IDE and terminal font size to `18pt - 20pt`; test contrast on the venue projector.
- [ ] **Do Not Disturb**: Enable OS Do Not Disturb mode to silence Slack, email, and calendar popups.
- [ ] **Warm-Up Run**: Execute `workshop/02_final` once on venue WiFi to verify API key and outbound access.
- [ ] **Fallback Ready**: Keep `output/colab/`, `.devcontainer/`, and `scripts/bundle_offline_assets.sh` ready for WiFi outages.

---

## Session Timeline ({duration_minutes} Minutes)

{timeline_md}

---

## API Cost, Credits & Rate Limit (429 / 403) Contingency Plan

| Incident | Root Cause | Immediate Mitigation |
| :--- | :--- | :--- |
| **HTTP 429 (Rate Limit)** | Shared venue NAT IP burst or free-tier RPM limit | Stagger requests by 1-2s, switch to fast tier (`gemini-4-hydrogen` / `gemini-3.8-flash`) or local Ollama (`{default_local_model}`) |
| **HTTP 403 / Quota Exceeded** | Paid model (`{default_cloud_model}`, `{default_flagship_model}`) called without billing enabled | Redeem workshop credit coupon or switch to free-tier / local fallback model |
| **Estimated Cost per Attendee** | 20-40 requests across a 60-120 min session | ~USD 0.05 - 0.30 per attendee (~USD 15 total for 50 attendees) |

---

## Mid-Session Checkpoint Recovery Strategy

- If an attendee is blocked on Lab 01 for more than 5 minutes, move them immediately to:
  1. **Zero-Setup Cloud Fallback**: GitHub Codespaces (`.devcontainer/devcontainer.json`) or Google Colab (`output/colab/workshop_starter.ipynb`).
  2. **Reference Checkpoint Jump**: Switch to `workshop/02_final` so they can follow Lab 02 and Lab 03 live.
"""


def generate_facilitator_kit(
    project_dir: Path,
    name: str,
    topic: str,
    stack: list,
    provider_label: str,
    primary_api_key_env: str,
    default_cloud_model: str,
    default_flagship_model: str,
    default_local_model: str,
    duration_minutes: int,
    lang: str,
) -> None:
    """Generate docs/facilitator/ (EVENT_COMMS.md, TA_PLAYBOOK.md, SPEAKER_CHEATSHEET.md) and .devcontainer/devcontainer.json."""
    fac_dir = project_dir / "docs" / "facilitator"
    fac_dir.mkdir(parents=True, exist_ok=True)
    stack_str = ", ".join(stack)

    if lang == "ko":
        event_comms_md = f"""# 행사 공지, 사전 안내 및 사후 설문 템플릿: {name}

퍼실리테이터가 행사 등록 페이지(GDG, Festa, Luma 등), 참가자 사전 안내 메일, 세션 종료 후 팔로업에 바로 복사해 사용할 수 있는 템플릿입니다.

---

## 1. 행사 등록 페이지 소개문 (Abstract)

- **세션명**: {topic}
- **진행 시간**: {duration_minutes}분 (핸즈온 실습)
- **사용 기술 스택**: `{stack_str}` ({provider_label} / `{default_cloud_model}`)
- **권장 대상**: AI 에이전트 또는 LLM 애플리케이션을 직접 코드로 구현해 보고 싶은 개발자, 학생, 테크 리드
- **사전 준비물**:
  - 개인 노트북 및 충전기
  - Git, Python 3.10+ (또는 스택별 런타임), `{primary_api_key_env}` 사전 발급
  - 로컬 설치가 어려운 경우 GitHub 계정(Codespaces) 또는 Google 계정(Colab) 준비
- **이 세션에서 얻어가는 것**:
  1. `{default_cloud_model}` 기반 최신 SDK 클라이언트 구성 및 동작 확인
  2. JSON 스키마 기반 Structured Output과 Tool Calling / 에이전트 라우팅 구현
  3. 실무에서 바로 재사용할 수 있는 End-to-End 파이프라인 및 검증 스크립트

---

## 2. D-3 / D-1 참가자 사전 안내 메일·슬랙 공지

제목: [사전 준비 안내] {topic} 핸즈온 워크숍 ({duration_minutes}분)

안녕하세요, **{topic}** 워크숍 진행자입니다.
행사장 와이파이 혼잡으로 설치가 지연되는 일을 막기 위해 **참석 전 10분만 투자해 아래 3가지를 미리 완료**해 주세요.

1. 레포지토리 클론 및 패키지 설치 (`SETUP_GUIDE.md` 참고)
2. `{primary_api_key_env}` 발급 후 `.env` 파일 설정
3. 터미널에서 `./scripts/check_env.sh` (Windows: `.\\scripts\\check_env.ps1`) 실행 후 `[PASS]` 확인

사내 보안 정책이나 노트북 사양 문제로 로컬 설치가 어렵다면, 행사 당일 브라우저에서 바로 실행하는 **GitHub Codespaces** 또는 **Google Colab** 환경을 안내해 드립니다. 행사장에서 뵙겠습니다!

---

## 3. D+1 사후 팔로업 공지 및 피드백 설문 문항

### 사후 안내문
참석해 주셔서 감사합니다! 오늘 실습한 코드, 슬라이드, PDF 핸드아웃은 모두 워크숍 GitHub 레포지토리에서 계속 확인하실 수 있습니다.

### 권장 피드백 설문 문항 (Google Forms / Typeform)
1. **전반적인 세션 만족도** (1-5점 척도 / NPS)
2. **실습 난이도는 어땠나요?** (너무 쉬움 / 적절함 / 약간 어려움 / 많이 어려움)
3. **진행 시간({duration_minutes}분) 대비 실습 분량은 적절했나요?** (여유 있음 / 적절함 / 촉박함)
4. **사전 환경 세팅(`SETUP_GUIDE.md`, `check_env.sh`)이 도움이 되었나요?** (1-5점)
5. **가장 유용했던 Lab과 개선이 필요한 점** (주관식)
"""

        ta_playbook_md = f"""# TA (현장 서포트) 1페이지 대응 카드: {name}

## 현장 운영 원칙

1. **3분 타임박스 규칙**: 한 참가자의 로컬 환경 이슈가 3분 이상 길어지면 즉시 **GitHub Codespaces (`.devcontainer/`)** 또는 **Google Colab (`output/colab/workshop_starter.ipynb`)**로 전환시켜 본 진도를 놓치지 않게 합니다.
2. **신호 프로토콜**: 도움이 필요한 참가자는 손을 들거나 빨간 포스트잇을 노트북 상단에 붙이도록 안내합니다.
3. **체크포인트 합류**: Lab 01에서 뒤처진 참가자는 Lab 02 시작 시 `workshop/02_final` 정답 코드로 바로 합류시킵니다.

---

## 현장 에러 TOP 10 즉석 처방전

| 증상 / 에러 메시지 | 원인 | 즉석 해결 명령 / 조치 |
| :--- | :--- | :--- |
| `Permission denied` (`./scripts/check_env.sh`) | 실행 권한 누락 | `chmod +x scripts/*.sh && ./scripts/check_env.sh` |
| PowerShell `running scripts is disabled` | Windows 실행 정책 차단 | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` |
| `API key not found` / `401 Unauthorized` | `.env` 미생성 또는 미로딩 | `cp .env.sample .env` 후 키 입력, `set -a && source .env && set +a` |
| `429 Too Many Requests` (Rate Limit) | 공용 IP 동시 호출 / 무료 티어 한도 | 2초 대기 후 재시도, 또는 `gemini-4-hydrogen` / 로컬 Ollama(`{default_local_model}`) 전환 |
| `403 Permission Denied` / `Quota Exceeded` | 유료 모델 Billing 미등록 | 크레딧 코드 등록 또는 무료 티어/로컬 모델로 전환 |
| `Address already in use` (포트 8000 / 8001 / 11434) | 기존 프로세스 점유 | ADK는 `adk web --port 8080`, MCP 서버는 포트 `8001`(`--port 8001`), Ollama는 재실행 불필요 |
| `MCP connection refused` / `google-adk[mcp]` 누락 | MCP 서버 미기동 또는 `[mcp]` extra 미설치 | 터미널 1에서 `python3 workshop/02_final/mcp_server.py --port 8001` 실행, `uv add "google-adk[mcp]"` 설치 및 URL 경로 `/mcp` 확인 |
| `CUDA OOM` / 노트북 프리징 | 8GB RAM에서 대형 로컬 모델 실행 | `ollama pull gemma4:e2b` 경량 태그 전환 또는 Colab/클라우드 API 사용 |
| `SSL: CERTIFICATE_VERIFY_FAILED` | 사내 보안 프록시/방화벽 | 개인 모바일 핫스팟 또는 GitHub Codespaces 사용 안내 |
| `uv: command not found` | 설치 후 PATH 미반영 | 터미널 재시작 또는 `export PATH="$HOME/.local/bin:$PATH"` |
| `ModuleNotFoundError` | 전역 Python으로 실행됨 | `uv sync` 후 `uv run python main.py`로 실행 |
"""

        speaker_cheatsheet_md = f"""# 발표자 라이브 코딩 치트시트 및 스피커 노트: {name}

무대에서 타이핑 실수를 줄이고 세션 흐름({duration_minutes}분)을 매끄럽게 유지하기 위한 진행자 전용 노트입니다.

---

## 구간별 전환 멘트 (Speaker Notes)

- **오프닝**: "오늘 {duration_minutes}분 동안 **{topic}**을 직접 코드로 완성해 봅니다. 먼저 `./scripts/check_env.sh`를 실행해서 모두 같은 출발선에 있는지 확인하겠습니다."
- **Lab 01 진입**: "`workshop/01_starter`를 열어주세요. `TODO: [Lab 01]` 부분을 채워 `{default_cloud_model}` 첫 응답을 받아보는 것이 목표입니다."
- **Lab 02 진입**: "이제 단순 텍스트 응답을 넘어 JSON 스키마로 타입이 보장되는 Structured Output과 Tool Calling을 붙여보겠습니다."
- **Lab 03 진입**: "마지막으로 `workshop/02_final` 전체 파이프라인을 실행하고 `verify_workshop.py`로 자동 검증까지 마무리하겠습니다."
- **마무리**: "오늘 만든 코드는 그대로 팀 프로젝트 보일러플레이트로 쓰실 수 있습니다. QR 코드로 피드백 설문 부탁드립니다."

---

## 무대 복붙용 핵심 커맨드

```bash
# 1. 환경 점검
./scripts/check_env.sh

# 2. 스타터 코드 실행
cd workshop/01_starter && ./run.sh

# 3. 정답 코드 실행
cd ../02_final && ./run.sh

# 4. 전체 무결성 검증
cd ../.. && python3 scripts/verify_workshop.py .
```
"""
    else:
        event_comms_md = f"""# Event Comms, Pre-Event Email & Post-Event Survey Templates: {name}

Copy-paste templates for event listing pages (GDG, Luma, Meetup), attendee pre-event announcements, and post-workshop follow-up.

---

## 1. Event Listing Abstract

- **Title**: {topic}
- **Duration**: {duration_minutes} Minutes (Hands-on Lab)
- **Tech Stack**: `{stack_str}` ({provider_label} / `{default_cloud_model}`)
- **Target Audience**: Developers, students, and engineering leads who want hands-on experience building production AI workflows.
- **Prerequisites**:
  - Personal laptop and charger
  - Git, Python 3.10+ (or stack runtime), and `{primary_api_key_env}` provisioned in advance
  - GitHub account (Codespaces) or Google account (Colab) as zero-setup cloud fallback
- **Key Takeaways**:
  1. Configure and smoke-test a modern `{default_cloud_model}` client
  2. Implement typed Structured Outputs and Tool Calling / agent routing
  3. Validate an end-to-end pipeline with automated verification scripts

---

## 2. D-3 / D-1 Pre-Event Attendee Email / Slack Post

Subject: [Action Required] Pre-Event Setup for {topic} ({duration_minutes} min)

Hi everyone, we are excited to host **{topic}**!
To avoid venue WiFi bottlenecks during the session, please spend 10 minutes completing these 3 steps before arriving:

1. Clone the workshop repository and install dependencies (see `SETUP_GUIDE.md`)
2. Provision `{primary_api_key_env}` and configure `.env`
3. Run `./scripts/check_env.sh` (Windows: `.\\scripts\\check_env.ps1`) and confirm `[PASS]`

If your corporate laptop blocks local installs, you can launch **GitHub Codespaces** or **Google Colab** directly in your browser on the day of the event. See you there!

---

## 3. D+1 Follow-Up & Feedback Survey Questions

### Follow-Up Message
Thank you for joining! All lab code, slides, and PDF handouts remain available in the workshop GitHub repository.

### Recommended Feedback Survey Questions (Google Forms / Typeform)
1. **Overall session satisfaction** (1-5 scale / NPS)
2. **How was the technical difficulty?** (Too easy / Just right / Slightly challenging / Too hard)
3. **How was the pacing for {duration_minutes} minutes?** (Too slow / Just right / Too fast)
4. **How helpful was the pre-event setup guide (`SETUP_GUIDE.md`, `check_env.sh`)?** (1-5 scale)
5. **Which lab was most valuable, and what should we improve next time?** (Open text)
"""

        ta_playbook_md = f"""# TA 1-Page Field Playbook: {name}

## Ground Rules

1. **3-Minute Timebox Rule**: If a local environment issue takes longer than 3 minutes, immediately move the attendee to **GitHub Codespaces (`.devcontainer/`)** or **Google Colab (`output/colab/workshop_starter.ipynb`)** so they do not miss the core labs.
2. **Help Signal Protocol**: Ask attendees to raise a hand or place a red sticky note on their laptop lid when blocked.
3. **Checkpoint Catch-Up**: If an attendee is still stuck on Lab 01 when Lab 02 starts, jump them straight into `workshop/02_final`.

---

## Top 10 Live Workshop Errors & Instant Fixes

| Symptom / Error | Root Cause | Instant Fix |
| :--- | :--- | :--- |
| `Permission denied` (`./scripts/check_env.sh`) | Missing execute bit | `chmod +x scripts/*.sh && ./scripts/check_env.sh` |
| PowerShell `running scripts is disabled` | Windows ExecutionPolicy | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` |
| `API key not found` / `401 Unauthorized` | Missing or unloaded `.env` | `cp .env.sample .env`, add key, run `set -a && source .env && set +a` |
| `429 Too Many Requests` (Rate Limit) | Shared venue IP burst / free tier | Wait 2s and retry, or switch to `gemini-4-hydrogen` / local Ollama (`{default_local_model}`) |
| `403 Permission Denied` / `Quota Exceeded` | Paid model without billing enabled | Apply credit code or switch to free-tier / local fallback model |
| `Address already in use` (8000 / 8001 / 11434) | Port already bound | Use `adk web --port 8080`, run MCP server on port `8001` (`--port 8001`); for Ollama, service is already running |
| `MCP connection refused` / missing `google-adk[mcp]` | MCP server stopped or `[mcp]` extra missing | Start `python3 workshop/02_final/mcp_server.py --port 8001` in terminal 1, install `uv add "google-adk[mcp]"`, and verify `/mcp` path |
| `CUDA OOM` / laptop freeze | Large local model on 8GB RAM | Switch to `ollama pull gemma4:e2b` or cloud API / Colab |
| `SSL: CERTIFICATE_VERIFY_FAILED` | Corporate firewall / proxy | Switch to mobile hotspot or GitHub Codespaces |
| `uv: command not found` | PATH not refreshed | Restart shell or run `export PATH="$HOME/.local/bin:$PATH"` |
| `ModuleNotFoundError` | Running system Python instead of venv | Run `uv sync` then `uv run python main.py` |
"""

        speaker_cheatsheet_md = f"""# Facilitator Live-Coding Cheatsheet & Speaker Notes: {name}

Quick transition scripts and stage copy-paste commands for a smooth {duration_minutes}-minute session.

---

## Section Transition Speaker Notes

- **Opening**: "Over the next {duration_minutes} minutes we will build **{topic}** end-to-end. Let's run `./scripts/check_env.sh` together to make sure everyone starts green."
- **Entering Lab 01**: "Open `workshop/01_starter`. Our goal is to complete `TODO: [Lab 01]` and get a verified first response from `{default_cloud_model}`."
- **Entering Lab 02**: "Now let's upgrade from raw text to type-safe JSON Structured Outputs and Tool Calling."
- **Entering Lab 03**: "Let's inspect `workshop/02_final` and run `verify_workshop.py` to validate the full pipeline."
- **Wrap-Up**: "Feel free to reuse this repository as your starter template. Please scan the QR code to share your feedback."

---

## Stage Copy-Paste Commands

```bash
# 1. Environment Check
./scripts/check_env.sh

# 2. Run Starter Code
cd workshop/01_starter && ./run.sh

# 3. Run Reference Solution
cd ../02_final && ./run.sh

# 4. Run Integrity Verification
cd ../.. && python3 scripts/verify_workshop.py .
```
"""

    (fac_dir / "EVENT_COMMS.md").write_text(event_comms_md, encoding="utf-8")
    (fac_dir / "TA_PLAYBOOK.md").write_text(ta_playbook_md, encoding="utf-8")
    (fac_dir / "SPEAKER_CHEATSHEET.md").write_text(speaker_cheatsheet_md, encoding="utf-8")

    # Generate stack-aware .devcontainer/devcontainer.json for GitHub Codespaces zero-setup fallback
    devcontainer_dir = project_dir / ".devcontainer"
    devcontainer_dir.mkdir(parents=True, exist_ok=True)

    is_ts = any(k in stack for k in ["typescript", "ts", "node", "javascript"])
    is_go = any(k in stack for k in ["go", "golang"])
    is_java_or_kt = any(k in stack for k in ["java", "kotlin", "android"])
    is_adk = any(k in stack for k in ["adk", "agents-cli", "google-adk", "google-agents-cli"])

    if is_ts and not is_adk:
        base_image = "mcr.microsoft.com/devcontainers/typescript-node:22"
        post_create = "cd workshop/01_starter && npm install"
        extensions = ["dbaeumer.vscode-eslint", "esbenp.prettier-vscode"]
    elif is_go and not is_adk:
        base_image = "mcr.microsoft.com/devcontainers/go:1.23"
        post_create = "cd workshop/01_starter && go mod download"
        extensions = ["golang.go"]
    elif is_java_or_kt and not is_adk:
        base_image = "mcr.microsoft.com/devcontainers/java:21"
        post_create = "chmod +x scripts/*.sh"
        extensions = ["vscjava.vscode-java-pack"]
    else:
        base_image = "mcr.microsoft.com/devcontainers/python:3.12"
        post_create = "curl -LsSf https://astral.sh/uv/install.sh | sh && export PATH=\"$HOME/.local/bin:$PATH\" && uv sync"
        extensions = ["ms-python.python", "charliermarsh.ruff"]

    has_mcp = any(k in stack for k in ["mcp", "fastmcp"])
    forward_ports = [8000] if is_adk else []
    if has_mcp:
        forward_ports.append(8001)
    if any(k in stack for k in ["ollama", "gemma", "embeddinggemma"]):
        forward_ports.append(11434)

    remote_env = {
        primary_api_key_env: f"${{localEnv:{primary_api_key_env}}}",
    }
    if has_mcp:
        remote_env["MCP_SERVER_URL"] = "http://127.0.0.1:8001/mcp"

    devcontainer_cfg = {
        "name": f"{name} Workshop",
        "image": base_image,
        "postCreateCommand": post_create,
        "forwardPorts": forward_ports,
        "customizations": {
            "vscode": {
                "extensions": extensions,
            }
        },
        "remoteEnv": remote_env,
    }
    (devcontainer_dir / "devcontainer.json").write_text(
        json.dumps(devcontainer_cfg, indent=2) + "\n",
        encoding="utf-8",
    )

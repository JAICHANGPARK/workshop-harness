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


def get_stack_commands(
    stack: list,
    primary_api_key_env: str = "GEMINI_API_KEY",
    default_cloud_model: str = "gemini-helium",
    default_local_model: str = "gemma4:e4b",
) -> dict:
    """Return stack-aware starter/final/verify/extra commands for runbooks, cheatsheets, and slides."""
    stack_set = {s.strip().lower() for s in (stack or []) if s.strip()}
    is_adk = any(k in stack_set for k in ["adk", "agents-cli", "google-adk", "google-agents-cli"])
    has_mcp = any(k in stack_set for k in ["mcp", "fastmcp"])
    is_ts = any(k in stack_set for k in ["typescript", "ts", "node", "javascript"]) and not is_adk
    is_go = any(k in stack_set for k in ["go", "golang"]) and not is_adk
    is_flutter = any(k in stack_set for k in ["flutter", "dart", "genui", "a2ui"])
    is_android = any(k in stack_set for k in ["android", "compose", "jetpack"])
    has_image = any(k in stack_set for k in ["image-gen", "nano-banana", "image"])
    has_antigravity = any(k in stack_set for k in ["antigravity", "agy-cli", "antigravity-sdk"])
    has_openai_realtime = any(k in stack_set for k in ["openai-realtime", "openai-live"]) or default_cloud_model.startswith(("gpt-live-", "gpt-realtime-"))
    has_openai_agents = "openai-agents" in stack_set and not is_adk
    has_claude_agent_sdk = "claude-agent-sdk" in stack_set and not is_adk
    has_agent_loop = "agent-loop" in stack_set and not is_adk
    has_antigravity = any(k in stack_set for k in ["antigravity", "agy-cli", "antigravity-sdk"]) and not is_adk and not has_mcp

    if is_flutter:
        starter_cmd = "cd workshop/01_starter && flutter pub get && flutter run -d chrome"
        final_cmd = "cd workshop/02_final && flutter pub get && flutter run -d chrome"
        checkpoint_cmd = "cd workshop/02_final && flutter run -d chrome"
        extra_cmds = ["flutter analyze"]
    elif is_android:
        starter_cmd = "cd workshop/01_starter && ./gradlew assembleDebug"
        final_cmd = "cd workshop/02_final && ./gradlew assembleDebug"
        checkpoint_cmd = "cd workshop/02_final && ./gradlew assembleDebug"
        extra_cmds = ["android init", "android skills add --all"]
    elif is_ts:
        starter_cmd = "cd workshop/01_starter && npm install && npm start"
        final_cmd = "cd workshop/02_final && npm install && npm start"
        checkpoint_cmd = "cd workshop/02_final && npm start"
        extra_cmds = []
    elif is_go:
        starter_cmd = "cd workshop/01_starter && go run ."
        final_cmd = "cd workshop/02_final && go run ."
        checkpoint_cmd = "cd workshop/02_final && go run ."
        extra_cmds = ["go test ./..."]
    elif is_adk:
        starter_cmd = "python3 workshop/01_starter/main.py"
        final_cmd = "python3 workshop/02_final/main.py"
        checkpoint_cmd = "cd workshop/02_final && adk web --port 8000"
        extra_cmds = [
            "cd workshop/02_final && adk web --port 8000",
            "adk eval workshop/02_final/sre_agent workshop/02_final/evalset.json",
        ]
        if has_mcp:
            extra_cmds.insert(0, "python3 workshop/02_final/mcp_server.py --transport streamable-http --port 8001")
    elif has_mcp:
        starter_cmd = "python3 workshop/01_starter/mcp_server.py --check && python3 workshop/01_starter/main.py"
        final_cmd = "python3 workshop/02_final/mcp_server.py --check && python3 workshop/02_final/main.py"
        checkpoint_cmd = "python3 workshop/02_final/mcp_server.py --transport streamable-http --port 8001"
        extra_cmds = ["python3 workshop/02_final/mcp_server.py --transport streamable-http --port 8001"]
    elif has_openai_realtime:
        starter_cmd = "python3 workshop/01_starter/realtime_session.py --check && python3 workshop/01_starter/main.py"
        final_cmd = "python3 workshop/02_final/realtime_session.py --check && python3 workshop/02_final/main.py"
        checkpoint_cmd = "python3 workshop/02_final/realtime_session.py --check"
        extra_cmds = []
    elif has_openai_agents:
        starter_cmd = "python3 workshop/01_starter/openai_agent.py --check && python3 workshop/01_starter/main.py"
        final_cmd = "python3 workshop/02_final/openai_agent.py --check && python3 workshop/02_final/main.py"
        checkpoint_cmd = "python3 workshop/02_final/openai_agent.py --check"
        extra_cmds = []
    elif has_claude_agent_sdk:
        starter_cmd = "python3 workshop/01_starter/claude_agent.py --check && python3 workshop/01_starter/main.py"
        final_cmd = "python3 workshop/02_final/claude_agent.py --check && python3 workshop/02_final/main.py"
        checkpoint_cmd = "python3 workshop/02_final/claude_agent.py --check"
        extra_cmds = []
    elif has_agent_loop:
        starter_cmd = "python3 workshop/01_starter/react_agent.py --check && python3 workshop/01_starter/main.py"
        final_cmd = "python3 workshop/02_final/react_agent.py --check && python3 workshop/02_final/main.py"
        checkpoint_cmd = "python3 workshop/02_final/react_agent.py --check"
        extra_cmds = []
    elif has_image:
        starter_cmd = "python3 workshop/01_starter/image_studio.py --check && python3 workshop/01_starter/main.py"
        final_cmd = "python3 workshop/02_final/image_studio.py --check && python3 workshop/02_final/main.py"
        if default_cloud_model.startswith("gpt-image-"):
            checkpoint_cmd = "python3 workshop/02_final/image_studio.py --mode generate --size 1024x1024"
            extra_cmds = ["python3 workshop/02_final/image_studio.py --mode svg"]
        else:
            checkpoint_cmd = "python3 workshop/02_final/image_studio.py --mode transparent --image-size 2K"
            extra_cmds = ["python3 workshop/02_final/image_studio.py --mode layers --image-size 2K"]
    elif has_antigravity:
        starter_cmd = "python3 workshop/01_starter/antigravity_agent.py --check && python3 workshop/01_starter/main.py"
        final_cmd = "python3 workshop/02_final/antigravity_agent.py --check && python3 workshop/02_final/main.py"
        checkpoint_cmd = "agy --version && python3 workshop/02_final/antigravity_agent.py --check"
        extra_cmds = ["agy mcp"]
    else:
        starter_cmd = "python3 workshop/01_starter/main.py"
        final_cmd = "python3 workshop/02_final/main.py"
        checkpoint_cmd = "python3 workshop/02_final/main.py"
        extra_cmds = []

    return {
        "starter_cmd": starter_cmd,
        "final_cmd": final_cmd,
        "checkpoint_cmd": checkpoint_cmd,
        "verify_cmd": "python3 scripts/verify_workshop.py .",
        "extra_cmds": extra_cmds,
        "primary_api_key_env": primary_api_key_env,
        "default_cloud_model": default_cloud_model,
        "default_local_model": default_local_model,
    }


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
    facilitator: str = None,
    event_name: str = None,
    repo: str = None,
    survey_url: str = None,
) -> str:
    """Render facilitator & TA RUNBOOK.md with dynamic timeline, pre-stage checklist, and rate-limit plan."""
    blocks = build_session_timeline(duration_minutes)
    stack_list = [s.strip().lower() for s in (stack_str or "").split(",") if s.strip()]
    is_adk = any(k in stack_list for k in ["adk", "agents-cli", "google-adk", "google-agents-cli"])
    has_mcp = any(k in stack_list for k in ["mcp", "fastmcp"])
    has_image = any(k in stack_list for k in ["image-gen", "nano-banana", "image"]) and not is_adk and not has_mcp and not default_cloud_model.startswith("gpt-image-")
    has_openai_image = any(k in stack_list for k in ["image-gen", "image"]) and default_cloud_model.startswith("gpt-image-")
    has_openai_realtime = any(k in stack_list for k in ["openai-realtime", "openai-live"]) or default_cloud_model.startswith(("gpt-live-", "gpt-realtime-"))
    has_antigravity = any(k in stack_list for k in ["antigravity", "agy-cli", "antigravity-sdk"]) and not is_adk and not has_mcp and not has_image and not has_openai_image and not has_openai_realtime
    cmds = get_stack_commands(stack_list, primary_api_key_env, default_cloud_model, default_local_model)
    resolved_event = event_name or "Hands-on AI Workshop"
    resolved_facilitator = facilitator or ("리드 진행자" if lang == "ko" else "Workshop Lead Facilitator")
    resolved_repo = repo or f"YOUR_ORG/{name}"
    resolved_survey = survey_url or "https://forms.gle/YOUR_SURVEY_ID"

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
                if has_openai_image:
                    timeline_lines.append(
                        f"### {r}: Lab 01 - OpenAI GPT-Image-2.6 설정 및 투명 배경 PNG 생성 ({b['minutes']}분)\n"
                        f"- **Facilitator**: `workshop/01_starter/image_studio.py`에서 `client.images.generate` 설정을 라이브로 시연합니다.\n"
                        f"- **TA**: `.env`의 `OPENAI_API_KEY` 또는 `image_studio.py --check` 오프라인 모드를 확인합니다."
                    )
                elif has_openai_realtime:
                    timeline_lines.append(
                        f"### {r}: Lab 01 - OpenAI Realtime / GPT-Live-1.1 세션 및 Standby 설정 ({b['minutes']}분)\n"
                        f"- **Facilitator**: `workshop/01_starter/realtime_session.py`에서 `server_vad`와 `standby` 구성을 설명합니다.\n"
                        f"- **TA**: 이어폰 착용 및 `realtime_session.py --check` 통과 여부를 확인합니다."
                    )
                elif has_image:
                    timeline_lines.append(
                        f"### {r}: Lab 01 - Nano Banana 3 `v1beta` 연결 및 투명 배경 PNG 생성 ({b['minutes']}분)\n"
                        f"- **Facilitator**: `workshop/01_starter/image_studio.py` 구조를 설명하고 `background=\"transparent\"` RGBA PNG 요청을 라이브로 시연합니다.\n"
                        f"- **TA**: `.env`의 `{primary_api_key_env}`(유료 티어 권장) 또는 `image_studio.py --check` 오프라인 모드를 확인합니다."
                    )
                elif has_antigravity:
                    timeline_lines.append(
                        f"### {r}: Lab 01 - `agy` CLI 워크플로(`/plan`, `/grill-me`, `Orchestrator`) 및 `GEMINI.md` ({b['minutes']}분)\n"
                        f"- **Facilitator**: `agy --version`, `/usage` 모델 확인(`{default_cloud_model}`), 단일 세션 `/plan` + `/grill-me` 및 `Orchestrator` 모델 선택을 라이브로 시연합니다.\n"
                        f"- **TA**: `agy` PATH 누락 시 셸 재로드(`source ~/.zshrc`), 사내 프록시 차단 시 Antigravity 앱 또는 Codespaces 전환을 지원합니다."
                    )
                else:
                    timeline_lines.append(
                        f"### {r}: Lab 01 - 환경 설정 및 클라이언트 동작 확인 ({b['minutes']}분)\n"
                        f"- **Facilitator**: `workshop/01_starter` 구조를 설명하고 `TODO: [Lab 01]` 연결 코드를 라이브로 작성합니다.\n"
                        f"- **TA**: `.env` 파일의 `{primary_api_key_env}` 입력 또는 로컬 Ollama(`ollama serve`, 포트 `11434`) 실행을 돕습니다."
                    )
            elif b["key"] == "lab2":
                if has_openai_image:
                    timeline_lines.append(
                        f"### {r}: Lab 02 - 마크업 가이드 이미지 편집 (`client.images.edit`) ({b['minutes']}분)\n"
                        f"- **Facilitator**: `prompt-pack/README.md`를 따라 `client.images.edit` 기반 부분 수정을 시연합니다.\n"
                        f"- **TA**: Rate Limit 시 `gpt-image-2.6-flare` 또는 `--check` 폴백을 안내합니다."
                    )
                elif has_openai_realtime:
                    timeline_lines.append(
                        f"### {r}: Lab 02 - 실시간 음성 Tool Calling 및 추론 제어 ({b['minutes']}분)\n"
                        f"- **Facilitator**: `lookup_service_slo` 툴 선언을 Realtime 세션에 연결해 시연합니다.\n"
                        f"- **TA**: 지연 참가자는 `workshop/02_final/realtime_session.py`로 합류시킵니다."
                    )
                elif has_image:
                    timeline_lines.append(
                        f"### {r}: Lab 02 - `previous_interaction_id` 멀티턴 이미지 편집 및 해상도 제어 ({b['minutes']}분)\n"
                        f"- **Facilitator**: `prompt-pack/README.md` 체인을 따라 `previous_interaction_id` 기반 편집과 `aspect_ratio` / `1K-8K` 해상도 제어를 시연합니다.\n"
                        f"- **TA**: `403` 유료 티어 이슈 시 `--check` 또는 `gemini-nano-banana-2.1` 전환을 안내하고, 지연 참가자는 `workshop/02_final`로 합류시킵니다."
                    )
                elif has_antigravity:
                    timeline_lines.append(
                        f"### {r}: Lab 02 - 커스텀 `SKILL.md`, `agy mcp` 및 `Orchestrator` vs `/swarm` ({b['minutes']}분)\n"
                        f"- **Facilitator**: `.gemini/skills/workshop-helper/SKILL.md` 작성, `/agy-customizations`, `agy mcp` 양방향 동기화, 그리고 `Orchestrator`(단일 세션 페어링) vs `/swarm`(병렬 Git 워크트리) 차이를 시연합니다.\n"
                        f"- **TA**: YAML 프론트매터(`name`, `description`) 오타를 점검하고 지연 참가자는 `workshop/02_final`로 합류시킵니다."
                    )
                else:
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
                if has_openai_image:
                    timeline_lines.append(
                        f"### {r}: Lab 03 - SVG · 애니메이션 GIF 생성 및 자동 검증 ({b['minutes']}분)\n"
                        f"- **Facilitator**: `gpt-image-2.6-flare`로 SVG/GIF를 생성하고 `python3 scripts/verify_workshop.py .`를 실행합니다.\n"
                        f"- **TA**: 최종 실행 결과를 확인하고 챌린지 과제를 안내합니다."
                    )
                elif has_openai_realtime:
                    timeline_lines.append(
                        f"### {r}: Lab 03 - End-to-End 음성 파이프라인 및 자동 검증 ({b['minutes']}분)\n"
                        f"- **Facilitator**: `workshop/02_final/realtime_session.py --check` 및 `verify_workshop.py`를 실행합니다.\n"
                        f"- **TA**: 참가자별 최종 검증 결과를 확인합니다."
                    )
                elif has_image:
                    timeline_lines.append(
                        f"### {r}: Lab 03 - 레이어 분해(Layer Decomposition) 및 자동 검증 ({b['minutes']}분)\n"
                        f"- **Facilitator**: `thinking_level=\"high\"`로 배경/전경 RGBA 레이어를 분리하고 SynthID·C2PA 및 `python3 scripts/verify_workshop.py .`를 실행합니다.\n"
                        f"- **TA**: 레이어 수(3-4개)와 `2K` 해상도 권장 기준을 안내하고 최종 실행 결과를 확인합니다."
                    )
                elif has_antigravity:
                    timeline_lines.append(
                        f"### {r}: Lab 03 - `google-antigravity` Python SDK 자동화 및 검증 ({b['minutes']}분)\n"
                        f"- **Facilitator**: `LocalAgentConfig` 읽기 전용 기본값, `CapabilitiesConfig()`, 커스텀 툴 및 `verify_workshop.py`를 시연합니다.\n"
                        f"- **TA**: API 키 미설정 참가자가 `antigravity_agent.py --check` 오프라인 모드로 통과하는지 확인합니다."
                    )
                else:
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

- **행사명**: {resolved_event}
- **세션 주제**: {topic}
- **세션 시간**: 총 {duration_minutes}분
- **기술 스택**: `{stack_str}`
- **기본 클라우드 프로바이더**: {provider_label} (`{primary_api_key_env}`)
- **사용 모델**: 클라우드 `{default_cloud_model}` | 코디네이터 `{default_flagship_model}` | 로컬 `{default_local_model}` | 로컬 멀티모달 임베딩 `{default_local_embedding_model}`
- **발표자 (Facilitator)**: {resolved_facilitator}
- **현장 서포트 (TA)**: 실습 지원 TA 팀
- **워크숍 레포지토리**: `https://github.com/{resolved_repo}`
- **피드백 설문 링크**: {resolved_survey}
- **관련 진행 자료**: [행사 공지 및 설문 템플릿](./docs/facilitator/EVENT_COMMS.md) | [TA 현장 대응 카드](./docs/facilitator/TA_PLAYBOOK.md) | [발표자 치트시트](./docs/facilitator/SPEAKER_CHEATSHEET.md) | [행사장 사전 점검표](./docs/facilitator/VENUE_CHECKLIST.md) | [현장 안내 보드](./docs/facilitator/ROOM_SIGNAGE.md)

---

## 무대 투입 10분 전 드라이런 체크리스트

- [ ] **시크릿 노출 방지**: 화면 공유 전 `.env` 탭을 닫고 터미널 환경 변수 출력 명령(`env`, `printenv`)을 실행하지 않도록 확인합니다.
- [ ] **가독성 확보**: IDE 및 터미널 폰트 크기를 `18pt - 20pt`로 키우고, 밝은 행사장에서는 라이트 테마를 고려합니다.
- [ ] **방해 금지 모드**: OS 알림(Slack, 메신저, 메일)을 모두 끕니다.
- [ ] **데모 예열**: `{cmds['final_cmd']}` 정답 코드를 미리 한 번 실행해 API 키와 네트워크가 정상인지 확인합니다.
- [ ] **비상 플랜 확인**: 행사장 와이파이 장애 시 `output/colab/`, `.devcontainer/`, `scripts/bundle_offline_assets.sh` 폴백 경로를 열어 둡니다.

---

## 세션 타임라인 (총 {duration_minutes}분)

{timeline_md}

---

## API 비용, 크레딧 및 Rate Limit (429 / 403) 비상 대응

| 현장 상황 | 원인 | 즉시 대응 방법 |
| :--- | :--- | :--- |
| **HTTP 429 (Rate Limit)** | 행사장 공용 와이파이 동일 공인 IP 동시 호출 또는 무료 티어 RPM 초과 | 호출 간격(1-2초) 안내, 경량 모델(`gemini-helium` / `gemini-3.8-flash`) 또는 로컬 Ollama(`{default_local_model}`)로 즉시 전환 |
| **HTTP 403 / Quota Exceeded** | 유료 모델(`{default_cloud_model}`, `{default_flagship_model}`) 사용 시 결제 수단(Billing) 미등록 | {"`image_studio.py --check` 오프라인 폴백 또는 `gemini-nano-banana-2.1` / `gemini-3.1-flash-lite-image` 전환" if has_image else "사전 배포한 크레딧 쿠폰 적용 또는 무료 티어 지원 모델/로컬 모델로 전환"} |
| **1인당 예상 API 비용** | {"레이어 분해 시 레이어별 개별 이미지 과금" if has_image else "60-120분 실습 기준 평균 20-40회 요청"} | {"`image_size=\"2K\"`, `timeout=300_000` 고정 및 레이어 3-4개 이하로 제한" if has_image else "1인당 약 USD 0.05 - 0.30 수준 (50명 기준 총 USD 15 이내, 캐싱/경량 모델 병행 시 더 절감)"} |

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
            if has_image:
                timeline_lines.append(
                    f"### {r}: Lab 01 - Nano Banana 3 `v1beta` Setup & Transparent PNG ({b['minutes']} min)\n"
                    f"- **Facilitator**: Walk through `workshop/01_starter/image_studio.py` and demo `background=\"transparent\"` RGBA PNG generation.\n"
                    f"- **TA**: Verify `{primary_api_key_env}` in `.env` (paid tier recommended) or run `image_studio.py --check` offline fallback."
                )
            elif has_antigravity:
                timeline_lines.append(
                    f"### {r}: Lab 01 - `agy` CLI Workflows (`/plan`, `/grill-me`, `Orchestrator`) & `GEMINI.md` Rules ({b['minutes']} min)\n"
                    f"- **Facilitator**: Demo `agy --version`, `/usage` (`{default_cloud_model}`), single-session `/plan` + `/grill-me`, `Orchestrator` model selection, and `workshop/01_starter/GEMINI.md`.\n"
                    f"- **TA**: Reload shell (`source ~/.zshrc`) on missing `agy` PATH, or route proxy-blocked laptops to Antigravity App / Codespaces."
                )
            else:
                timeline_lines.append(
                    f"### {r}: Lab 01 - Environment Setup & Client Smoke Test ({b['minutes']} min)\n"
                    f"- **Facilitator**: Explain `workshop/01_starter` layout and live-code `TODO: [Lab 01]`.\n"
                    f"- **TA**: Assist with `{primary_api_key_env}` in `.env` or local Ollama server (`ollama serve` on port `11434`)."
                )
        elif b["key"] == "lab2":
            if has_image:
                timeline_lines.append(
                    f"### {r}: Lab 02 - Multi-Turn Editing (`previous_interaction_id`) & Resolution Control ({b['minutes']} min)\n"
                    f"- **Facilitator**: Demo `previous_interaction_id` editing chains from `prompt-pack/README.md` with `aspect_ratio` and `1K-8K` sizing.\n"
                    f"- **TA**: Route `403` quota issues to `--check` or `gemini-nano-banana-2.1` and jump blocked attendees to `workshop/02_final`."
                )
            elif has_antigravity:
                timeline_lines.append(
                    f"### {r}: Lab 02 - Custom `SKILL.md`, `agy mcp` & `Orchestrator` vs `/swarm` ({b['minutes']} min)\n"
                    f"- **Facilitator**: Demo `.gemini/skills/workshop-helper/SKILL.md`, `/agy-customizations`, `agy mcp` bidirectional sync, and `Orchestrator` (single-thread pairing) vs `/swarm` (parallel Git worktrees).\n"
                    f"- **TA**: Verify YAML frontmatter (`name`, `description`) and jump blocked attendees to `workshop/02_final`."
                )
            else:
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
            if has_image:
                timeline_lines.append(
                    f"### {r}: Lab 03 - Layer Decomposition (`thinking_level=\"high\"`) & Verification ({b['minutes']} min)\n"
                    f"- **Facilitator**: Demo pixel-registered RGBA layer splitting, SynthID/C2PA provenance, and `python3 scripts/verify_workshop.py .`.\n"
                    f"- **TA**: Enforce `2K` and 3-4 layer cost guardrails and verify completion checkpoints."
                )
            elif has_antigravity:
                timeline_lines.append(
                    f"### {r}: Lab 03 - `google-antigravity` Python SDK Automation & Verification ({b['minutes']} min)\n"
                    f"- **Facilitator**: Demo `LocalAgentConfig` read-only default, `CapabilitiesConfig()`, custom tools, and `python3 scripts/verify_workshop.py .`.\n"
                    f"- **TA**: Verify attendees pass `antigravity_agent.py --check` cleanly (live or offline mode)."
                )
            else:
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

- **Event**: {resolved_event}
- **Session Title**: {topic}
- **Session Duration**: {duration_minutes} Minutes
- **Tech Stack**: `{stack_str}`
- **Primary Cloud Provider**: {provider_label} (`{primary_api_key_env}`)
- **Primary Cloud Model**: `{default_cloud_model}` | **Coordinator**: `{default_flagship_model}` | **Local Model**: `{default_local_model}` | **Local Multimodal Embedding**: `{default_local_embedding_model}`
- **Facilitator**: {resolved_facilitator}
- **Teaching Assistants (TA)**: Roaming TA Team
- **Workshop Repository**: `https://github.com/{resolved_repo}`
- **Feedback Survey**: {resolved_survey}
- **Facilitator Kit**: [Event Comms & Survey](./docs/facilitator/EVENT_COMMS.md) | [TA Playbook](./docs/facilitator/TA_PLAYBOOK.md) | [Speaker Cheatsheet](./docs/facilitator/SPEAKER_CHEATSHEET.md) | [Venue Checklist](./docs/facilitator/VENUE_CHECKLIST.md) | [Room Signage](./docs/facilitator/ROOM_SIGNAGE.md)

---

## T-10 Min Pre-Stage Dry-Run Checklist

- [ ] **Secret Hygiene**: Close `.env` editor tabs before screen sharing and avoid running `env` / `printenv` on projector.
- [ ] **Readability**: Set IDE and terminal font size to `18pt - 20pt`; test contrast on the venue projector.
- [ ] **Do Not Disturb**: Enable OS Do Not Disturb mode to silence Slack, email, and calendar popups.
- [ ] **Warm-Up Run**: Execute `{cmds['final_cmd']}` once on venue WiFi to verify API key and outbound access.
- [ ] **Fallback Ready**: Keep `output/colab/`, `.devcontainer/`, and `scripts/bundle_offline_assets.sh` ready for WiFi outages.

---

## Session Timeline ({duration_minutes} Minutes)

{timeline_md}

---

## API Cost, Credits & Rate Limit (429 / 403) Contingency Plan

| Incident | Root Cause | Immediate Mitigation |
| :--- | :--- | :--- |
| **HTTP 429 (Rate Limit)** | Shared venue NAT IP burst or free-tier RPM limit | Stagger requests by 1-2s, switch to fast tier (`gemini-helium` / `gemini-3.8-flash`) or local Ollama (`{default_local_model}`) |
| **HTTP 403 / Quota Exceeded** | Paid model (`{default_cloud_model}`, `{default_flagship_model}`) called without billing enabled | {"Run `image_studio.py --check` offline fallback or switch to `gemini-nano-banana-2.1` / `gemini-3.1-flash-lite-image`" if has_image else "Redeem workshop credit coupon or switch to free-tier / local fallback model"} |
| **Estimated Cost per Attendee** | {"Each decomposed layer bills as 1 output image" if has_image else "20-40 requests across a 60-120 min session"} | {"Keep workshop runs at `image_size=\"2K\"`, `timeout=300_000`, and 3-4 layers max" if has_image else "~USD 0.05 - 0.30 per attendee (~USD 15 total for 50 attendees)"} |

---

## Mid-Session Checkpoint Recovery Strategy

- If an attendee is blocked on Lab 01 for more than 5 minutes, move them immediately to:
  1. **Zero-Setup Cloud Fallback**: GitHub Codespaces (`.devcontainer/devcontainer.json`) or Google Colab (`output/colab/workshop_starter.ipynb`).
  2. **Reference Checkpoint Jump**: Switch to `workshop/02_final` so they can follow Lab 02 and Lab 03 live.
"""


def _build_ta_playbook_rows(stack: list, default_local_model: str, lang: str) -> str:
    """Return stack-filtered and prioritized TA troubleshooting table rows."""
    stack_set = {s.strip().lower() for s in (stack or []) if s.strip()}
    is_adk = any(k in stack_set for k in ["adk", "agents-cli", "google-adk", "google-agents-cli"])
    has_mcp = any(k in stack_set for k in ["mcp", "fastmcp"])
    has_local = any(k in stack_set for k in ["ollama", "gemma", "embeddinggemma", "lmstudio", "mlx", "vllm"])
    is_ts = any(k in stack_set for k in ["typescript", "ts", "node", "javascript"]) and not is_adk
    is_go = any(k in stack_set for k in ["go", "golang"]) and not is_adk
    is_flutter = any(k in stack_set for k in ["flutter", "dart", "genui", "a2ui"])
    is_android = any(k in stack_set for k in ["android", "compose", "jetpack"])
    has_image = any(k in stack_set for k in ["image-gen", "nano-banana", "image"])
    has_antigravity = any(k in stack_set for k in ["antigravity", "agy-cli", "antigravity-sdk"])

    if lang == "ko":
        rows = [
            "| `Permission denied` (`./scripts/check_env.sh`) | 실행 권한 누락 | `chmod +x scripts/*.sh && ./scripts/check_env.sh` |",
            "| PowerShell `running scripts is disabled` | Windows 실행 정책 차단 | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` |",
            "| `API key not found` / `401 Unauthorized` | `.env` 미생성 또는 미로딩 | `cp .env.sample .env` 후 키 입력, `set -a && source .env && set +a` |",
            f"| `429 Too Many Requests` (Rate Limit) | 공용 IP 동시 호출 / 무료 티어 한도 | 2초 대기 후 재시도, 또는 `gemini-helium` / 로컬 Ollama(`{default_local_model}`) 전환 |",
            "| `403 Permission Denied` / `Quota Exceeded` | 유료 모델 Billing 미등록 | 크레딧 코드 등록 또는 무료 티어/로컬 모델로 전환 |",
            "| `SSL: CERTIFICATE_VERIFY_FAILED` | 사내 보안 프록시/방화벽 | 개인 모바일 핫스팟 또는 GitHub Codespaces 사용 안내 |",
        ]
        if is_adk or has_mcp:
            rows.append("| `Address already in use` (포트 8000 / 8001) | 기존 프로세스 점유 | ADK는 `adk web --port 8080`, MCP 서버는 `--port 8002`로 우회 |")
        if has_mcp:
            rows.append("| `MCP connection refused` / `google-adk[mcp]` 누락 | MCP 서버 미기동 또는 `[mcp]` extra 미설치 | 터미널 1에서 `python3 workshop/02_final/mcp_server.py --port 8001` 실행, `uv add \"google-adk[mcp]\"` 설치 |")
        if has_local:
            rows.append("| `CUDA OOM` / 노트북 프리징 | 8GB RAM에서 대형 로컬 모델 실행 | `ollama pull gemma4:e2b` 경량 태그 전환 또는 Colab/클라우드 API 사용 |")
        if has_image:
            rows.extend([
                "| `403` 유료 티어 / `v1beta` 차단 | 결제 미등록 키로 투명 배경·레이어 분해 호출 | `image_studio.py --check` 오프라인 폴백 또는 `gemini-nano-banana-2.1` 전환 |",
                "| `4K`/`8K` 타임아웃 / 레이어 과금 | 고해상도 지연 또는 레이어별 개별 과금 | `image_size=\"2K\"`, `timeout=300_000` 설정 및 레이어 3-4개 이하 유지 |",
            ])
        if has_antigravity:
            rows.extend([
                "| `command not found: agy` / 설치 차단 | PATH 미반영 또는 사내 프록시 차단 | `source ~/.zshrc` 재로드, Antigravity 앱 또는 Codespaces 전환 |",
                "| `Gemini 4 Neon` / `/credits` 불가 | 무료/Workspace 플랜 차이 | 기본 모델 `gemini-helium` 사용 (Workspace 크레딧은 `gemini.admin.google.com`) |",
                "| `google-antigravity` SDK 쓰기 차단 | `LocalAgentConfig` 읽기 전용 기본값 | `CapabilitiesConfig()` 전달 또는 `antigravity_agent.py --check` 확인 |",
            ])
        if is_ts:
            rows.append("| `ERR_MODULE_NOT_FOUND` / `tsx` 누락 | `npm install` 미실행 또는 Node < 20 | `cd workshop/01_starter && npm install`, Node 20+ 확인 |")
        if is_go:
            rows.append("| `go: module not found` / 빌드 실패 | Go 모듈 캐시 미다운로드 | `cd workshop/01_starter && go mod download && go run .` |")
        if is_flutter:
            rows.append("| Android/iOS 에뮬레이터 실패 | 가상화 미지원 또는 Xcode 미설치 | 즉시 웹 폴백(`flutter run -d chrome`)으로 전환 |")
        if is_android:
            rows.append("| Gradle Sync 실패 / 에뮬레이터 미실행 | SDK 경로 누락 또는 Hyper-V/KVM 비활성 | `android init` 실행 또는 USB 디버깅 실기기 연결 |")
        if not (is_ts or is_go or is_flutter or is_android):
            rows.extend([
                "| `uv: command not found` | 설치 후 PATH 미반영 | 터미널 재시작 또는 `export PATH=\"$HOME/.local/bin:$PATH\"` |",
                "| `ModuleNotFoundError` | 전역 Python으로 실행됨 | `uv sync` 후 `uv run python workshop/01_starter/main.py`로 실행 |",
            ])
        return "\n".join(rows)

    rows = [
        "| `Permission denied` (`./scripts/check_env.sh`) | Missing execute bit | `chmod +x scripts/*.sh && ./scripts/check_env.sh` |",
        "| PowerShell `running scripts is disabled` | Windows ExecutionPolicy | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` |",
        "| `API key not found` / `401 Unauthorized` | Missing or unloaded `.env` | `cp .env.sample .env`, add key, run `set -a && source .env && set +a` |",
        f"| `429 Too Many Requests` (Rate Limit) | Shared venue IP burst / free tier | Wait 2s and retry, or switch to `gemini-helium` / local Ollama(`{default_local_model}`) |",
        "| `403 Permission Denied` / `Quota Exceeded` | Paid model without billing enabled | Apply credit code or switch to free-tier / local fallback model |",
        "| `SSL: CERTIFICATE_VERIFY_FAILED` | Corporate firewall / proxy | Switch to mobile hotspot or GitHub Codespaces |",
    ]
    if is_adk or has_mcp:
        rows.append("| `Address already in use` (8000 / 8001) | Port already bound | Use `adk web --port 8080`, or run MCP server with `--port 8002` |")
    if has_mcp:
        rows.append("| `MCP connection refused` / missing `google-adk[mcp]` | MCP server stopped or `[mcp]` extra missing | Start `python3 workshop/02_final/mcp_server.py --port 8001` in terminal 1 and install `uv add \"google-adk[mcp]\"` |")
    if has_local:
        rows.append("| `CUDA OOM` / laptop freeze | Large local model on 8GB RAM | Switch to `ollama pull gemma4:e2b` or cloud API / Colab |")
    if has_image:
        rows.extend([
            "| `403` Paid-tier / `v1beta` error | Unbilled key calling transparent PNG or layer split | Run `image_studio.py --check` offline fallback or switch to `gemini-nano-banana-2.1` |",
            "| `4K`/`8K` timeout / Layer billing | High-res latency or per-layer billing | Keep `image_size=\"2K\"`, `timeout=300_000`, and 3-4 layers max |",
        ])
    if has_antigravity:
        rows.extend([
            "| `command not found: agy` / blocked | PATH not reloaded or corporate proxy | Run `source ~/.zshrc`, or switch to Antigravity App / Codespaces |",
            "| `Gemini 4 Neon` / `/credits` unavailable | Free or Workspace plan scope | Default to `gemini-helium` (Workspace credits live in `gemini.admin.google.com`) |",
            "| `google-antigravity` write blocked | `LocalAgentConfig` read-only default | Pass `CapabilitiesConfig()` or run `antigravity_agent.py --check` |",
        ])
    if is_ts:
        rows.append("| `ERR_MODULE_NOT_FOUND` / missing `tsx` | `npm install` skipped or Node < 20 | Run `cd workshop/01_starter && npm install` on Node 20+ |")
    if is_go:
        rows.append("| `go: module not found` | Go modules not downloaded | Run `cd workshop/01_starter && go mod download && go run .` |")
    if is_flutter:
        rows.append("| Emulator / Xcode build failure | Missing virtualization or macOS | Switch immediately to `flutter run -d chrome` |")
    if is_android:
        rows.append("| Gradle sync / AVD failure | Missing SDK or KVM/Hyper-V | Run `android init` or connect a physical USB debugging device |")
    if not (is_ts or is_go or is_flutter or is_android):
        rows.extend([
            "| `uv: command not found` | PATH not refreshed | Restart shell or run `export PATH=\"$HOME/.local/bin:$PATH\"` |",
            "| `ModuleNotFoundError` | Running system Python instead of venv | Run `uv sync` then `uv run python workshop/01_starter/main.py` |",
        ])
    return "\n".join(rows)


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
    facilitator: str = None,
    event_name: str = None,
    repo: str = None,
    survey_url: str = None,
) -> None:
    """Generate docs/facilitator/ (EVENT_COMMS, TA_PLAYBOOK, SPEAKER_CHEATSHEET, VENUE_CHECKLIST, ROOM_SIGNAGE) and .devcontainer/devcontainer.json."""
    fac_dir = project_dir / "docs" / "facilitator"
    fac_dir.mkdir(parents=True, exist_ok=True)
    stack_str = ", ".join(stack)
    resolved_event = event_name or "Hands-on AI Workshop"
    resolved_facilitator = facilitator or ("리드 진행자" if lang == "ko" else "Workshop Lead Facilitator")
    resolved_repo = repo or f"YOUR_ORG/{name}"
    resolved_survey = survey_url or "https://forms.gle/YOUR_SURVEY_ID"
    repo_url = f"https://github.com/{resolved_repo}"
    codespaces_url = f"https://codespaces.new/{resolved_repo}"
    colab_url = f"https://colab.research.google.com/github/{resolved_repo}/blob/main/output/colab/workshop_starter.ipynb"
    cmds = get_stack_commands(stack, primary_api_key_env, default_cloud_model, default_local_model)
    blocks = build_session_timeline(duration_minutes)
    block_map = {b["key"]: f"{b['start']:02d}m - {b['end']:02d}m ({b['minutes']}m)" for b in blocks}
    ta_rows = _build_ta_playbook_rows(stack, default_local_model, lang)
    extra_cmd_block = ("\n# 추가 실행 명령\n" + "\n".join(cmds["extra_cmds"]) + "\n") if cmds["extra_cmds"] else ""
    extra_cmd_block_en = ("\n# Stack-Specific Commands\n" + "\n".join(cmds["extra_cmds"]) + "\n") if cmds["extra_cmds"] else ""

    if lang == "ko":
        event_comms_md = f"""# 행사 공지, 사전 안내 및 사후 설문 템플릿: {name}

퍼실리테이터가 행사 등록 페이지(GDG, Festa, Luma 등), 참가자 사전 안내 메일, 세션 종료 후 팔로업에 바로 복사해 사용할 수 있는 템플릿입니다.

---

## 1. 행사 등록 페이지 소개문 (Abstract)

- **행사명**: {resolved_event}
- **세션명**: {topic}
- **진행자**: {resolved_facilitator}
- **진행 시간**: {duration_minutes}분 (핸즈온 실습)
- **사용 기술 스택**: `{stack_str}` ({provider_label} / `{default_cloud_model}`)
- **레포지토리**: {repo_url}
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

제목: [사전 준비 안내] {resolved_event} - {topic} 핸즈온 워크숍 ({duration_minutes}분)

안녕하세요, **{resolved_event}** **{topic}** 워크숍 진행자 {resolved_facilitator}입니다.
행사장 와이파이 혼잡으로 설치가 지연되는 일을 막기 위해 **참석 전 10분만 투자해 아래 3가지를 미리 완료**해 주세요.

1. 레포지토리 클론 및 패키지 설치: `git clone {repo_url}.git` (`SETUP_GUIDE.md` 참고)
2. `{primary_api_key_env}` 발급 후 `.env` 파일 설정
3. 터미널에서 `./scripts/check_env.sh` (Windows: `.\\scripts\\check_env.ps1`) 실행 후 `[PASS]` 확인

사내 보안 정책이나 노트북 사양 문제로 로컬 설치가 어렵다면, 행사 당일 브라우저에서 바로 실행하는 클라우드 환경을 준비해 두었습니다.
- **GitHub Codespaces**: {codespaces_url}
- **Google Colab**: {colab_url}

행사장에서 뵙겠습니다!

---

## 3. D+1 사후 팔로업 공지 및 피드백 설문 문항

### 사후 안내문
참석해 주셔서 감사합니다! 오늘 실습한 코드, 슬라이드, PDF 핸드아웃은 모두 워크숍 GitHub 레포지토리({repo_url})에서 계속 확인하실 수 있습니다.
- **피드백 설문 참여**: {resolved_survey}

### 권장 피드백 설문 문항 (Google Forms / Typeform)
1. **전반적인 세션 만족도** (1-5점 척도 / NPS)
2. **실습 난이도는 어땠나요?** (너무 쉬움 / 적절함 / 약간 어려움 / 많이 어려움)
3. **진행 시간({duration_minutes}분) 대비 실습 분량은 적절했나요?** (여유 있음 / 적절함 / 촉박함)
4. **사전 환경 세팅(`SETUP_GUIDE.md`, `check_env.sh`)이 도움이 되었나요?** (1-5점)
5. **가장 유용했던 Lab과 개선이 필요한 점** (주관식)
"""

        ta_playbook_md = f"""# TA (현장 서포트) 1페이지 대응 카드: {name}

- **행사명**: {resolved_event} | **진행자**: {resolved_facilitator} | **스택**: `{stack_str}`

## 현장 운영 원칙

1. **3분 타임박스 규칙**: 한 참가자의 로컬 환경 이슈가 3분 이상 길어지면 즉시 **GitHub Codespaces**({codespaces_url}) 또는 **Google Colab**({colab_url})로 전환시켜 본 진도를 놓치지 않게 합니다.
2. **신호 프로토콜**: 도움이 필요한 참가자는 손을 들거나 빨간 포스트잇을 노트북 상단에 붙이도록 안내합니다.
3. **체크포인트 합류**: Lab 01에서 뒤처진 참가자는 Lab 02 시작 시 `workshop/02_final` 정답 코드(`{cmds['checkpoint_cmd']}`)로 바로 합류시킵니다.

---

## 현장 에러 즉석 처방전 ({stack_str})

| 증상 / 에러 메시지 | 원인 | 즉석 해결 명령 / 조치 |
| :--- | :--- | :--- |
{ta_rows}
"""

        speaker_cheatsheet_md = f"""# 발표자 라이브 코딩 치트시트 및 스피커 노트: {name}

무대에서 타이핑 실수를 줄이고 세션 흐름({duration_minutes}분)을 매끄럽게 유지하기 위한 진행자({resolved_facilitator}) 전용 노트입니다.

---

## 구간별 전환 멘트 (Speaker Notes)

- **오프닝 ({block_map.get('opening', '00m')})**: "안녕하세요, {resolved_event} **{topic}** 세션에 오신 것을 환영합니다. 먼저 `./scripts/check_env.sh`를 실행해서 모두 같은 출발선에 있는지 확인하겠습니다."
- **Lab 01 진입 ({block_map.get('lab1', '')})**: "`workshop/01_starter`를 열어주세요. `TODO: [Lab 01]` 부분을 채워 `{default_cloud_model}` 첫 응답을 받아보는 것이 목표입니다."
- **Lab 02 진입 ({block_map.get('lab2', '')})**: "이제 단순 텍스트 응답을 넘어 JSON 스키마로 타입이 보장되는 Structured Output과 Tool Calling을 붙여보겠습니다."
- **Lab 03 진입 ({block_map.get('lab3', '')})**: "마지막으로 `workshop/02_final` 전체 파이프라인을 실행하고 `verify_workshop.py`로 자동 검증까지 마무리하겠습니다."
- **마무리 ({block_map.get('qa', '')})**: "오늘 만든 코드는 그대로 팀 프로젝트 보일러플레이트로 쓰실 수 있습니다. 설문 링크({resolved_survey})로 피드백 부탁드립니다."

---

## 무대 복붙용 핵심 커맨드 (`{stack_str}`)

```bash
# 1. 환경 점검
./scripts/check_env.sh

# 2. 스타터 코드 실행
{cmds['starter_cmd']}

# 3. 정답 코드 실행 (체크포인트 복구용)
{cmds['final_cmd']}
{extra_cmd_block}
# 4. 전체 무결성 검증
{cmds['verify_cmd']}
```
"""

        venue_checklist_md = f"""# 행사장 운영 및 현장 사전 점검표 (Venue Checklist): {name}

- **행사명**: {resolved_event} | **진행자**: {resolved_facilitator} | **총 세션 시간**: {duration_minutes}분

---

## D-7 / D-3 (행사 1주 - 3일 전)
- [ ] `workshop.json`의 `event` 필드(`event_name`, `facilitator`, `repo`, `survey_url`)를 실제 행사 정보로 채우고 `uv run harness_cli.py rebuild --target . --refresh-facilitator` 실행
- [ ] 참가자 사전 안내 메일 발송 (`docs/facilitator/EVENT_COMMS.md` 참고)
- [ ] 공용 Wi-Fi 동일 IP Rate Limit(HTTP 429) 대비 크레딧 쿠폰 또는 경량/로컬 폴백 모델(`{default_local_model}`) 확인

## D-1 (행사 전날)
- [ ] 비상 오프라인 USB 번들 생성: `./scripts/bundle_offline_assets.sh` 실행 후 USB 2개 이상 복사
- [ ] Google Slides(`output/slides/slides.pptx`) 및 웹 슬라이드(`output/slides/index.html`) 최종 리허설
- [ ] 출력용/배부용 PDF 확인: `output/pdf/{name}-prep-guide.pdf` (참가자용) 및 `output/pdf/{name}-facilitator-kit.pdf` (진행자/TA용)

## T-60m (현장 입장 직후)
- [ ] **Wi-Fi 부하 및 API 접속 테스트**: 행사장 Wi-Fi에서 `{cmds['final_cmd']}` 실행 및 `{primary_api_key_env}` 호출 성공 확인
- [ ] **프로젝터 / 화면 해상도**: 16:9 비율 확인 및 IDE/터미널 폰트 `18pt - 20pt` 설정
- [ ] **전원 멀티탭 및 포스트잇**: 좌석별 멀티탭 배치, 도움 요청용 빨간/초록 포스트잇 배포
- [ ] **현장 안내 보드 투영**: `docs/facilitator/ROOM_SIGNAGE.md` 내용을 와이파이 정보 채워 스크린에 띄우기

## T-10m (무대 직전)
- [ ] `uv run harness_cli.py doctor --target .` 실행하여 `[FAIL]` 0건 확인
- [ ] `.env` 파일 및 비밀 키가 화면 공유 창에 열려 있지 않은지 최종 점검
"""

        room_signage_md = f"""# 현장 웰컴 보드 및 좌석 안내문 (Room Signage): {name}

행사 시작 전 프로젝터 화면에 띄우거나 입구·테이블 안내 카드로 인쇄해 사용하는 보드입니다.

---

## {resolved_event}
### {topic} ({duration_minutes}분 핸즈온 워크숍)
- **진행자**: {resolved_facilitator}

---

## 1. Wi-Fi 및 실습 접속 정보
- **Wi-Fi SSID**: `VENUE_WIFI_NAME` (현장 확인 후 기입)
- **Wi-Fi 비밀번호**: `VENUE_WIFI_PASSWORD`
- **워크숍 레포지토리**: {repo_url}
- **클라우드 즉시 실행 (설치 불필요)**:
  - GitHub Codespaces: {codespaces_url}
  - Google Colab: {colab_url}

## 2. 시작 전 3분 체크리스트
1. 레포지토리 클론: `git clone {repo_url}.git`
2. `.env.sample`을 `.env`로 복사 후 `{primary_api_key_env}` 입력
3. `./scripts/check_env.sh` (Windows: `.\\scripts\\check_env.ps1`) 실행

## 3. 현장 TA 도움 요청 방법 (포스트잇 신호)
- **초록색 포스트잇**: 현재 단계 완료 / 정상 진행 중
- **빨간색 포스트잇**: 에러 발생 / TA 지원 필요 (3분 이상 막히면 Codespaces/Colab으로 즉시 안내해 드립니다)

## 4. 세션 종료 후 피드백 설문
- **설문 링크**: {resolved_survey}
"""
    else:
        event_comms_md = f"""# Event Comms, Pre-Event Email & Post-Event Survey Templates: {name}

Copy-paste templates for event listing pages (GDG, Luma, Meetup), attendee pre-event announcements, and post-workshop follow-up.

---

## 1. Event Listing Abstract

- **Event**: {resolved_event}
- **Title**: {topic}
- **Facilitator**: {resolved_facilitator}
- **Duration**: {duration_minutes} Minutes (Hands-on Lab)
- **Tech Stack**: `{stack_str}` ({provider_label} / `{default_cloud_model}`)
- **Repository**: {repo_url}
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

Subject: [Action Required] Pre-Event Setup for {resolved_event} - {topic} ({duration_minutes} min)

Hi everyone, {resolved_facilitator} here! We are excited to host **{topic}** at **{resolved_event}**.
To avoid venue WiFi bottlenecks during the session, please spend 10 minutes completing these 3 steps before arriving:

1. Clone the workshop repository: `git clone {repo_url}.git` (see `SETUP_GUIDE.md`)
2. Provision `{primary_api_key_env}` and configure `.env`
3. Run `./scripts/check_env.sh` (Windows: `.\\scripts\\check_env.ps1`) and confirm `[PASS]`

If your corporate laptop blocks local installs, you can launch a zero-setup cloud environment directly in your browser on the day of the event:
- **GitHub Codespaces**: {codespaces_url}
- **Google Colab**: {colab_url}

See you there!

---

## 3. D+1 Follow-Up & Feedback Survey Questions

### Follow-Up Message
Thank you for joining! All lab code, slides, and PDF handouts remain available at {repo_url}.
- **Feedback Survey**: {resolved_survey}

### Recommended Feedback Survey Questions (Google Forms / Typeform)
1. **Overall session satisfaction** (1-5 scale / NPS)
2. **How was the technical difficulty?** (Too easy / Just right / Slightly challenging / Too hard)
3. **How was the pacing for {duration_minutes} minutes?** (Too slow / Just right / Too fast)
4. **How helpful was the pre-event setup guide (`SETUP_GUIDE.md`, `check_env.sh`)?** (1-5 scale)
5. **Which lab was most valuable, and what should we improve next time?** (Open text)
"""

        ta_playbook_md = f"""# TA 1-Page Field Playbook: {name}

- **Event**: {resolved_event} | **Facilitator**: {resolved_facilitator} | **Stack**: `{stack_str}`

## Ground Rules

1. **3-Minute Timebox Rule**: If a local environment issue takes longer than 3 minutes, immediately move the attendee to **GitHub Codespaces** ({codespaces_url}) or **Google Colab** ({colab_url}) so they do not miss the core labs.
2. **Help Signal Protocol**: Ask attendees to raise a hand or place a red sticky note on their laptop lid when blocked.
3. **Checkpoint Catch-Up**: If an attendee is still stuck on Lab 01 when Lab 02 starts, jump them straight into `workshop/02_final` (`{cmds['checkpoint_cmd']}`).

---

## Top Live Workshop Errors & Instant Fixes ({stack_str})

| Symptom / Error | Root Cause | Instant Fix |
| :--- | :--- | :--- |
{ta_rows}
"""

        speaker_cheatsheet_md = f"""# Facilitator Live-Coding Cheatsheet & Speaker Notes: {name}

Quick transition scripts and stage copy-paste commands for {resolved_facilitator} to deliver a smooth {duration_minutes}-minute session.

---

## Section Transition Speaker Notes

- **Opening ({block_map.get('opening', '00m')})**: "Welcome to **{topic}** at {resolved_event}! Over the next {duration_minutes} minutes we will build this end-to-end. Let's run `./scripts/check_env.sh` together to make sure everyone starts green."
- **Entering Lab 01 ({block_map.get('lab1', '')})**: "Open `workshop/01_starter`. Our goal is to complete `TODO: [Lab 01]` and get a verified first response from `{default_cloud_model}`."
- **Entering Lab 02 ({block_map.get('lab2', '')})**: "Now let's upgrade from raw text to type-safe JSON Structured Outputs and Tool Calling."
- **Entering Lab 03 ({block_map.get('lab3', '')})**: "Let's inspect `workshop/02_final` and run `verify_workshop.py` to validate the full pipeline."
- **Wrap-Up ({block_map.get('qa', '')})**: "Feel free to reuse this repository as your starter template. Please share your feedback at {resolved_survey}."

---

## Stage Copy-Paste Commands (`{stack_str}`)

```bash
# 1. Environment Check
./scripts/check_env.sh

# 2. Run Starter Code
{cmds['starter_cmd']}

# 3. Run Reference Solution (Checkpoint Recovery)
{cmds['final_cmd']}
{extra_cmd_block_en}
# 4. Run Integrity Verification
{cmds['verify_cmd']}
```
"""

        venue_checklist_md = f"""# Venue Operations & Day-Of Readiness Checklist: {name}

- **Event**: {resolved_event} | **Facilitator**: {resolved_facilitator} | **Duration**: {duration_minutes} min

---

## D-7 / D-3 (Before the Event)
- [ ] Populate `workshop.json` `event` fields (`event_name`, `facilitator`, `repo`, `survey_url`) and run `uv run harness_cli.py rebuild --target . --refresh-facilitator`
- [ ] Send pre-event setup instructions using `docs/facilitator/EVENT_COMMS.md`
- [ ] Confirm workshop API credit coupons or local fallback model (`{default_local_model}`) in case venue NAT triggers HTTP 429

## D-1 (Day Before)
- [ ] Build emergency offline USB bundle: run `./scripts/bundle_offline_assets.sh` and copy to 2+ USB drives
- [ ] Dry-run slide deck (`output/slides/slides.pptx` and `output/slides/index.html`)
- [ ] Verify dual PDFs: `output/pdf/{name}-prep-guide.pdf` (Attendee Handout) and `output/pdf/{name}-facilitator-kit.pdf` (Facilitator/TA Packet)

## T-60m (Room Setup)
- [ ] **Venue WiFi & Outbound API Check**: Run `{cmds['final_cmd']}` on venue WiFi to verify `{primary_api_key_env}` connectivity
- [ ] **Projector & Font Size**: Verify 16:9 aspect ratio and set IDE/terminal font size to `18pt - 20pt`
- [ ] **Power & Sticky Notes**: Confirm power strips at tables and distribute green/red sticky notes
- [ ] **Project Welcome Board**: Fill WiFi credentials in `docs/facilitator/ROOM_SIGNAGE.md` and display on projector

## T-10m (Stage Ready)
- [ ] Run `uv run harness_cli.py doctor --target .` and confirm zero `[FAIL]` items
- [ ] Close `.env` tabs and disable OS notifications before screen sharing
"""

        room_signage_md = f"""# Welcome Lobby Board & Table Signage: {name}

Project this board on the venue screen before the session or print as table tent cards.

---

## {resolved_event}
### {topic} ({duration_minutes}-Minute Hands-on Workshop)
- **Facilitator**: {resolved_facilitator}

---

## 1. Venue WiFi & Quick-Start Links
- **WiFi SSID**: `VENUE_WIFI_NAME` (Update before projecting)
- **WiFi Password**: `VENUE_WIFI_PASSWORD`
- **Workshop Repository**: {repo_url}
- **Zero-Setup Cloud Environments**:
  - GitHub Codespaces: {codespaces_url}
  - Google Colab: {colab_url}

## 2. 3-Minute Pre-Flight Setup
1. Clone repository: `git clone {repo_url}.git`
2. Copy `.env.sample` to `.env` and add `{primary_api_key_env}`
3. Run `./scripts/check_env.sh` (Windows: `.\\scripts\\check_env.ps1`)

## 3. Sticky-Note Help Protocol
- **Green Sticky Note**: Milestone complete / all good
- **Red Sticky Note**: Blocked / need a TA (if stuck > 3 min, we will move you to Codespaces or Colab)

## 4. Post-Session Survey
- **Survey Link**: {resolved_survey}
"""

    (fac_dir / "EVENT_COMMS.md").write_text(event_comms_md, encoding="utf-8")
    (fac_dir / "TA_PLAYBOOK.md").write_text(ta_playbook_md, encoding="utf-8")
    (fac_dir / "SPEAKER_CHEATSHEET.md").write_text(speaker_cheatsheet_md, encoding="utf-8")
    (fac_dir / "VENUE_CHECKLIST.md").write_text(venue_checklist_md, encoding="utf-8")
    (fac_dir / "ROOM_SIGNAGE.md").write_text(room_signage_md, encoding="utf-8")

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

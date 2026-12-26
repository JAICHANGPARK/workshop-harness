#!/usr/bin/env python3
"""
verify_workshop.py - Workshop Integrity & Link Auditor
Automatically verifies markdown relative path links, image file existence, code execution,
bundle artifacts (Colab, Open Codelabs, Slides), 2026 model currency, typography, and API key hygiene.
"""

import os
import sys
import re
import json
import subprocess
from pathlib import Path


def _strip_code_blocks_and_spans(markdown_text: str) -> str:
    """Remove fenced code blocks and inline code spans so example links inside code are not flagged."""
    no_fenced = re.sub(r"```[\s\S]*?```", "", markdown_text)
    no_inline = re.sub(r"`[^`\n]+`", "", no_fenced)
    return no_inline


def audit_markdown_links(target_dir: Path):
    print("🔍 Auditing Markdown Links & Assets...")
    md_files = list(target_dir.glob("**/*.md"))
    broken_links = []
    total_links = 0

    link_pattern = re.compile(r'\[([^\]]+)\]\(([^)]+)\)')
    is_harness_root = (target_dir / "harness_cli.py").exists() and (target_dir / "templates").exists()

    for md_file in md_files:
        rel_md = md_file.relative_to(target_dir)
        rel_md_str = str(rel_md)
        if any(part in rel_md.parts for part in [".git", ".venv", "node_modules", "site", "tmp"]):
            continue
        # Skip raw doc-templates when auditing the harness root itself (paths resolve after scaffolding)
        if is_harness_root and rel_md_str.startswith("templates/doc-templates/"):
            continue

        with open(md_file, "r", encoding="utf-8", errors="ignore") as f:
            content = _strip_code_blocks_and_spans(f.read())

        matches = link_pattern.findall(content)
        for text, url in matches:
            url = url.strip()
            if (
                url.startswith("http://")
                or url.startswith("https://")
                or url.startswith("#")
                or url.startswith("mailto:")
                or url.startswith("tel:")
            ):
                continue

            total_links += 1
            if url.startswith("file://"):
                broken_links.append((rel_md_str, url))
                continue

            # Clean anchor tags
            clean_url = url.split("#")[0]
            if not clean_url:
                continue

            target_path = (md_file.parent / clean_url).resolve()
            if not target_path.exists():
                broken_links.append((rel_md_str, url))

    if broken_links:
        print(f"❌ Found {len(broken_links)} broken relative links out of {total_links} links:")
        for source, target in broken_links:
            print(f"  - In '{source}': Broken link -> '{target}'")
    else:
        print(f"✅ All {total_links} relative markdown links and image paths are valid!")

    return len(broken_links) == 0


def test_code_execution(target_dir: Path):
    print("\n🔍 Running Code & Artifact Smoke Tests...")
    starter = target_dir / "workshop" / "01_starter" / "main.py"
    final = target_dir / "workshop" / "02_final" / "main.py"

    passed = True

    # Validate canonical workshop.json manifest if present
    manifest_file = target_dir / "workshop.json"
    if manifest_file.exists():
        try:
            manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
            required_keys = ["name", "topic", "stack", "lang", "models"]
            missing_keys = [k for k in required_keys if k not in manifest]
            if not missing_keys and isinstance(manifest.get("stack"), list):
                print(f"✅ workshop.json manifest check: PASSED (lang={manifest.get('lang')}, stack={','.join(manifest.get('stack', []))})")
            else:
                print(f"❌ workshop.json manifest check: FAILED (missing/invalid keys: {missing_keys})")
                passed = False
        except Exception as exc:
            print(f"❌ workshop.json manifest check: FAILED ({exc})")
            passed = False

    # Validate .devcontainer/devcontainer.json if present
    devcontainer_file = target_dir / ".devcontainer" / "devcontainer.json"
    if devcontainer_file.exists():
        try:
            dc = json.loads(devcontainer_file.read_text(encoding="utf-8"))
            if isinstance(dc, dict) and dc.get("image"):
                print("✅ .devcontainer/devcontainer.json check: PASSED")
            else:
                print("❌ .devcontainer/devcontainer.json check: FAILED (missing image)")
                passed = False
        except Exception as exc:
            print(f"❌ .devcontainer/devcontainer.json check: FAILED ({exc})")
            passed = False

    # Validate .gitignore protects .env in scaffolded workshops
    if (target_dir / ".env.sample").exists() or manifest_file.exists():
        gi_path = target_dir / ".gitignore"
        if gi_path.exists():
            gi_lines = [ln.strip() for ln in gi_path.read_text(encoding="utf-8", errors="ignore").splitlines()]
            if ".env" in gi_lines:
                print("✅ .gitignore secret protection (.env): PASSED")
            else:
                print("❌ .gitignore secret protection (.env): FAILED (.env not listed in .gitignore)")
                passed = False
        else:
            print("❌ .gitignore secret protection (.env): FAILED (.gitignore file missing)")
            passed = False

    if starter.exists():
        res = subprocess.run([sys.executable, str(starter)], capture_output=True, text=True)
        if res.returncode == 0:
            print("✅ workshop/01_starter execution test: PASSED")
        else:
            print(f"❌ workshop/01_starter execution test: FAILED ({res.stderr.strip()})")
            passed = False

    if final.exists():
        res = subprocess.run([sys.executable, str(final)], capture_output=True, text=True)
        if res.returncode == 0:
            print("✅ workshop/02_final execution test: PASSED")
        else:
            print(f"❌ workshop/02_final execution test: FAILED ({res.stderr.strip()})")
            passed = False

    # Verify non-Python stacks (TypeScript, Go, Flutter, Android)
    for stage in ["01_starter", "02_final"]:
        stage_dir = target_dir / "workshop" / stage
        if not stage_dir.exists():
            continue
        # TypeScript / Node.js
        pkg_json = stage_dir / "package.json"
        if pkg_json.exists():
            try:
                pkg_data = json.loads(pkg_json.read_text(encoding="utf-8"))
                ts_entry = (stage_dir / "src" / "index.ts").exists() or (stage_dir / "src" / "agent.ts").exists()
                if isinstance(pkg_data, dict) and pkg_data.get("name") and ts_entry:
                    print(f"✅ workshop/{stage} TypeScript package check: PASSED")
                else:
                    print(f"❌ workshop/{stage} TypeScript package check: FAILED (missing package name or src entrypoint)")
                    passed = False
            except Exception as exc:
                print(f"❌ workshop/{stage} package.json parse check: FAILED ({exc})")
                passed = False
        # Go
        go_mod = stage_dir / "go.mod"
        if go_mod.exists():
            go_main = stage_dir / "main.go"
            if go_main.exists() and go_main.stat().st_size > 0:
                print(f"✅ workshop/{stage} Go module check: PASSED")
            else:
                print(f"❌ workshop/{stage} Go module check: FAILED (missing or empty main.go)")
                passed = False
        # Flutter
        pubspec = stage_dir / "pubspec.yaml"
        if pubspec.exists():
            dart_main = stage_dir / "lib" / "main.dart"
            if dart_main.exists() and dart_main.stat().st_size > 0:
                print(f"✅ workshop/{stage} Flutter project check: PASSED")
            else:
                print(f"❌ workshop/{stage} Flutter project check: FAILED (missing or empty lib/main.dart)")
                passed = False
        # Android
        gradle_kts = stage_dir / "app" / "build.gradle.kts"
        if gradle_kts.exists():
            if gradle_kts.stat().st_size > 0:
                print(f"✅ workshop/{stage} Android Gradle check: PASSED")
            else:
                print(f"❌ workshop/{stage} Android Gradle check: FAILED (empty app/build.gradle.kts)")
                passed = False

    # Verify MCP FastMCP server modules if present
    for stage in ["01_starter", "02_final"]:
        mcp_py = target_dir / "workshop" / stage / "mcp_server.py"
        if mcp_py.exists():
            res = subprocess.run([sys.executable, str(mcp_py), "--check"], capture_output=True, text=True)
            if res.returncode == 0:
                print(f"✅ workshop/{stage}/mcp_server.py --check: PASSED")
            else:
                print(f"❌ workshop/{stage}/mcp_server.py --check: FAILED ({res.stderr.strip()})")
                passed = False

    # Verify Gemini 4 Live session modules if present
    for stage in ["01_starter", "02_final"]:
        live_py = target_dir / "workshop" / stage / "live_session.py"
        if live_py.exists():
            res = subprocess.run([sys.executable, str(live_py), "--check"], capture_output=True, text=True)
            if res.returncode == 0:
                print(f"✅ workshop/{stage}/live_session.py --check: PASSED")
            else:
                print(f"❌ workshop/{stage}/live_session.py --check: FAILED ({res.stderr.strip()})")
                passed = False

    # Verify Nano Banana 3 / GPT-Image-2.6 image studio modules if present
    for stage in ["01_starter", "02_final"]:
        image_py = target_dir / "workshop" / stage / "image_studio.py"
        if image_py.exists():
            res = subprocess.run([sys.executable, str(image_py), "--check"], capture_output=True, text=True)
            if res.returncode == 0:
                print(f"✅ workshop/{stage}/image_studio.py --check: PASSED")
            else:
                print(f"❌ workshop/{stage}/image_studio.py --check: FAILED ({res.stderr.strip()})")
                passed = False

    # Verify OpenAI Realtime / Live session modules if present
    for stage in ["01_starter", "02_final"]:
        rt_py = target_dir / "workshop" / stage / "realtime_session.py"
        if rt_py.exists():
            res = subprocess.run([sys.executable, str(rt_py), "--check"], capture_output=True, text=True)
            if res.returncode == 0:
                print(f"✅ workshop/{stage}/realtime_session.py --check: PASSED")
            else:
                print(f"❌ workshop/{stage}/realtime_session.py --check: FAILED ({res.stderr.strip()})")
                passed = False

    # Verify OpenAI Agents SDK modules if present
    for stage in ["01_starter", "02_final"]:
        oa_py = target_dir / "workshop" / stage / "openai_agent.py"
        if oa_py.exists():
            res = subprocess.run([sys.executable, str(oa_py), "--check"], capture_output=True, text=True)
            if res.returncode == 0:
                print(f"✅ workshop/{stage}/openai_agent.py --check: PASSED")
            else:
                print(f"❌ workshop/{stage}/openai_agent.py --check: FAILED ({res.stderr.strip()})")
                passed = False

    # Verify Antigravity CLI / SDK modules if present
    for stage in ["01_starter", "02_final"]:
        ag_py = target_dir / "workshop" / stage / "antigravity_agent.py"
        if ag_py.exists():
            res = subprocess.run([sys.executable, str(ag_py), "--check"], capture_output=True, text=True)
            if res.returncode == 0:
                print(f"✅ workshop/{stage}/antigravity_agent.py --check: PASSED")
            else:
                print(f"❌ workshop/{stage}/antigravity_agent.py --check: FAILED ({res.stderr.strip()})")
                passed = False

    # Verify Claude Agent SDK modules if present
    for stage in ["01_starter", "02_final"]:
        ca_py = target_dir / "workshop" / stage / "claude_agent.py"
        if ca_py.exists():
            res = subprocess.run([sys.executable, str(ca_py), "--check"], capture_output=True, text=True)
            if res.returncode == 0:
                print(f"✅ workshop/{stage}/claude_agent.py --check: PASSED")
            else:
                print(f"❌ workshop/{stage}/claude_agent.py --check: FAILED ({res.stderr.strip()})")
                passed = False

    # Verify Pure Python ReAct Agent Loop modules if present
    for stage in ["01_starter", "02_final"]:
        ra_py = target_dir / "workshop" / stage / "react_agent.py"
        if ra_py.exists():
            res = subprocess.run([sys.executable, str(ra_py), "--check"], capture_output=True, text=True)
            if res.returncode == 0:
                print(f"✅ workshop/{stage}/react_agent.py --check: PASSED")
            else:
                print(f"❌ workshop/{stage}/react_agent.py --check: FAILED ({res.stderr.strip()})")
                passed = False

    # Verify ADK agent.py modules if present
    for stage in ["01_starter", "02_final"]:
        agent_py = target_dir / "workshop" / stage / "agent.py"
        if agent_py.exists():
            check_cmd = [
                sys.executable,
                "-c",
                f"import importlib.util; spec = importlib.util.spec_from_file_location('agent', r'{agent_py}'); "
                f"mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); "
                f"assert hasattr(mod, 'root_agent'), 'Missing root_agent symbol'",
            ]
            res = subprocess.run(check_cmd, capture_output=True, text=True)
            if res.returncode == 0:
                print(f"✅ workshop/{stage}/agent.py root_agent check: PASSED")
            else:
                print(f"❌ workshop/{stage}/agent.py root_agent check: FAILED ({res.stderr.strip()})")
                passed = False

    # Verify evalset.json if present (ADK v2.14+ Pydantic EvalSet dict or legacy non-empty list)
    evalset = target_dir / "workshop" / "02_final" / "evalset.json"
    if evalset.exists():
        try:
            data = json.loads(evalset.read_text(encoding="utf-8"))
            is_modern_evalset = (
                isinstance(data, dict)
                and bool(data.get("eval_set_id"))
                and isinstance(data.get("eval_cases"), list)
                and len(data["eval_cases"]) > 0
            )
            is_legacy_list = isinstance(data, list) and len(data) > 0
            if is_modern_evalset or is_legacy_list:
                schema_kind = "ADK v2.14+ EvalSet" if is_modern_evalset else "legacy list"
                print(f"✅ workshop/02_final/evalset.json schema check ({schema_kind}): PASSED")
            else:
                print("❌ workshop/02_final/evalset.json schema check: FAILED (Empty or invalid evalset)")
                passed = False
        except Exception as exc:
            print(f"❌ workshop/02_final/evalset.json JSON check: FAILED ({exc})")
            passed = False

    # Verify Polyglot ADK language tracks if present
    polyglot_final = target_dir / "workshop" / "02_final" / "polyglot"
    if polyglot_final.exists():
        expected_polyglot = [
            polyglot_final / "go" / "main.go",
            polyglot_final / "java" / "src" / "main" / "java" / "com" / "example" / "adk" / "SreAdkJavaApp.java",
            polyglot_final / "kotlin" / "src" / "main" / "kotlin" / "com" / "example" / "adk" / "SreAdkKotlinApp.kt",
            polyglot_final / "typescript" / "src" / "agent.ts",
        ]
        if all(p.exists() and p.stat().st_size > 0 for p in expected_polyglot):
            print("✅ workshop/02_final/polyglot (Go, Java, Kotlin, TypeScript ADK) check: PASSED")
        else:
            print("❌ workshop/02_final/polyglot check: FAILED (Missing language track files)")
            passed = False

    # Verify exported Google Colab notebooks if present
    colab_dir = target_dir / "output" / "colab"
    if colab_dir.exists():
        for nb_name in ["workshop_starter.ipynb", "workshop_solution.ipynb"]:
            nb_path = colab_dir / nb_name
            if nb_path.exists():
                try:
                    nb_json = json.loads(nb_path.read_text(encoding="utf-8"))
                    assert nb_json.get("nbformat") == 4 and isinstance(nb_json.get("cells"), list)
                    for cell in nb_json["cells"]:
                        if cell.get("cell_type") == "code":
                            src_lines = [
                                ln for ln in "".join(cell.get("source", [])).splitlines()
                                if not ln.strip().startswith("!")
                            ]
                            compile("\n".join(src_lines), str(nb_path), "exec")
                    print(f"✅ output/colab/{nb_name} notebook syntax check: PASSED")
                except Exception as exc:
                    print(f"❌ output/colab/{nb_name} notebook syntax check: FAILED ({exc})")
                    passed = False

    # Verify exported Open Codelabs bundle if present
    codelab_yaml = target_dir / "output" / "open-codelabs" / "codelab.yaml"
    if codelab_yaml.exists():
        codelab_dir = codelab_yaml.parent
        guide_md = codelab_dir / "guide.md"
        steps_dir = codelab_dir / "steps"
        manifest_text = codelab_yaml.read_text(encoding="utf-8", errors="ignore")
        has_required_keys = all(k in manifest_text for k in ["version:", "title:", "guide_markdown:", "steps:"])
        if guide_md.exists() and steps_dir.exists() and list(steps_dir.glob("step_*.md")) and has_required_keys:
            print("✅ output/open-codelabs bundle check: PASSED")
        else:
            print("❌ output/open-codelabs bundle check: FAILED (Missing guide.md, step files, or required manifest keys)")
            passed = False

    # Verify exported presentation slides if present
    slides_dir = target_dir / "output" / "slides"
    if slides_dir.exists():
        gas_file = slides_dir / "create_google_slides.gs"
        if (slides_dir / "slides.md").exists() and (slides_dir / "index.html").exists() and gas_file.exists() and gas_file.stat().st_size > 0:
            print("✅ output/slides presentation deck check: PASSED")
        else:
            print("❌ output/slides presentation deck check: FAILED (Missing slides.md, index.html, or create_google_slides.gs)")
            passed = False

    # Log dual PDF handouts if present
    pdf_dir = target_dir / "output" / "pdf"
    if pdf_dir.exists():
        prep_pdfs = list(pdf_dir.glob("*-prep-guide.pdf"))
        fac_pdfs = list(pdf_dir.glob("*-facilitator-kit.pdf"))
        if prep_pdfs:
            print(f"✅ output/pdf attendee handout check: PASSED ({prep_pdfs[0].name})")
        if fac_pdfs:
            print(f"✅ output/pdf facilitator kit check: PASSED ({fac_pdfs[0].name})")

    return passed


def audit_model_and_sdk_currency(target_dir: Path):
    print("\n🔍 Auditing 2026 Model & SDK Currency...")
    deprecated_patterns = {
        "gemini-1.5-flash": "gemini-helium",
        "gemini-1.5-pro": "gemini-4-carbon",
        "gemini-2.0-flash": "gemini-helium",
        "gemini-2.0-flash-live": "gemini-4-live",
        "gemini-2.5-flash": "gemini-helium",
        "gemini-2.5-pro": "gemini-4-carbon",
        "gemini-2.5-flash-lite": "gemini-3.5-flash-lite",
        "gemini-2.5-flash-native-audio-preview-12-2025": "gemini-4-live",
        "gemini-3.1-flash": "gemini-helium",
        "gemini-3.1-pro": "gemini-4-carbon",
        "gemini-3.7-flash": "gemini-helium",
        "gemini-4-helium": "gemini-helium",
        "gemini-3.8-live": "gemini-4-live",
        "gemini-3.8-live-extended-thinking": "gemini-4-live",
        "gemini-3.5-live-translate-preview": "gemini-4-live-translate",
        "gemini-omni-1.1-flash": "gemini-omni-1.2-flash",
        "gemini-embedding-2-preview": "gemini-embedding-2",
        "gemini-3.1-flash-live-preview": "gemini-4-live",
        "gemini-2.5-flash-preview-tts": "gemini-3.8-flash-tts",
        "gemini-3.1-flash-image-preview": "gemini-nano-banana-2.1",
        "gpt-4o-mini": "gpt-6-luna",
        "gpt-4o": "gpt-6.1-sol",
        "gpt-4.1-mini": "gpt-6-luna",
        "gpt-4.1": "gpt-6.1-sol",
        "gpt-5.4-mini": "gpt-6-luna",
        "gpt-5.4": "gpt-6.1-terra",
        "gpt-5.6-terra": "gpt-6.1-terra",
        "o1-mini": "gpt-6-luna",
        "o1-preview": "gpt-6-astra",
        "o3-mini": "gpt-6.1-sol",
        "o4-mini": "gpt-6.1-terra",
        "claude-3-5-sonnet": "claude-sonnet-5-6",
        "claude-3-7-sonnet": "claude-sonnet-5-6",
        "claude-3-5-haiku": "claude-haiku-5-5",
        "claude-sonnet-4": "claude-sonnet-5-6",
        "claude-sonnet-4-5": "claude-sonnet-5-6",
        "claude-opus-4": "claude-opus-5-6",
        "claude-opus-4-5": "claude-opus-5-6",
        "claude-fable-5.1": "claude-fable-5-2",
        "claude-fable-5-1": "claude-fable-5-2",
        "claude-sonnet-5.6": "claude-sonnet-5-6",
        "claude-opus-5.6": "claude-opus-5-6",
        "claude-sonnet-5.5": "claude-sonnet-5-5",
        "claude-opus-5.5": "claude-opus-5-5",
        "claude-haiku-5.5": "claude-haiku-5-5",
        "gemma:2b": "gemma4:e2b",
        "gemma:7b": "gemma4:e4b",
        "gemma2:2b": "gemma4:e2b",
        "gemma2:9b": "gemma4:12b",
        "gemma2:27b": "gemma4:26b",
        "gemma3:1b": "gemma4:e2b",
        "gemma3:4b": "gemma4:e4b",
        "gemma3:12b": "gemma4:12b",
        "gemma3:27b": "gemma4:26b",
        "gemma4:e12b": "gemma4:12b",
        "gemma4:26b-a4b": "gemma4:26b",
        "gemma-2-2b-it": "gemma-4-e2b-it",
        "gemma-2-9b-it": "gemma-4-12b-it",
        "gemma-2-27b-it": "gemma-4-26b-a4b-it",
        "gemma-3-4b-it": "gemma-4-e4b-it",
        "gemma-3-12b-it": "gemma-4-12b-it",
        "gemma-3-27b-it": "gemma-4-26b-a4b-it",
        "embeddinggemma:300m": "embeddinggemma-2:270m",
        "embeddinggemma:latest": "embeddinggemma-2",
        "google/embeddinggemma-300m": "google/embeddinggemma-2",
        "google.generativeai": "from google import genai (google-genai >= 3.0.0)",
        "google-generativeai": "google-genai (>= 3.0.0)",
    }
    scan_exts = {".py", ".ts", ".js", ".go", ".kt", ".dart", ".md"}
    ignore_dirs = {".git", ".venv", "node_modules", "__pycache__", ".dart_tool", "build", "tmp", "site"}
    ignore_files = {"verify_workshop.py", "harness_cli.py", "registry.py", "auditors.py", "CHANGELOG.md", "test_harness.py"}
    warnings = []

    for root, dirs, files in os.walk(target_dir):
        dirs[:] = [d for d in dirs if d not in ignore_dirs]
        for fname in files:
            fpath = Path(root) / fname
            if fpath.suffix not in scan_exts or fpath.name in ignore_files:
                continue
            try:
                lines = fpath.read_text(encoding="utf-8", errors="ignore").splitlines()
            except Exception:
                continue
            for idx, line in enumerate(lines, 1):
                if any(k in line.lower() for k in ["prohibited", "deprecated", "legacy", "retired", "never use", "instead of"]):
                    continue
                for old_pat, replacement in deprecated_patterns.items():
                    if re.search(rf"(?<![\w.-]){re.escape(old_pat)}(?![\w.-])", line):
                        warnings.append((str(fpath.relative_to(target_dir)), idx, old_pat, replacement))

    if warnings:
        print(f"⚠️ Found {len(warnings)} legacy model/SDK reference(s):")
        for rel_file, line_no, pat, repl in warnings[:10]:
            print(f"  - {rel_file}:{line_no} uses '{pat}' -> upgrade to '{repl}'")
        return False
    else:
        print("✅ All model tags and SDK imports follow 2026 Frontier standards!")
        return True


def audit_typography_and_security(target_dir: Path):
    print("\n🔍 Auditing Typography (No Em Dash), Developer Terminology & API Key Hygiene...")
    md_files = list(target_dir.glob("**/*.md"))
    em_dash_findings = []
    literal_findings = []
    leaked_key_findings = []

    awkward_literals = {
        # Korean (KO) prohibited literal calques & translationese -> real-world developer vernacular
        "손으로 하는 실험실": "핸즈온 실습 (Hands-on Lab)",
        "달리는 책": "런북 (Runbook)",
        "발판 설치": "스캐폴딩 (Scaffolding)",
        "뼈대 공사": "스캐폴딩 (Scaffolding)",
        "뼈대 코드": "스타터 코드 / 보일러플레이트",
        "상투적인 판박이 코드": "보일러플레이트 코드",
        "생각 예산": "Thinking Budget (추론 토큰 한도)",
        "사고 예산": "Thinking Budget (추론 토큰 한도)",
        "추론 예산": "Thinking Budget (추론 토큰 한도)",
        "구조화된 출력물": "Structured Output (JSON 스키마 응답)",
        "구조화 출력": "Structured Output (JSON 스키마 응답)",
        "도구 부르기": "Tool Calling (툴 콜링)",
        "함수 부르기": "Function Calling (함수 호출)",
        "검색 증강된 생성": "RAG 파이프라인",
        "끼워넣기 벡터": "임베딩 (Embedding)",
        "미세 조정하기": "파인튜닝 (Fine-tuning)",
        "다중 대리인 지휘": "멀티 에이전트 오케스트레이션",
        "하위 대리인 넘기기": "서브 에이전트 라우팅",
        "서브 에이전트 위임": "서브 에이전트 라우팅",
        "대리인 개발 키트": "ADK (Agent Development Kit)",
        "궤도 채점": "Trajectory Eval (실행 경로 평가)",
        "경로 채점": "Trajectory Eval (실행 경로 평가)",
        "궤적 평가": "Trajectory Eval (실행 경로 평가)",
        "연기 시험": "스모크 테스트 (Smoke Test)",
        "연기 테스트": "스모크 테스트 (Smoke Test)",
        "건전성 검사": "동작 확인 (Smoke Test)",
        "건전성 확인": "동작 확인 (Smoke Test)",
        "제정신 검사": "동작 확인 (Smoke Test)",
        "API 키 위생": "API 키 보안 점검",
        "키 위생": "API 키 보안 점검",
        "종단 간": "End-to-End (E2E)",
        "끝에서 끝까지": "End-to-End (E2E)",
        "후퇴 경로": "폴백 (Fallback)",
        "비상 후퇴": "폴백 (Fallback)",
        "대체 작동": "폴백 (Fallback)",
        "의존성 주사": "의존성 주입 (DI)",
        "차가운 시작": "콜드 스타트 (Cold Start)",
        "기억 장치 넘침": "OOM (메모리 부족 에러)",
        "부서지는 변경": "브레이킹 체인지 (Breaking Changes)",
        "깨지는 변경": "브레이킹 체인지 (Breaking Changes)",
        "파괴적 변경": "브레이킹 체인지 (Breaking Changes)",
        "속도 제한 걸림": "Rate Limit (호출 한도 초과)",
        "맥락 창문": "컨텍스트 윈도우 (Context Window)",
        "문맥 창문": "컨텍스트 윈도우 (Context Window)",
        "체제 지시문": "시스템 프롬프트 (System Prompt)",
        "인간 고리 안": "Human-in-the-Loop (사용자 승인 단계)",
        "사람을 루프에": "Human-in-the-Loop (사용자 승인 단계)",
        "인간 루프": "Human-in-the-Loop (사용자 승인 단계)",
        "박스를 벗어나자마자": "별도 설정 없이 바로",
        "일급 시민": "기본 내장 기능",
        "본 저장소는": "이 레포지토리는",
        "당신의 API": ".env의 API",
        "하는 것이 가능합니다": "할 수 있습니다",
        "생성되어집니다": "생성됩니다",
        "실행되어집니다": "실행됩니다",
        "설정되어집니다": "설정됩니다",
        "호출되어집니다": "호출됩니다",
        "전달되어집니다": "전달됩니다",
        "검증되어집니다": "검증됩니다",
        "변환되어집니다": "변환됩니다",
        "처리되어집니다": "처리됩니다",
        # Japanese (JA) prohibited literal terms
        "手で触る実験室": "Hands-on Lab (ハンズオンラボ)",
        "走る本": "Runbook (ランブック)",
        "足場作り": "Scaffolding (スキャフォールディング)",
        "骨組みコード": "Starter / Boilerplate Code (スターターコード)",
        "思考の予算": "Thinking Budget (推論バジェット)",
        "道具を呼ぶ": "Tool Calling (ツール呼び出し)",
        "代理人開発キット": "ADK (Agent Development Kit)",
        "煙の試験": "Smoke Test (スモークテスト)",
        "健全性検査": "動作確認 (Smoke Test)",
        "後退経路": "Fallback (フォールバック)",
        "冷たい開始": "Cold Start (コールドスタート)",
        # Chinese (ZH) prohibited literal terms
        "手把手的实验室": "Hands-on Lab (实战工作坊)",
        "奔跑的书": "Runbook (演练手册)",
        "搭架子工程": "Scaffolding (脚手架)",
        "骨架代码": "Starter / Boilerplate Code (Starter 初始代码)",
        "骨架/参考代码": "Starter 初始代码 / Reference 参考实现",
        "思考预算": "Thinking Budget (推理预算)",
        "工具呼叫": "Tool Calling (工具调用)",
        "代理人开发套件": "ADK (Agent 开发套件)",
        "烟雾测试": "Smoke Test (冒烟测试)",
        "健全性检查": "连通性验证 (Smoke Test)",
        "后退路径": "Fallback (回退策略)",
        "冰冷启动": "Cold Start (冷启动)",
    }
    ignore_literal_files = {
        "harness_cli.py",
        "registry.py",
        "router.py",
        "auditors.py",
        "verify_workshop.py",
        "terminology-and-style-guide.md",
        "test_harness.py",
    }
    api_key_pattern = re.compile(r"(?:AIzaSy[A-Za-z0-9_-]{25,}|sk-ant-[A-Za-z0-9_-]{32,}|sk-proj-[A-Za-z0-9_-]{32,})")
    safe_placeholders = {"AIzaSyYourGeminiApiKeyHere", "AIzaSyYourGeneratedApiKeyHere"}

    for md_file in md_files:
        rel_md = md_file.relative_to(target_dir)
        if any(part in rel_md.parts for part in [".git", ".venv", "node_modules", "tmp", "site"]):
            continue
        content = md_file.read_text(encoding="utf-8", errors="ignore")
        rel_path = str(rel_md)
        if "\u2014" in content:
            for line_no, line in enumerate(content.splitlines(), 1):
                if "\u2014" in line:
                    em_dash_findings.append(f"{rel_path}:{line_no}")
        if md_file.name not in ignore_literal_files:
            for line_no, line in enumerate(content.splitlines(), 1):
                if any(
                    m in line.lower()
                    for m in ["❌", "prohibited", "never", "직역 금지", "awkward literal", "번역투", "지양", "avoid"]
                ):
                    continue
                for bad_lit, good_term in awkward_literals.items():
                    if bad_lit in line:
                        literal_findings.append(f"{rel_path}:{line_no} ('{bad_lit}' -> '{good_term}')")
                for m_dp in re.finditer(r"([가-힣]{1,10})되어집니다", line):
                    if f"('{m_dp.group(0)}'" not in " ".join(literal_findings):
                        literal_findings.append(f"{rel_path}:{line_no} ('{m_dp.group(0)}' -> '{m_dp.group(1)}됩니다')")
                for m_poss in re.finditer(r"([가-힣]{1,10})하는 것이 가능합니다", line):
                    if f"('{m_poss.group(0)}'" not in " ".join(literal_findings):
                        literal_findings.append(f"{rel_path}:{line_no} ('{m_poss.group(0)}' -> '{m_poss.group(1)}할 수 있습니다')")

    # Scan for accidental hardcoded Google API keys
    ignore_dirs = {".git", ".venv", "node_modules", "__pycache__", ".dart_tool", "build", "tmp", "site"}
    for root, dirs, files in os.walk(target_dir):
        dirs[:] = [d for d in dirs if d not in ignore_dirs]
        for fname in files:
            fpath = Path(root) / fname
            if fpath.suffix not in {".py", ".ts", ".js", ".go", ".kt", ".dart", ".java", ".md", ".json", ".yaml", ".yml", ".env"}:
                continue
            try:
                text = fpath.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            for line_no, line in enumerate(text.splitlines(), 1):
                for match in api_key_pattern.findall(line):
                    if match not in safe_placeholders and "Your" not in match and "Example" not in match:
                        rel_p = str(fpath.relative_to(target_dir))
                        leaked_key_findings.append(f"{rel_p}:{line_no}")

    if em_dash_findings or literal_findings or leaked_key_findings:
        if em_dash_findings:
            print(f"❌ Em dash (\\u2014) detected in {len(em_dash_findings)} location(s): {', '.join(em_dash_findings[:10])}")
            print("💡 Rule violation: Never use em dashes (\\u2014) in documentation or .md files. Use '-', ':', or '()' instead.")
        if literal_findings:
            print(f"❌ Awkward literal translation detected in {len(literal_findings)} location(s): {', '.join(literal_findings[:5])}")
            print("💡 Rule violation: Use developer-friendly terminology paired with the English original term in parentheses.")
        if leaked_key_findings:
            print(f"❌ Potential exposed API Key detected in: {', '.join(leaked_key_findings[:5])}")
        return False
    else:
        print("✅ Typography, Developer Terminology & API Key Hygiene check PASSED (Zero forbidden em dashes, literal translations, or leaked keys).")
        return True


def main():
    target = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
    print(f"🚀 Starting Workshop Harness Integrity Test for: '{target.name}'")
    print("-" * 60)

    links_ok = audit_markdown_links(target)
    code_ok = test_code_execution(target)
    models_ok = audit_model_and_sdk_currency(target)
    typo_ok = audit_typography_and_security(target)

    print("-" * 60)
    if links_ok and code_ok and models_ok and typo_ok:
        print("✨ All Workshop Harness Integrity Tests PASSED! Ready for publication.")
        sys.exit(0)
    else:
        print("❌ Integrity tests FAILED. Please fix the reported errors.")
        sys.exit(1)


if __name__ == "__main__":
    main()

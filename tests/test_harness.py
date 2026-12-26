#!/usr/bin/env python3
"""
test_harness.py - Automated Unit and Integration Test Suite for Workshop Harness
Verifies CLI functions, model/typography audits, skill frontmatter, multi-stack scaffolding,
and end-to-end bundle exporters (Open Codelabs, Google Colab, Presentation Slides).
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import harness_cli


class TestWorkshopHarness(unittest.TestCase):
    """Comprehensive unit and integration tests for harness_cli and agent skills."""

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp(prefix="wh_test_"))

    def tearDown(self):
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_01_sanitize_no_em_dash(self):
        """Verify forbidden em dash characters are replaced with standard hyphens."""
        em = chr(0x2014)
        self.assertEqual(harness_cli.sanitize_no_em_dash(f"word1{em}word2"), "word1 - word2")
        self.assertEqual(harness_cli.sanitize_no_em_dash(f"word1 {em} word2"), "word1 - word2")
        self.assertEqual(harness_cli.sanitize_no_em_dash("clean-text"), "clean-text")

    def test_02_audit_typography_and_terminology_fix(self):
        """Verify audit_typography detects and auto-fixes em dashes, English calques, and KO/JA/ZH translationese."""
        em = chr(0x2014)
        sample_md = self.temp_dir / "guide.md"
        sample_md.write_text(
            f"# Title{em}Subtitle\n"
            "KO: 손으로 하는 실험실과 생각 예산, 건전성 검사, API 키 위생, 궤적 평가가 검출되어집니다.\n"
            "KO2: 본 저장소는 구조화 출력을 실행하는 것이 가능합니다.\n"
            "JA: 手で触る実験室と走る本を用意します。\n"
            "ZH: 手把手的实验室与骨架代码。\n",
            encoding="utf-8",
        )
        # Should fail before fix
        self.assertFalse(harness_cli.audit_typography(str(self.temp_dir), fix=False))
        # Should pass and fix when fix=True
        self.assertTrue(harness_cli.audit_typography(str(self.temp_dir), fix=True))
        fixed_text = sample_md.read_text(encoding="utf-8")
        self.assertNotIn(em, fixed_text)
        self.assertIn("핸즈온 실습 (Hands-on Lab)", fixed_text)
        self.assertIn("Thinking Budget (추론 토큰 한도)", fixed_text)
        self.assertIn("동작 확인 (Smoke Test)", fixed_text)
        self.assertIn("API 키 보안 점검", fixed_text)
        self.assertIn("Trajectory Eval (실행 경로 평가)", fixed_text)
        self.assertIn("Structured Output (JSON 스키마 응답)", fixed_text)
        self.assertIn("이 레포지토리는", fixed_text)
        self.assertIn("실행할 수 있습니다", fixed_text)
        self.assertIn("검출됩니다", fixed_text)
        self.assertIn("Hands-on Lab (ハンズオンラボ)", fixed_text)
        self.assertIn("Runbook (ランブック)", fixed_text)
        self.assertIn("Hands-on Lab (实战工作坊)", fixed_text)
        self.assertIn("Starter / Boilerplate Code (Starter 初始代码)", fixed_text)
        self.assertTrue(harness_cli.audit_typography(str(self.temp_dir), fix=False))

    def test_03_audit_models_detection_and_fix(self):
        """Verify audit_models detects deprecated model tags and auto-upgrades them to 2026 standards."""
        sample_py = self.temp_dir / "app.py"
        sample_py.write_text(
            'MODEL_A = "gemini-1.5-flash"\n'
            'MODEL_B = "gemini-2.5-pro"\n'
            'MODEL_C = "gpt-4o-mini"\n'
            'MODEL_D = "gemini-3.7-flash"\n'
            'MODEL_E = "gemini-omni-1.1-flash"\n'
            'MODEL_F = "gemini-embedding-2-preview"\n'
            'MODEL_G = "claude-fable-5.1"\n'
            'MODEL_H = "claude-sonnet-5.5"\n'
            'MODEL_I = "gpt-5.6-terra"\n'
            'MODEL_J = "gemma2:9b"\n'
            'MODEL_K = "gemma4:e12b"\n'
            'MODEL_L = "embeddinggemma:300m"\n'
            'MODEL_M = "gemini-4-helium"\n'
            'MODEL_N = "claude-sonnet-5.6"\n'
            'MODEL_O = "claude-opus-5.6"\n',
            encoding="utf-8",
        )
        self.assertFalse(harness_cli.audit_models(str(self.temp_dir), fix=False))
        self.assertTrue(harness_cli.audit_models(str(self.temp_dir), fix=True))
        updated_text = sample_py.read_text(encoding="utf-8")
        self.assertIn("gemini-helium", updated_text)
        self.assertNotIn("gemini-4-helium", updated_text)
        self.assertIn("gemini-4-carbon", updated_text)
        self.assertIn("gpt-6-luna", updated_text)
        self.assertIn("gemini-omni-1.2-flash", updated_text)
        self.assertIn("gemini-embedding-2", updated_text)
        self.assertIn("claude-fable-5-2", updated_text)
        self.assertIn("claude-sonnet-5-6", updated_text)
        self.assertIn("claude-opus-5-6", updated_text)
        self.assertIn("claude-sonnet-5-5", updated_text)
        self.assertIn("gpt-6.1-terra", updated_text)
        self.assertIn("gemma4:12b", updated_text)
        self.assertIn("embeddinggemma-2:270m", updated_text)
        self.assertTrue(harness_cli.audit_models(str(self.temp_dir), fix=False))

    def test_04_skills_yaml_frontmatter_integrity(self):
        """Verify all SKILL.md files in skills/ have valid YAML frontmatter and zero em dashes."""
        skills_dir = harness_cli.HARNESS_ROOT / "skills"
        skill_files = sorted(skills_dir.glob("*/SKILL.md"))
        self.assertGreaterEqual(len(skill_files), 21)
        em = chr(0x2014)
        for sf in skill_files:
            content = sf.read_text(encoding="utf-8")
            self.assertTrue(content.startswith("---"), f"Missing YAML frontmatter in {sf}")
            self.assertIn("name:", content, f"Missing name field in {sf}")
            self.assertIn("description:", content, f"Missing description field in {sf}")
            self.assertNotIn(em, content, f"Forbidden em dash found in {sf}")

    def test_05_init_workshop_path_name_sanitization_and_bundles(self):
        """Verify init_workshop sanitizes path-prefixed --name and passes all export and integrity gates."""
        target_path = self.temp_dir / "path-based-workshop"
        proj_dir = harness_cli.init_workshop(
            name=str(target_path),
            topic="Gemma 4 & ADK Multi-Agent Lab",
            stack_str="python,adk,agents-cli,polyglot,ollama",
        )
        self.assertEqual(proj_dir.resolve(), target_path.resolve())
        pyproject_text = (proj_dir / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('name = "path-based-workshop"', pyproject_text)
        self.assertNotIn(str(self.temp_dir), pyproject_text)

        # Verify all 5 ADK language tracks exist (Python + Go, Java, Kotlin, TypeScript)
        self.assertTrue((proj_dir / "workshop" / "02_final" / "agent.py").exists())
        self.assertTrue((proj_dir / "workshop" / "02_final" / "sre_agent" / "agent.py").exists())
        self.assertTrue((proj_dir / "workshop" / "02_final" / "polyglot" / "go" / "main.go").exists())
        self.assertTrue(
            (proj_dir / "workshop" / "02_final" / "polyglot" / "java" / "src" / "main" / "java" / "com" / "example" / "adk" / "SreAdkJavaApp.java").exists()
        )
        self.assertTrue(
            (proj_dir / "workshop" / "02_final" / "polyglot" / "kotlin" / "src" / "main" / "kotlin" / "com" / "example" / "adk" / "SreAdkKotlinApp.kt").exists()
        )
        self.assertTrue((proj_dir / "workshop" / "02_final" / "polyglot" / "typescript" / "src" / "agent.ts").exists())

        # Verify compatibility audit, persona loop review, codelab, colab, slides, and test_workshop
        issues = harness_cli.audit_compatibility("python,adk,agents-cli,ollama", str(proj_dir))
        self.assertGreaterEqual(len(issues), 3)
        harness_cli.audit_persona_loop("Gemma 4 & ADK Multi-Agent Lab", str(proj_dir))
        self.assertTrue((proj_dir / "docs" / "00-persona-loop-review-report.md").exists())

        self.assertTrue(harness_cli.export_codelab(str(proj_dir)))
        self.assertTrue((proj_dir / "output" / "open-codelabs" / "codelab.yaml").exists())

        self.assertTrue(harness_cli.export_colab(str(proj_dir)))
        self.assertTrue((proj_dir / "output" / "colab" / "workshop_starter.ipynb").exists())
        self.assertTrue((proj_dir / "output" / "colab" / "workshop_solution.ipynb").exists())
        sol_nb_text = (proj_dir / "output" / "colab" / "workshop_solution.ipynb").read_text(encoding="utf-8")
        self.assertIn("adlc_root_coordinator", sol_nb_text)
        self.assertIn("verify_release_gate", sol_nb_text)

        self.assertTrue(harness_cli.build_slides(str(proj_dir)))
        self.assertTrue((proj_dir / "output" / "slides" / "slides.md").exists())
        self.assertTrue((proj_dir / "output" / "slides" / "index.html").exists())

        self.assertTrue(harness_cli.test_workshop(str(proj_dir)))

    def test_06_multi_stack_scaffolding_modes(self):
        """Verify Flutter/GenUI, Android Compose, TypeScript, and Go scaffolding modes pass integrity checks."""
        for stack_name, expected_rel_file in [
            ("flutter,genui,a2ui", "workshop/01_starter/lib/main.dart"),
            ("android", "workshop/01_starter/app/build.gradle.kts"),
            ("typescript", "workshop/01_starter/src/agent.ts"),
            ("go", "workshop/01_starter/main.go"),
        ]:
            slug = stack_name.split(",")[0] + "-lab"
            proj_dir = harness_cli.init_workshop(
                name=slug,
                topic=f"Workshop for {stack_name}",
                target_dir=str(self.temp_dir),
                stack_str=stack_name,
            )
            self.assertTrue((proj_dir / expected_rel_file).exists(), f"Missing {expected_rel_file} for {stack_name}")
            self.assertTrue(harness_cli.test_workshop(str(proj_dir)))

    def test_07_non_existent_target_returns_false(self):
        """Verify CLI helper functions return False gracefully when given a non-existent directory."""
        missing = str(self.temp_dir / "does-not-exist")
        self.assertFalse(harness_cli.audit_models(missing))
        self.assertFalse(harness_cli.audit_typography(missing))
        self.assertFalse(harness_cli.test_workshop(missing))
        self.assertFalse(harness_cli.build_pdf(missing))
        self.assertFalse(harness_cli.export_codelab(missing))
        self.assertFalse(harness_cli.export_colab(missing))
        self.assertFalse(harness_cli.build_slides(missing))

    def test_08_multi_provider_claude_and_openai_scaffolding(self):
        """Verify Anthropic Claude, OpenAI Responses API, and ADK LiteLlm multi-provider scaffolding."""
        claude_dir = harness_cli.init_workshop(
            name="claude-agent-lab",
            topic="Agentic Workflows with Claude Sonnet 5.6",
            target_dir=str(self.temp_dir),
            stack_str="python,claude",
        )
        claude_pyproject = (claude_dir / "pyproject.toml").read_text(encoding="utf-8")
        claude_env = (claude_dir / ".env.sample").read_text(encoding="utf-8")
        claude_final = (claude_dir / "workshop" / "02_final" / "main.py").read_text(encoding="utf-8")
        self.assertIn(f"anthropic>={harness_cli.DEFAULT_SDK_VERSIONS['python']['anthropic']}", claude_pyproject)
        self.assertIn("ANTHROPIC_API_KEY", claude_env)
        self.assertIn("claude-sonnet-5-6", claude_final)
        self.assertTrue(harness_cli.export_colab(str(claude_dir)))
        self.assertTrue(harness_cli.test_workshop(str(claude_dir)))

        openai_dir = harness_cli.init_workshop(
            name="openai-responses-lab",
            topic="Structured Agents with OpenAI GPT-6.2 Sol",
            target_dir=str(self.temp_dir),
            stack_str="python,openai",
        )
        openai_pyproject = (openai_dir / "pyproject.toml").read_text(encoding="utf-8")
        openai_env = (openai_dir / ".env.sample").read_text(encoding="utf-8")
        openai_final = (openai_dir / "workshop" / "02_final" / "main.py").read_text(encoding="utf-8")
        self.assertIn(f"openai>={harness_cli.DEFAULT_SDK_VERSIONS['python']['openai']}", openai_pyproject)
        self.assertIn("OPENAI_API_KEY", openai_env)
        self.assertIn("gpt-6.2-sol", openai_final)
        self.assertTrue(harness_cli.export_colab(str(openai_dir)))
        self.assertTrue(harness_cli.test_workshop(str(openai_dir)))

        adk_claude_dir = harness_cli.init_workshop(
            name="adk-claude-lab",
            topic="Multi-Provider ADK Agents with LiteLlm",
            target_dir=str(self.temp_dir),
            stack_str="python,adk,claude",
        )
        adk_pyproject = (adk_claude_dir / "pyproject.toml").read_text(encoding="utf-8")
        adk_agent = (adk_claude_dir / "workshop" / "02_final" / "agent.py").read_text(encoding="utf-8")
        self.assertIn("litellm>=1.84.0", adk_pyproject)
        self.assertIn('LiteLlm(model="anthropic/claude-sonnet-5-6")', adk_agent)
        self.assertTrue(harness_cli.test_workshop(str(adk_claude_dir)))

        ts_openai_dir = harness_cli.init_workshop(
            name="ts-openai-lab",
            topic="TypeScript OpenAI Responses Workshop",
            target_dir=str(self.temp_dir),
            stack_str="typescript,openai",
        )
        ts_pkg = (ts_openai_dir / "workshop" / "02_final" / "package.json").read_text(encoding="utf-8")
        ts_agent = (ts_openai_dir / "workshop" / "02_final" / "src" / "agent.ts").read_text(encoding="utf-8")
        self.assertIn('"openai": "^7.74.0"', ts_pkg)
        self.assertIn("gpt-6.2-sol", ts_agent)
        self.assertTrue(harness_cli.test_workshop(str(ts_openai_dir)))

    def test_09_natural_language_prompt_instant_generation(self):
        """Verify natural language prompts (KO/EN) auto-infer provider, 2026 model, stack, and slug, and generate immediately."""
        p_claude = harness_cli.parse_natural_prompt("클로드 최신 모델로 1시간짜리 멀티 에이전트 RAG 워크숍 만들어줘")
        self.assertEqual(p_claude["model"], "claude-sonnet-5-6")
        self.assertIn("claude", p_claude["stack"].split(","))
        self.assertTrue(p_claude["name"].startswith("claude-multi-agent-rag"))
        self.assertNotIn("만들어줘", p_claude["topic"])

        p_fable = harness_cli.parse_natural_prompt("Build a Claude Fable enterprise coding workshop")
        self.assertEqual(p_fable["model"], "claude-fable-5-2")
        self.assertIn("claude", p_fable["stack"].split(","))

        p_openai = harness_cli.parse_natural_prompt("OpenAI GPT 최신 모델로 구조화 출력 핸즈온 랩 만들어줘")
        self.assertEqual(p_openai["model"], "gpt-6.2-sol")
        self.assertIn("openai", p_openai["stack"].split(","))

        p_legacy = harness_cli.parse_natural_prompt("gpt-4o로 데이터 분석 에이전트 만들어줘")
        self.assertEqual(p_legacy["model"], "gpt-6.2-sol")
        self.assertIn("openai", p_legacy["stack"].split(","))

        p_adk_claude = harness_cli.parse_natural_prompt("Google ADK랑 Claude로 멀티 에이전트 실습 만들어줘")
        self.assertEqual(p_adk_claude["model"], "claude-sonnet-5-6")
        self.assertIn("adk", p_adk_claude["stack"].split(","))
        self.assertIn("claude", p_adk_claude["stack"].split(","))

        p_gemma_emb = harness_cli.parse_natural_prompt("Gemma 4와 EmbeddingGemma 2로 로컬 멀티모달 RAG 워크숍 만들어줘")
        self.assertIn("gemma", p_gemma_emb["stack"].split(","))
        self.assertIn("embeddinggemma", p_gemma_emb["stack"].split(","))
        self.assertEqual(p_gemma_emb["model"], "gemma4:e4b")

        p_translate = harness_cli.parse_natural_prompt("TranslateGemma로 다국어 번역 핸즈온 만들어줘")
        self.assertEqual(p_translate["model"], "translategemma")
        self.assertIn("gemma", p_translate["stack"].split(","))

        p_neon_ko = harness_cli.parse_natural_prompt("Gemini 4 Neon으로 에이전트 코딩 워크숍 만들어줘")
        self.assertEqual(p_neon_ko["model"], "gemini-4-neon")
        self.assertIn("gemini", p_neon_ko["stack"].split(","))

        p_neon_kr_alias = harness_cli.parse_natural_prompt("네온 모델로 핸즈온 실습 만들어줘")
        self.assertEqual(p_neon_kr_alias["model"], "gemini-4-neon")
        self.assertEqual(harness_cli.MODEL_REGISTRY["google-gemini"]["mid_tier_reasoning"], "gemini-4-neon")
        self.assertEqual(harness_cli.MODEL_REGISTRY["google-gemini"]["decision_classifier"], "gemini-decision-1")

        # End-to-end prompt generation check (Claude + natural Korean developer prose)
        built_dir = harness_cli.generate_from_prompt(
            "클로드 최신 모델로 멀티 에이전트 워크숍 만들어줘",
            target_dir=str(self.temp_dir),
            init_only=True,
        )
        self.assertTrue(built_dir.exists())
        self.assertTrue((built_dir / "SETUP_GUIDE.md").exists())
        self.assertFalse((built_dir / "gemma4-local-setup-guide.md").exists())
        self.assertIn(f"anthropic>={harness_cli.DEFAULT_SDK_VERSIONS['python']['anthropic']}", (built_dir / "pyproject.toml").read_text(encoding="utf-8"))
        readme_ko = (built_dir / "README.md").read_text(encoding="utf-8")
        runbook_ko = (built_dir / "RUNBOOK.md").read_text(encoding="utf-8")
        setup_ko = (built_dir / "SETUP_GUIDE.md").read_text(encoding="utf-8")
        faq_ko = (built_dir / "docs" / "20-faq.md").read_text(encoding="utf-8")
        lab1_ko = (built_dir / "workshop" / "03_labs" / "01_lab_environment_and_client.md").read_text(encoding="utf-8")
        self.assertIn("레포지토리입니다", readme_ko)
        self.assertNotIn("본 저장소는", readme_ko)
        self.assertIn("진행자 및 TA 런북 (Runbook)", runbook_ko)
        self.assertIn("사전 개발 환경 및 API 키 세팅 가이드", setup_ko)
        self.assertIn("자주 묻는 질문 및 현장 트러블슈팅", faq_ko)
        self.assertIn("실습 목표", lab1_ko)
        harness_cli.audit_persona_loop("클로드 최신 모델로 멀티 에이전트 워크숍", str(built_dir))
        persona_ko = (built_dir / "docs" / "00-persona-loop-review-report.md").read_text(encoding="utf-8")
        self.assertIn("claude-sonnet-5-6", persona_ko)
        self.assertIn("4-페르소나 참가자 관점 사전 점검 리포트", persona_ko)
        self.assertTrue(harness_cli.build_pdf(str(built_dir)))
        self.assertTrue(harness_cli.test_workshop(str(built_dir)))

        gemma_dir = harness_cli.generate_from_prompt(
            "Gemma 4와 EmbeddingGemma 2로 로컬 멀티모달 RAG 워크숍 만들어줘",
            target_dir=str(self.temp_dir),
            init_only=True,
        )
        self.assertTrue(gemma_dir.exists())
        gemma_final = (gemma_dir / "workshop" / "02_final" / "main.py").read_text(encoding="utf-8")
        self.assertIn("embed_with_embeddinggemma2", gemma_final)
        self.assertIn("embeddinggemma-2", gemma_final)
        self.assertTrue(harness_cli.test_workshop(str(gemma_dir)))

    def test_10_modular_package_and_language_detection(self):
        """Verify modular harness package structure, version sync, and KO/JA/ZH/EN prompt language detection."""
        from harness import auditors, exporters, registry, router, scaffolder

        self.assertTrue(hasattr(registry, "MODEL_REGISTRY"))
        self.assertTrue(hasattr(router, "parse_natural_prompt"))
        self.assertTrue(hasattr(scaffolder, "init_workshop"))
        self.assertTrue(hasattr(auditors, "audit_models"))
        self.assertTrue(hasattr(exporters, "generate_from_prompt"))

        self.assertEqual(router.detect_prompt_language("클로드로 실습 만들어줘"), "ko")
        self.assertEqual(router.detect_prompt_language("Claudeでハンズオンを作って"), "ja")
        self.assertEqual(router.detect_prompt_language("用Claude创建工作坊"), "zh")
        self.assertEqual(router.detect_prompt_language("Build a Claude agent workshop"), "en")

    def test_11_workshop_manifest_doctor_and_resilience(self):
        """Verify workshop.json manifest, doctor checks, script sync, offline bundler, and strict auditors."""
        # 1. Harness self-check doctor & script template sync
        self.assertTrue(harness_cli.doctor_workshop())
        for sname in ["build_slides.py", "export_colab.py", "export_open_codelabs.py"]:
            a = harness_cli.HARNESS_ROOT / "scripts" / sname
            b = harness_cli.TEMPLATES_DIR / "script-templates" / sname
            self.assertEqual(a.read_bytes(), b.read_bytes(), f"{sname} drifted between scripts/ and templates/")

        # 2. Offline bundler must not call non-existent `uv pip download`
        bundler_src = (harness_cli.TEMPLATES_DIR / "script-templates" / "bundle_offline_assets.sh").read_text(encoding="utf-8")
        self.assertNotIn("uv pip download", bundler_src)
        self.assertIn("pip download", bundler_src)

        # 3. Canonical workshop.json + requires-python >=3.11 for agents-cli
        proj_dir = harness_cli.init_workshop(
            name="adlc-ready-lab",
            topic="ADLC Workshop with Google ADK and agents-cli",
            target_dir=str(self.temp_dir),
            stack_str="python,adk,agents-cli",
        )
        manifest_path = proj_dir / "workshop.json"
        self.assertTrue(manifest_path.exists())
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["name"], "adlc-ready-lab")
        self.assertIn("agents-cli", manifest["stack"])
        self.assertEqual(manifest["requires_python"], ">=3.11")
        self.assertIn('requires-python = ">=3.11"', (proj_dir / "pyproject.toml").read_text(encoding="utf-8"))

        # 4. Workshop stage-readiness doctor passes on scaffolded workshop
        self.assertTrue(harness_cli.doctor_workshop(str(proj_dir)))

        # 5. audit_models returns False even with fix=True when unfixable google.generativeai import remains
        legacy_dir = self.temp_dir / "legacy_sdk_check"
        legacy_dir.mkdir(parents=True, exist_ok=True)
        (legacy_dir / "legacy.py").write_text("import google.generativeai as genai\n", encoding="utf-8")
        self.assertFalse(harness_cli.audit_models(str(legacy_dir), fix=True))

        # 6. audit_persona_loop reports real WARN when required artifacts are missing
        incomplete_dir = self.temp_dir / "incomplete_ws"
        (incomplete_dir / "docs").mkdir(parents=True, exist_ok=True)
        metrics = harness_cli.audit_persona_loop("Incomplete Workshop", str(incomplete_dir))
        self.assertFalse(metrics["has_manifest"])
        self.assertFalse(metrics["has_check_env"])
        report_txt = (incomplete_dir / "docs" / "00-persona-loop-review-report.md").read_text(encoding="utf-8")
        self.assertIn("WARN", report_txt)

    def test_12_facilitator_kit_duration_and_devcontainer(self):
        """Verify dynamic duration parsing/timelines, Facilitator Kit docs, and .devcontainer generation."""
        from harness import build_session_timeline, parse_duration_minutes

        # 1. Natural language duration parsing
        self.assertEqual(parse_duration_minutes("Gemini 4 Neon으로 90분 워크숍 만들어줘"), 90)
        self.assertEqual(parse_duration_minutes("2시간짜리 Claude 에이전트 실습 만들어줘"), 120)
        self.assertEqual(parse_duration_minutes("Build a 45 min quick lab"), 45)
        self.assertEqual(parse_duration_minutes("Build a 1.5 hours hands-on lab"), 90)
        self.assertEqual(parse_duration_minutes("Build a standard workshop"), 60)

        # 2. Proportional timeline includes break automatically for >= 90 min
        tl_60 = build_session_timeline(60)
        tl_120 = build_session_timeline(120)
        self.assertEqual(tl_60[-1]["end"], 60)
        self.assertNotIn("break", [b["key"] for b in tl_60])
        self.assertEqual(tl_120[-1]["end"], 120)
        self.assertIn("break", [b["key"] for b in tl_120])

        # 3. End-to-end 90-min KO workshop generates Facilitator Kit, DevContainer, and passes all gates
        proj_dir = harness_cli.generate_from_prompt(
            "Gemini 4 Neon으로 90분짜리 에이전트 코딩 워크숍 만들어줘",
            target_dir=str(self.temp_dir),
            init_only=True,
        )
        manifest = json.loads((proj_dir / "workshop.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["duration_minutes"], 90)
        self.assertEqual(manifest["models"]["cloud"], "gemini-4-neon")

        runbook = (proj_dir / "RUNBOOK.md").read_text(encoding="utf-8")
        self.assertIn("총 90분", runbook)
        self.assertIn("무대 투입 10분 전 드라이런 체크리스트", runbook)
        self.assertIn("HTTP 429", runbook)
        self.assertIn("휴식 및 중간 환경 점검", runbook)

        for rel in [
            "docs/facilitator/EVENT_COMMS.md",
            "docs/facilitator/TA_PLAYBOOK.md",
            "docs/facilitator/SPEAKER_CHEATSHEET.md",
            ".devcontainer/devcontainer.json",
        ]:
            self.assertTrue((proj_dir / rel).exists(), f"Missing facilitator artifact: {rel}")

        dc = json.loads((proj_dir / ".devcontainer" / "devcontainer.json").read_text(encoding="utf-8"))
        self.assertIn("python", dc["image"])
        self.assertIn("GEMINI_API_KEY", dc["remoteEnv"])

        self.assertTrue(harness_cli.doctor_workshop(str(proj_dir)))
        self.assertTrue(harness_cli.test_workshop(str(proj_dir)))

    def test_13_mcp_server_and_adk_v214_updates(self):
        """Verify MCP Server (FastMCP) + ADK MCPToolset scaffolding, ADK v2.14+ EvalSet schema, and compatibility checks."""
        # 1. Natural language routing detects both mcp and adk + duration
        parsed = harness_cli.parse_natural_prompt("MCP 서버와 Google ADK로 90분 워크숍 만들어줘")
        parsed_stack = parsed["stack"].split(",")
        self.assertIn("mcp", parsed_stack)
        self.assertIn("adk", parsed_stack)
        self.assertEqual(parsed["duration"], 90)

        # 2. Scaffold ADK + MCP workshop
        adk_mcp_dir = harness_cli.generate_from_prompt(
            "MCP 서버와 Google ADK로 90분 워크숍 만들어줘",
            target_dir=str(self.temp_dir),
            init_only=True,
        )
        pyproject_txt = (adk_mcp_dir / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn("google-adk[mcp]>=2.14.0", pyproject_txt)
        self.assertIn("mcp[cli]>=1.20.0", pyproject_txt)

        env_sample = (adk_mcp_dir / ".env.sample").read_text(encoding="utf-8")
        self.assertIn("MCP_SERVER_URL=http://127.0.0.1:8001/mcp", env_sample)

        self.assertTrue((adk_mcp_dir / "workshop" / "01_starter" / "mcp_server.py").exists())
        self.assertTrue((adk_mcp_dir / "workshop" / "02_final" / "mcp_server.py").exists())

        final_agent_txt = (adk_mcp_dir / "workshop" / "02_final" / "agent.py").read_text(encoding="utf-8")
        self.assertIn("MCPToolset", final_agent_txt)
        self.assertIn("StreamableHTTPConnectionParams", final_agent_txt)

        # Verify ADK v2.14+ Pydantic EvalSet schema
        evalset_data = json.loads((adk_mcp_dir / "workshop" / "02_final" / "evalset.json").read_text(encoding="utf-8"))
        self.assertIsInstance(evalset_data, dict)
        self.assertEqual(evalset_data.get("eval_set_id"), "sre_release_gate_evalset")
        self.assertTrue(isinstance(evalset_data.get("eval_cases"), list) and len(evalset_data["eval_cases"]) > 0)

        # Verify DevContainer forwards both 8000 (adk web) and 8001 (FastMCP)
        dc = json.loads((adk_mcp_dir / ".devcontainer" / "devcontainer.json").read_text(encoding="utf-8"))
        self.assertIn(8000, dc["forwardPorts"])
        self.assertIn(8001, dc["forwardPorts"])
        self.assertEqual(dc["remoteEnv"].get("MCP_SERVER_URL"), "http://127.0.0.1:8001/mcp")

        # Verify compatibility audit, doctor, and integrity checks
        issues = harness_cli.audit_compatibility("python,adk,mcp", str(adk_mcp_dir))
        self.assertTrue(any("MCP" in it["tool"] for it in issues))
        self.assertTrue(harness_cli.doctor_workshop(str(adk_mcp_dir)))
        self.assertTrue(harness_cli.test_workshop(str(adk_mcp_dir)))

        # 3. Scaffold standalone MCP server workshop (without ADK)
        mcp_only_dir = harness_cli.generate_from_prompt(
            "FastMCP로 MCP 서버 핸즈온 실습 만들어줘",
            target_dir=str(self.temp_dir),
            init_only=True,
        )
        mcp_pyproject = (mcp_only_dir / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn("mcp[cli]>=1.20.0", mcp_pyproject)
        self.assertNotIn("google-adk", mcp_pyproject)
        self.assertTrue((mcp_only_dir / "workshop" / "01_starter" / "mcp_server.py").exists())
        self.assertTrue((mcp_only_dir / "workshop" / "02_final" / "mcp_server.py").exists())
        self.assertTrue(harness_cli.test_workshop(str(mcp_only_dir)))

    def test_14_facilitator_metadata_venue_signage_and_lab_checkpoints(self):
        """Verify --event, --facilitator, --repo, --survey-url flow into workshop.json, Facilitator Kit, and labs."""
        proj_dir = harness_cli.generate_from_prompt(
            "90분짜리 Claude 에이전트 워크숍 만들어줘",
            target_dir=str(self.temp_dir),
            init_only=True,
            facilitator="홍길동",
            event_name="GDG DevFest Seoul 2026",
            repo="gdg-seoul/claude-agent-lab",
            survey_url="https://forms.gle/devfest2026",
        )
        manifest = json.loads((proj_dir / "workshop.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["event"]["event_name"], "GDG DevFest Seoul 2026")
        self.assertEqual(manifest["event"]["facilitator"], "홍길동")
        self.assertEqual(manifest["event"]["repo"], "gdg-seoul/claude-agent-lab")
        self.assertEqual(manifest["event"]["survey_url"], "https://forms.gle/devfest2026")

        runbook = (proj_dir / "RUNBOOK.md").read_text(encoding="utf-8")
        comms = (proj_dir / "docs" / "facilitator" / "EVENT_COMMS.md").read_text(encoding="utf-8")
        venue = (proj_dir / "docs" / "facilitator" / "VENUE_CHECKLIST.md").read_text(encoding="utf-8")
        signage = (proj_dir / "docs" / "facilitator" / "ROOM_SIGNAGE.md").read_text(encoding="utf-8")
        cheatsheet = (proj_dir / "docs" / "facilitator" / "SPEAKER_CHEATSHEET.md").read_text(encoding="utf-8")
        labs_readme = (proj_dir / "workshop" / "03_labs" / "README.md").read_text(encoding="utf-8")
        lab2 = (proj_dir / "workshop" / "03_labs" / "02_lab_structured_outputs.md").read_text(encoding="utf-8")

        self.assertIn("GDG DevFest Seoul 2026", runbook)
        self.assertIn("홍길동", runbook)
        self.assertIn("gdg-seoul/claude-agent-lab", comms)
        self.assertIn("https://forms.gle/devfest2026", comms)
        self.assertIn("D-7", venue)
        self.assertIn("VENUE_WIFI_NAME", signage)
        self.assertIn("python3 workshop/01_starter/main.py", cheatsheet)
        self.assertIn("휴식", labs_readme)
        self.assertIn("예상 출력 결과", lab2)
        self.assertIn("챌린지", lab2)
        self.assertTrue(harness_cli.doctor_workshop(str(proj_dir)))

    def test_15_slides_manifest_sync_presenter_and_ko(self):
        """Verify slides sync with 90-min KO Claude workshop, presenter timer/notes, PPTX notes, and full GAS deck."""
        proj_dir = harness_cli.generate_from_prompt(
            "클로드 최신 모델로 90분 워크숍 만들어줘",
            target_dir=str(self.temp_dir),
            init_only=True,
            repo="my-org/claude-ko-90",
            facilitator="김퍼실",
            event_name="Build with AI Korea",
        )
        self.assertTrue(harness_cli.build_slides(str(proj_dir)))
        slides_dir = proj_dir / "output" / "slides"
        slides_md = (slides_dir / "slides.md").read_text(encoding="utf-8")
        index_html = (slides_dir / "index.html").read_text(encoding="utf-8")
        gas_txt = (slides_dir / "create_google_slides.gs").read_text(encoding="utf-8")

        self.assertIn("90m", slides_md)
        self.assertIn("ANTHROPIC_API_KEY", slides_md)
        self.assertNotIn("GEMINI_API_KEY", slides_md)
        self.assertNotIn("JAICHANGPARK", slides_md)
        self.assertIn("세션 타임라인", slides_md)
        self.assertIn("timerDisplay", index_html)
        self.assertIn("notesDrawer", index_html)
        self.assertIn("90:00", index_html)
        self.assertIn("slidesSpec", gas_txt)
        self.assertIn("getSpeakerNotesShape", gas_txt)

        from pptx import Presentation

        prs = Presentation(str(slides_dir / "slides.pptx"))
        self.assertGreaterEqual(len(prs.slides), 8)
        self.assertTrue(bool(prs.slides[0].notes_slide.notes_text_frame.text.strip()))

    def test_16_dual_pdf_markdown_rendering(self):
        """Verify build_pdf produces separate Attendee Handout and Facilitator Kit PDFs readable by PyMuPDF."""
        import fitz

        proj_dir = harness_cli.generate_from_prompt(
            "90분짜리 OpenAI GPT 에이전트 워크숍 만들어줘",
            target_dir=str(self.temp_dir),
            init_only=True,
            event_name="AI Summit 2026",
            repo="ai-summit/openai-lab",
        )
        harness_cli.audit_persona_loop("90분짜리 OpenAI GPT 에이전트 워크숍", str(proj_dir))
        self.assertTrue(harness_cli.build_pdf(str(proj_dir)))

        pdf_dir = proj_dir / "output" / "pdf"
        prep_pdf = pdf_dir / f"{proj_dir.name}-prep-guide.pdf"
        fac_pdf = pdf_dir / f"{proj_dir.name}-facilitator-kit.pdf"
        self.assertTrue(prep_pdf.exists() and prep_pdf.stat().st_size > 1000)
        self.assertTrue(fac_pdf.exists() and fac_pdf.stat().st_size > 1000)

        with fitz.open(str(prep_pdf)) as doc_att:
            self.assertGreaterEqual(len(doc_att), 3)
        with fitz.open(str(fac_pdf)) as doc_fac:
            self.assertGreaterEqual(len(doc_fac), 3)

    def test_17_colab_codelabs_manifest_mcp_and_yaml_escape(self):
        """Verify Colab manifest repo/MCP/non-Python support and Open Codelabs safe YAML escaping."""
        # 1. Topic with quotes + MCP stack
        mcp_dir = harness_cli.init_workshop(
            name="mcp-quoted-lab",
            topic='Build "Production" MCP Tools: FastMCP & ADK',
            target_dir=str(self.temp_dir),
            stack_str="python,mcp",
            repo="my-org/mcp-quoted-lab",
            survey_url="https://forms.gle/mcp-survey",
        )
        self.assertTrue(harness_cli.export_codelab(str(mcp_dir)))
        self.assertTrue(harness_cli.export_colab(str(mcp_dir)))

        codelab_yaml = (mcp_dir / "output" / "open-codelabs" / "codelab.yaml").read_text(encoding="utf-8")
        self.assertIn('description: "Build \\"Production\\" MCP Tools: FastMCP & ADK"', codelab_yaml)
        self.assertIn("https://github.com/my-org/mcp-quoted-lab", codelab_yaml)
        self.assertNotIn("JAICHANGPARK/workshop-harness", codelab_yaml)
        self.assertNotIn("duration:", codelab_yaml)
        for required_key in ("version: 1", "is_public: true", 'guide_markdown: "guide.md"', "steps:", "materials:"):
            self.assertIn(required_key, codelab_yaml)

        starter_nb = (mcp_dir / "output" / "colab" / "workshop_starter.ipynb").read_text(encoding="utf-8")
        self.assertIn("my-org/mcp-quoted-lab", starter_nb)
        self.assertIn("mcp[cli]", starter_nb)
        self.assertTrue(harness_cli.test_workshop(str(mcp_dir)))

        # 2. Non-Python (TypeScript) companion notebook
        ts_dir = harness_cli.init_workshop(
            name="ts-companion-lab",
            topic="TypeScript Gemini Agents",
            target_dir=str(self.temp_dir),
            stack_str="typescript,openai",
            repo="my-org/ts-companion-lab",
        )
        self.assertTrue(harness_cli.export_colab(str(ts_dir)))
        ts_nb = (ts_dir / "output" / "colab" / "workshop_starter.ipynb").read_text(encoding="utf-8")
        self.assertIn("codespaces.new/my-org/ts-companion-lab", ts_nb)
        self.assertTrue(harness_cli.test_workshop(str(ts_dir)))

    def test_18_rebuild_workflow_and_doctor_sync(self):
        """Verify rebuild_workshop re-syncs RUNBOOK, Slides, Colab, Open Codelabs, and dual PDFs from workshop.json."""
        proj_dir = harness_cli.generate_from_prompt(
            "Gemini 4 Hydrogen으로 60분 워크숍 만들어줘",
            target_dir=str(self.temp_dir),
            init_only=True,
        )
        # Update workshop.json after initial generation (change duration 60 -> 90 and set real event/repo)
        manifest_path = proj_dir / "workshop.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["duration_minutes"] = 90
        manifest["event"]["event_name"] = "Updated Summit 2026"
        manifest["event"]["repo"] = "updated-org/ws-90"
        manifest["event"]["survey_url"] = "https://forms.gle/updated90"
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        self.assertTrue(harness_cli.rebuild_workshop(str(proj_dir), refresh_facilitator=True))
        self.assertIn("총 90분", (proj_dir / "RUNBOOK.md").read_text(encoding="utf-8"))
        self.assertIn("90m", (proj_dir / "output" / "slides" / "slides.md").read_text(encoding="utf-8"))
        self.assertIn("Updated Summit 2026", (proj_dir / "output" / "slides" / "slides.md").read_text(encoding="utf-8"))
        self.assertIn("updated-org/ws-90", (proj_dir / "output" / "colab" / "workshop_starter.ipynb").read_text(encoding="utf-8"))
        self.assertTrue((proj_dir / "output" / "pdf" / f"{proj_dir.name}-facilitator-kit.pdf").exists())

    def test_19_gemini_4_live_scaffolding_and_upgrades(self):
        """Verify Gemini 4 Live (gemini-4-live / gemini-4-live-translate) registry, router, scaffolding, and audit upgrades."""
        # 1. Registry & deprecation auto-upgrade
        self.assertEqual(harness_cli.MODEL_REGISTRY["google-gemini"]["live_multimodal"], "gemini-4-live")
        self.assertEqual(harness_cli.MODEL_REGISTRY["google-gemini"]["live_translate"], "gemini-4-live-translate")

        legacy_live_dir = self.temp_dir / "legacy_live"
        legacy_live_dir.mkdir(parents=True, exist_ok=True)
        legacy_file = legacy_live_dir / "live_app.py"
        legacy_file.write_text(
            'm1 = "gemini-3.8-live"\n'
            'm2 = "gemini-3.8-live-extended-thinking"\n'
            'm3 = "gemini-3.5-live-translate-preview"\n',
            encoding="utf-8",
        )
        self.assertTrue(harness_cli.audit_models(str(legacy_live_dir), fix=True))
        upgraded = legacy_file.read_text(encoding="utf-8")
        self.assertIn('"gemini-4-live"', upgraded)
        self.assertIn('"gemini-4-live-translate"', upgraded)
        self.assertNotIn("gemini-3.8-live", upgraded)

        # 2. Natural language routing
        p_live = harness_cli.parse_natural_prompt("Gemini 4 Live로 90분 실시간 음성 에이전트 워크숍 만들어줘")
        self.assertEqual(p_live["model"], "gemini-4-live")
        self.assertIn("gemini-live", p_live["stack"].split(","))
        self.assertEqual(p_live["duration"], 90)

        p_trans = harness_cli.parse_natural_prompt("Gemini 4 Live 실시간 통역 워크숍 만들어줘")
        self.assertEqual(p_trans["model"], "gemini-4-live-translate")
        self.assertIn("gemini-live", p_trans["stack"].split(","))

        # 3. End-to-end scaffolding & verification gates
        live_dir = harness_cli.generate_from_prompt(
            "Gemini 4 Live로 90분 실시간 음성 에이전트 워크숍 만들어줘",
            target_dir=str(self.temp_dir),
            init_only=True,
        )
        pyproject_txt = (live_dir / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn(f"google-genai>={harness_cli.DEFAULT_SDK_VERSIONS['python']['google-genai']}", pyproject_txt)

        env_sample = (live_dir / ".env.sample").read_text(encoding="utf-8")
        self.assertIn("GEMINI_LIVE_MODEL=gemini-4-live", env_sample)
        self.assertIn("GEMINI_LIVE_THINKING_LEVEL=MINIMAL", env_sample)

        starter_live = live_dir / "workshop" / "01_starter" / "live_session.py"
        final_live = live_dir / "workshop" / "02_final" / "live_session.py"
        self.assertTrue(starter_live.exists())
        self.assertTrue(final_live.exists())
        final_src = final_live.read_text(encoding="utf-8")
        self.assertIn("thinking_level", final_src)
        self.assertIn("send_context_update", final_src)
        self.assertIn("NON_BLOCKING", final_src)

        lab1_src = (live_dir / "workshop" / "03_labs" / "01_lab_environment_and_client.md").read_text(encoding="utf-8")
        self.assertIn("gemini-4-live", lab1_src)

        issues = harness_cli.audit_compatibility("python,gemini-live", str(live_dir))
        self.assertTrue(any("Gemini 4 Live" in it["tool"] for it in issues))
        self.assertTrue(harness_cli.doctor_workshop(str(live_dir)))
        self.assertTrue(harness_cli.test_workshop(str(live_dir)))

    def test_20_sdk_versions_snapshot_and_live_resolver(self):
        """Verify Dec 2026 SDK snapshot across all 5 ecosystems and mocked live registry resolution."""
        from unittest.mock import patch
        from harness import versions as vmod

        # 1. Verify December 2026 baseline snapshot
        snap = harness_cli.resolve_sdk_versions(["python", "adk"], live=False)
        self.assertEqual(snap["source"], "snapshot")
        self.assertEqual(snap["versions"]["python"]["google-genai"], "3.8.0")
        self.assertEqual(snap["versions"]["python"]["anthropic"], "2.25.0")
        self.assertEqual(snap["versions"]["python"]["openai"], "3.67.0")
        self.assertEqual(snap["versions"]["npm"]["@google/genai"], "3.6.1")
        self.assertEqual(snap["versions"]["npm"]["@google/adk"], "2.5.0")
        self.assertEqual(snap["versions"]["pub"]["genui"], "0.10.0")
        self.assertEqual(snap["versions"]["maven"]["androidx.compose:compose-bom"], "2026.11.01")
        self.assertEqual(snap["versions"]["maven"]["com.google.genai:google-genai-kotlin"], "2.3.0")
        self.assertEqual(snap["versions"]["go"]["google.golang.org/adk/v2"], "v2.1.0")

        # 2. Verify live resolver upgrades newer stable versions, rejects prereleases/downgrades, and handles errors
        vmod._LIVE_VERSION_CACHE.clear()

        def fake_pypi(pkg, timeout=2.5):
            return {
                "google-genai": "3.9.0",       # newer stable -> adopt
                "anthropic": "3.0.0a1",        # prerelease -> reject
                "openai": "2.0.0",             # older than floor -> reject
            }.get(pkg)  # others return None (simulated network error)

        with patch.object(vmod, "_fetch_pypi", side_effect=fake_pypi), patch.dict(
            vmod._FETCHERS, {"python": fake_pypi}
        ):
            live_res = vmod.resolve_sdk_versions(["python", "gemini", "claude", "openai"], live=True)
            self.assertEqual(live_res["source"], "live")
            self.assertEqual(live_res["versions"]["python"]["google-genai"], "3.9.0")
            self.assertEqual(live_res["versions"]["python"]["anthropic"], "2.25.0")
            self.assertEqual(live_res["versions"]["python"]["openai"], "3.67.0")
        vmod._LIVE_VERSION_CACHE.clear()

        # 3. Verify updated multi-ecosystem scaffolding (Android, Flutter, TypeScript, Go, Java, Kotlin)
        and_dir = harness_cli.init_workshop("and-latest", "Android Compose Lab", str(self.temp_dir), "android")
        and_gradle = (and_dir / "workshop" / "02_final" / "app" / "build.gradle.kts").read_text(encoding="utf-8")
        self.assertIn("compose-bom:2026.11.01", and_gradle)
        self.assertIn("google-genai-kotlin:2.3.0", and_gradle)

        fl_dir = harness_cli.init_workshop("fl-latest", "Flutter GenUI Lab", str(self.temp_dir), "flutter,genui")
        fl_pub = (fl_dir / "workshop" / "02_final" / "pubspec.yaml").read_text(encoding="utf-8")
        self.assertIn("genui: ^0.10.0", fl_pub)
        self.assertIn("firebase_ai: ^2.0.0", fl_pub)

        ts_dir = harness_cli.init_workshop("ts-latest", "TypeScript ADK Lab", str(self.temp_dir), "typescript,adk")
        ts_pkg = (ts_dir / "workshop" / "02_final" / "package.json").read_text(encoding="utf-8")
        self.assertIn('"@google/genai": "^3.6.1"', ts_pkg)
        self.assertIn('"@google/adk": "^2.5.0"', ts_pkg)

        go_dir = harness_cli.init_workshop("go-latest", "Go ADK Lab", str(self.temp_dir), "go,adk")
        go_mod = (go_dir / "workshop" / "02_final" / "go.mod").read_text(encoding="utf-8")
        self.assertIn("google.golang.org/adk/v2 v2.1.0", go_mod)
        self.assertIn("google.golang.org/genai v1.78.0", go_mod)

        java_dir = harness_cli.init_workshop("java-latest", "Java ADK Lab", str(self.temp_dir), "java,adk")
        java_pom = (java_dir / "workshop" / "02_final" / "pom.xml").read_text(encoding="utf-8")
        self.assertIn("<version>1.15.0</version>", java_pom)
        manifest = json.loads((java_dir / "workshop.json").read_text(encoding="utf-8"))
        self.assertIn("sdk_versions", manifest)
        self.assertEqual(manifest["sdk_versions"]["source"], "snapshot")

    def test_21_open_codelabs_cli_push_idempotency_and_error_handling(self):
        """Verify `export_open_codelabs.py --push` fail-fast exit codes, global flags, and idempotent codelab_id sync."""
        proj_dir = harness_cli.init_workshop(
            name="oc-push-lab",
            topic="Open Codelabs CLI Integration Lab",
            target_dir=str(self.temp_dir),
            stack_str="python,gemini",
        )
        script = proj_dir / "scripts" / "export_open_codelabs.py"
        self.assertTrue(script.exists())

        # Case A: missing `oc` on PATH must exit non-zero
        env_no_oc = os.environ.copy()
        env_no_oc["PATH"] = str(self.temp_dir / "empty_bin")
        (self.temp_dir / "empty_bin").mkdir(exist_ok=True)
        res_missing = subprocess.run(
            [sys.executable, str(script), "--target", str(proj_dir), "--push"],
            env=env_no_oc,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(res_missing.returncode, 0)
        self.assertIn("oc", res_missing.stdout + res_missing.stderr)

        # Case B: mock `oc` exits 1 -> must fail non-zero and surface stderr
        mock_bin = self.temp_dir / "mock_bin"
        mock_bin.mkdir(exist_ok=True)
        mock_oc = mock_bin / "oc"
        mock_oc.write_text(
            "#!/usr/bin/env python3\n"
            "import sys\n"
            "print('Error: Unauthorized session. Run oc auth login.', file=sys.stderr)\n"
            "sys.exit(1)\n",
            encoding="utf-8",
        )
        os.chmod(mock_oc, 0o755)
        env_with_oc = os.environ.copy()
        env_with_oc["PATH"] = f"{mock_bin}:{os.environ.get('PATH', '')}"

        res_fail = subprocess.run(
            [sys.executable, str(script), "--target", str(proj_dir), "--push"],
            env=env_with_oc,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(res_fail.returncode, 0)
        self.assertIn("Unauthorized session", res_fail.stdout + res_fail.stderr)

        # Case C: mock `oc` succeeds, persists codelab_id, and reuses --id on 2nd push
        args_log = self.temp_dir / "oc_args.jsonl"
        mock_oc.write_text(
            "#!/usr/bin/env python3\n"
            "import json, pathlib, sys\n"
            f"log_path = pathlib.Path({str(args_log)!r})\n"
            "argv = sys.argv[1:]\n"
            "with log_path.open('a', encoding='utf-8') as f:\n"
            "    f.write(json.dumps(argv) + '\\n')\n"
            "has_id = '--id' in argv\n"
            "cid = argv[argv.index('--id') + 1] if has_id else 'cl-test-123'\n"
            "op = 'updated' if has_id else 'created'\n"
            "print(json.dumps({'status': 'ok', 'operation': op, 'codelab_id': cid, 'steps': 3, 'quizzes': 0, 'materials': 2}))\n",
            encoding="utf-8",
        )
        os.chmod(mock_oc, 0o755)

        # 1st push with --profile and --base-url
        res_1 = subprocess.run(
            [
                sys.executable,
                str(script),
                "--target",
                str(proj_dir),
                "--push",
                "--profile",
                "local",
                "--base-url",
                "http://localhost:8080",
            ],
            env=env_with_oc,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res_1.returncode, 0, msg=res_1.stdout + res_1.stderr)
        calls = [json.loads(line) for line in args_log.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][:6], ["--json", "--profile", "local", "--base-url", "http://localhost:8080", "codelab"])
        self.assertIn("push", calls[0])
        self.assertIn("--manifest", calls[0])
        self.assertNotIn("--id", calls[0])

        manifest_after_1 = json.loads((proj_dir / "workshop.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest_after_1["open_codelabs"]["codelab_id"], "cl-test-123")
        self.assertEqual(manifest_after_1["open_codelabs"]["profile"], "local")
        yaml_after_1 = (proj_dir / "output" / "open-codelabs" / "codelab.yaml").read_text(encoding="utf-8")
        self.assertIn('id: "cl-test-123"', yaml_after_1)

        # 2nd push without --id automatically reuses saved codelab_id
        res_2 = subprocess.run(
            [sys.executable, str(script), "--target", str(proj_dir), "--push"],
            env=env_with_oc,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res_2.returncode, 0, msg=res_2.stdout + res_2.stderr)
        calls = [json.loads(line) for line in args_log.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(len(calls), 2)
        self.assertIn("--id", calls[1])
        self.assertEqual(calls[1][calls[1].index("--id") + 1], "cl-test-123")
        yaml_after_2 = (proj_dir / "output" / "open-codelabs" / "codelab.yaml").read_text(encoding="utf-8")
        self.assertIn('id: "cl-test-123"', yaml_after_2)

        # 3rd push with explicit --id overrides saved codelab_id
        res_3 = subprocess.run(
            [sys.executable, str(script), "--target", str(proj_dir), "--push", "--id", "cl-override-999"],
            env=env_with_oc,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res_3.returncode, 0, msg=res_3.stdout + res_3.stderr)
        calls = [json.loads(line) for line in args_log.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(len(calls), 3)
        self.assertIn("--id", calls[2])
        self.assertEqual(calls[2][calls[2].index("--id") + 1], "cl-override-999")

    def test_22_nano_banana_3_image_gen_workshop_harness(self):
        """Verify Nano Banana 3 (gemini-nano-banana-3) routing, image_studio.py scaffolding, Colab, and verification."""
        # 1. Natural language routing (KO/EN + Nano Banana 2.1 fallback)
        ko_route = harness_cli.parse_natural_prompt("나노 바나나 3로 이미지 생성 핸즈온 워크숍 만들어줘")
        self.assertEqual(ko_route["model"], "gemini-nano-banana-3")
        self.assertIn("image-gen", ko_route["stack"].split(","))
        self.assertEqual(ko_route["lang"], "ko")
        self.assertIn("nanobanana3", ko_route["name"])

        en_route = harness_cli.parse_natural_prompt(
            "Build a 90 min Nano Banana 3 transparent PNG and layer decomposition workshop"
        )
        self.assertEqual(en_route["model"], "gemini-nano-banana-3")
        self.assertIn("image-gen", en_route["stack"].split(","))
        self.assertEqual(en_route["duration"], 90)

        nb21_route = harness_cli.parse_natural_prompt("Nano Banana 2.1로 이미지 편집 실습 만들어줘")
        self.assertEqual(nb21_route["model"], "gemini-nano-banana-2.1")
        self.assertIn("image-gen", nb21_route["stack"].split(","))

        # 2. Full scaffolding + compatibility audit + Colab/Codelabs export + verify_workshop
        img_dir = harness_cli.init_workshop(
            name="nano-banana-3-lab",
            topic="나노 바나나 3 투명 배경 및 레이어 분해 이미지 생성 실습",
            target_dir=str(self.temp_dir),
            stack_str="python,gemini",
        )
        harness_cli.audit_compatibility("python,gemini,image-gen", str(img_dir))
        self.assertTrue(harness_cli.export_colab(str(img_dir)))
        self.assertTrue(harness_cli.export_codelab(str(img_dir)))

        starter_img = (img_dir / "workshop" / "01_starter" / "image_studio.py").read_text(encoding="utf-8")
        final_img = (img_dir / "workshop" / "02_final" / "image_studio.py").read_text(encoding="utf-8")
        for text in (starter_img, final_img):
            self.assertIn("gemini-nano-banana-3", text)
            self.assertIn("v1beta", text)
            self.assertIn("transparent", text)
        self.assertIn("previous_interaction_id", final_img)
        self.assertIn("thinking_level", final_img)

        pyproject = (img_dir / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn("google-genai>=3.8.0", pyproject)
        self.assertIn("pillow>=", pyproject)

        lab1 = (img_dir / "workshop" / "03_labs" / "01_lab_environment_and_client.md").read_text(encoding="utf-8")
        lab3 = (img_dir / "workshop" / "03_labs" / "03_lab_end_to_end_pipeline.md").read_text(encoding="utf-8")
        self.assertIn("gemini-nano-banana-3", lab1)
        self.assertIn("image_studio.py", lab1)
        self.assertIn("image_studio.py", lab3)

        compat_md = (img_dir / "docs" / "00-architecture-compatibility-matrix.md").read_text(encoding="utf-8")
        self.assertIn("Nano Banana 3", compat_md)
        self.assertIn("v1beta", compat_md)

        starter_nb = (img_dir / "output" / "colab" / "workshop_starter.ipynb").read_text(encoding="utf-8")
        self.assertIn("pillow", starter_nb)
        self.assertIn("gemini-nano-banana-3", starter_nb)

        self.assertTrue(harness_cli.test_workshop(str(img_dir)))

        # 3. End-to-end 9-step natural language prompt generation:
        #    "nano banana 3 생성 워크숍에대한 자료 만들어줘" -> cohesive materials + code across all bundles
        full_dir = harness_cli.generate_from_prompt(
            "nano banana 3 생성 워크숍에대한 자료 만들어줘",
            target_dir=str(self.temp_dir),
            live_versions=False,
        )
        manifest = json.loads((full_dir / "workshop.json").read_text(encoding="utf-8"))
        self.assertFalse(manifest["topic"].endswith("에대한 자료"))
        self.assertEqual(manifest["models"]["cloud"], "gemini-nano-banana-3")

        starter_main = (full_dir / "workshop" / "01_starter" / "main.py").read_text(encoding="utf-8")
        final_main = (full_dir / "workshop" / "02_final" / "main.py").read_text(encoding="utf-8")
        self.assertIn("image_studio", starter_main)
        self.assertIn("image_studio", final_main)
        self.assertNotIn("embed_with_embeddinggemma2", final_main)
        self.assertNotIn("WorkshopTaskResult", starter_main)
        self.assertNotIn("WorkshopTaskResult", final_main)

        prompt_pack = (full_dir / "prompt-pack" / "README.md").read_text(encoding="utf-8")
        self.assertIn("previous_interaction_id", prompt_pack)
        self.assertIn("transparent", prompt_pack)
        self.assertNotIn("WorkshopTaskResult", prompt_pack)

        runbook = (full_dir / "RUNBOOK.md").read_text(encoding="utf-8")
        slides_md = (full_dir / "output" / "slides" / "slides.md").read_text(encoding="utf-8")
        self.assertIn("레이어 분해", runbook)
        self.assertIn("레이어 분해", slides_md)
        self.assertNotIn("Structured Output (JSON 스키마 응답)", runbook)

        faq_md = (full_dir / "docs" / "20-faq.md").read_text(encoding="utf-8")
        self.assertIn("v1beta", faq_md)
        self.assertIn("SynthID", faq_md)

        self.assertTrue(list((full_dir / "output" / "pdf").glob("*-prep-guide.pdf")))
        self.assertTrue(list((full_dir / "output" / "pdf").glob("*-facilitator-kit.pdf")))
        self.assertTrue((full_dir / "output" / "slides" / "slides.pptx").exists())
        self.assertTrue((full_dir / "output" / "slides" / "index.html").exists())
        self.assertTrue((full_dir / "output" / "colab" / "workshop_starter.ipynb").exists())
        self.assertTrue((full_dir / "output" / "open-codelabs" / "codelab.yaml").exists())
        self.assertTrue(harness_cli.doctor_workshop(str(full_dir)))
        self.assertTrue(harness_cli.test_workshop(str(full_dir)))

    def test_23_openai_dec2026_models_image_realtime_and_agents_sdk(self):
        """Verify Dec 2026 OpenAI lineup routing, gpt-image-2.6 isolation, Realtime/Live, and Agents SDK scaffolding."""
        # 1. Natural language prompt routing for new OpenAI models & tracks
        r_astra = harness_cli.parse_natural_prompt("OpenAI GPT-6.3 Astra로 심층 코딩 워크숍 만들어줘")
        self.assertEqual(r_astra["model"], "gpt-6.3-astra")
        self.assertIn("openai", r_astra["stack"].split(","))

        r_live = harness_cli.parse_natural_prompt("OpenAI GPT-Live 1.1 실시간 음성 에이전트 워크숍 만들어줘")
        self.assertEqual(r_live["model"], "gpt-live-1.1")
        self.assertIn("openai-realtime", r_live["stack"].split(","))
        self.assertNotIn("gemini-live", r_live["stack"].split(","))

        r_rt_tr = harness_cli.parse_natural_prompt("OpenAI GPT-Realtime 2.1로 실시간 통역 실습 만들어줘")
        self.assertEqual(r_rt_tr["model"], "gpt-realtime-translate")
        self.assertIn("openai-realtime", r_rt_tr["stack"].split(","))

        r_img = harness_cli.parse_natural_prompt("OpenAI GPT-Image-2.6 Sunburst로 이미지 생성 워크숍 만들어줘")
        self.assertEqual(r_img["model"], "gpt-image-2.6-sunburst")
        self.assertIn("image-gen", r_img["stack"].split(","))

        r_agents = harness_cli.parse_natural_prompt("OpenAI Agents SDK로 멀티 에이전트 워크숍 만들어줘")
        self.assertEqual(r_agents["model"], "gpt-6.2-sol")
        self.assertIn("openai-agents", r_agents["stack"].split(","))

        r_hc = harness_cli.parse_natural_prompt("OpenAI GPT-6.3 Astra Healthcare 의료 검색 실습 만들어줘")
        self.assertEqual(r_hc["model"], "gpt-6.3-astra-healthcare")

        # 2. Verify OpenAI gpt-image-2.6-sunburst scaffolding is isolated from Gemini Nano Banana 3
        oa_img_dir = harness_cli.init_workshop(
            name="openai-image-26-lab",
            topic="OpenAI GPT-Image-2.6 Sunburst 이미지 생성 및 SVG 편집 실습",
            target_dir=str(self.temp_dir),
            stack_str="python,openai,image-gen",
            model_name="gpt-image-2.6-sunburst",
        )
        oa_starter_img = (oa_img_dir / "workshop" / "01_starter" / "image_studio.py").read_text(encoding="utf-8")
        oa_final_img = (oa_img_dir / "workshop" / "02_final" / "image_studio.py").read_text(encoding="utf-8")
        for text in (oa_starter_img, oa_final_img):
            self.assertIn("OPENAI_API_KEY", text)
            self.assertIn("gpt-image-2.6-sunburst", text)
            self.assertIn("images.generate", text)
            self.assertNotIn("GEMINI_API_KEY", text)
            self.assertNotIn("gemini-nano-banana-3", text)

        oa_prompt_pack = (oa_img_dir / "prompt-pack" / "README.md").read_text(encoding="utf-8")
        oa_runbook = (oa_img_dir / "RUNBOOK.md").read_text(encoding="utf-8")
        self.assertIn("gpt-image-2.6-sunburst", oa_prompt_pack)
        self.assertIn("GPT-Image-2.6", oa_runbook)
        self.assertNotIn("Nano Banana 3", oa_runbook)
        self.assertTrue(harness_cli.test_workshop(str(oa_img_dir)))

        # 3. Verify OpenAI Realtime (gpt-live-1.1) & OpenAI Agents SDK (openai-agents) scaffolding
        rt_dir = harness_cli.init_workshop(
            name="openai-live-lab",
            topic="OpenAI GPT-Live 1.1 실시간 음성 에이전트 실습",
            target_dir=str(self.temp_dir),
            stack_str="python,openai,openai-realtime",
            model_name="gpt-live-1.1",
        )
        self.assertTrue((rt_dir / "workshop" / "01_starter" / "realtime_session.py").exists())
        self.assertTrue((rt_dir / "workshop" / "02_final" / "realtime_session.py").exists())
        self.assertFalse((rt_dir / "workshop" / "01_starter" / "live_session.py").exists())
        self.assertTrue(harness_cli.test_workshop(str(rt_dir)))

        agents_dir = harness_cli.init_workshop(
            name="openai-agents-sdk-lab",
            topic="OpenAI Agents SDK 멀티 에이전트 핸드오프 실습",
            target_dir=str(self.temp_dir),
            stack_str="python,openai,openai-agents",
            model_name="gpt-6.2-sol",
        )
        oa_agent_final = (agents_dir / "workshop" / "02_final" / "openai_agent.py").read_text(encoding="utf-8")
        self.assertIn("handoffs=[specialist_agent]", oa_agent_final)
        self.assertTrue(harness_cli.test_workshop(str(agents_dir)))

        # 4. Verify retired Dec 2026 OpenAI model audit & auto-upgrade
        legacy_file = self.temp_dir / "legacy_openai.py"
        legacy_file.write_text('IMG = "gpt-image-1.5"\nOLD = "gpt-5.6-sol"\n', encoding="utf-8")
        self.assertFalse(harness_cli.audit_models(str(self.temp_dir), fix=False))
        self.assertTrue(harness_cli.audit_models(str(self.temp_dir), fix=True))
        fixed_legacy = legacy_file.read_text(encoding="utf-8")
        self.assertIn("gpt-image-2.6-sunburst", fixed_legacy)
        self.assertIn("gpt-6.2-sol", fixed_legacy)

    def test_24_antigravity_cli_and_sdk_workshop_harness(self):
        """Verify Google Antigravity App/IDE, agy CLI, Rules/Skills, and Python SDK workshop generation."""
        # 1. Natural language routing (KO CLI guide + EN Python SDK & MCP)
        ko_route = harness_cli.parse_natural_prompt("안티그래비티 사용법과 agy CLI 핸즈온 워크숍 자료 만들어줘")
        self.assertEqual(ko_route["lang"], "ko")
        ko_stack = ko_route["stack"].split(",")
        self.assertIn("antigravity", ko_stack)
        self.assertIn("agy-cli", ko_stack)
        self.assertIn("antigravity", ko_route["name"])
        self.assertEqual(ko_route["model"], "gemini-helium")

        en_route = harness_cli.parse_natural_prompt("Build a 90 min Google Antigravity Python SDK and MCP workshop")
        self.assertEqual(en_route["duration"], 90)
        en_stack = en_route["stack"].split(",")
        self.assertIn("antigravity", en_stack)
        self.assertIn("antigravity-sdk", en_stack)
        self.assertIn("mcp", en_stack)
        self.assertIn("antigravity", en_route["name"])

        # 2. Full 9-step natural language generation for Antigravity & agy CLI
        project_dir = harness_cli.generate_from_prompt(
            "안티그래비티 사용법과 agy CLI 워크숍 만들어줘",
            target_dir=str(self.temp_dir),
            live_versions=False,
        )
        for rel in [
            "workshop/01_starter/antigravity_agent.py",
            "workshop/02_final/antigravity_agent.py",
            "workshop/01_starter/main.py",
            "workshop/02_final/main.py",
            "workshop/01_starter/GEMINI.md",
            "workshop/02_final/GEMINI.md",
            "workshop/01_starter/.gemini/skills/workshop-helper/SKILL.md",
            "workshop/02_final/.gemini/skills/workshop-helper/SKILL.md",
            "workshop/03_labs/01_lab_agy_cli_and_rules.md",
            "workshop/03_labs/02_lab_skills_mcp_and_plugins.md",
            "workshop/03_labs/03_lab_antigravity_sdk_automation.md",
        ]:
            self.assertTrue((project_dir / rel).exists(), f"Missing expected file: {rel}")

        setup_md = (project_dir / "SETUP_GUIDE.md").read_text(encoding="utf-8")
        self.assertIn("antigravity.google/cli/install.sh", setup_md)
        self.assertIn("agy --version", setup_md)

        prompt_pack_md = (project_dir / "prompt-pack" / "README.md").read_text(encoding="utf-8")
        for tok in ["/plan", "/compact", "/learn", "agy mcp", "Orchestrator", "/swarm"]:
            self.assertIn(tok, prompt_pack_md)

        faq_md = (project_dir / "docs" / "20-faq.md").read_text(encoding="utf-8")
        eli5_md = (project_dir / "docs" / "eli5-concept-cheat-sheet.md").read_text(encoding="utf-8")
        lab2_md = (project_dir / "workshop" / "03_labs" / "02_lab_skills_mcp_and_plugins.md").read_text(encoding="utf-8")
        for doc_text in (faq_md, eli5_md, lab2_md):
            self.assertIn("Orchestrator", doc_text)
            self.assertIn("/swarm", doc_text)

        runbook_md = (project_dir / "RUNBOOK.md").read_text(encoding="utf-8")
        slides_md = (project_dir / "output" / "slides" / "slides.md").read_text(encoding="utf-8")
        self.assertIn("agy", runbook_md)
        self.assertIn("GEMINI.md", runbook_md)
        self.assertIn("Orchestrator", runbook_md)
        self.assertIn("/swarm", runbook_md)
        self.assertIn("agy", slides_md)
        self.assertIn("Orchestrator", slides_md)
        self.assertIn("/swarm", slides_md)
        self.assertNotIn("\u2014", runbook_md)
        self.assertNotIn("\u2014", slides_md)

        self.assertTrue(harness_cli.doctor_workshop(str(project_dir)))
        self.assertTrue(harness_cli.test_workshop(str(project_dir)))

        # 3. Direct Antigravity Python SDK scaffolding includes google-antigravity dependency
        sdk_dir = harness_cli.init_workshop(
            name="ag-sdk-lab",
            topic="Google Antigravity Python SDK Agent",
            target_dir=str(self.temp_dir),
            stack_str="python,antigravity,antigravity-sdk",
            live_versions=False,
        )
        pyproject = (sdk_dir / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn("google-antigravity>=", pyproject)
        self.assertTrue(harness_cli.test_workshop(str(sdk_dir)))

    def test_25_gemini_helium_routing_and_normalization(self):
        """Verify Gemini Helium (gemini-helium) routing, gemini-4-helium normalization, and Hydrogen retention."""
        ko_route = harness_cli.parse_natural_prompt("Gemini 4 헬륨으로 핸즈온 워크숍 만들어줘")
        self.assertEqual(ko_route["model"], "gemini-helium")
        self.assertEqual(ko_route["lang"], "ko")

        norm_route = harness_cli.parse_natural_prompt("Build a workshop using gemini-4-helium")
        self.assertEqual(norm_route["model"], "gemini-helium")

        hydrogen_route = harness_cli.parse_natural_prompt("Gemini 4 Hydrogen으로 실습 만들어줘")
        self.assertEqual(hydrogen_route["model"], "gemini-4-hydrogen")

        check_dir = self.temp_dir / "helium_audit"
        check_dir.mkdir(parents=True, exist_ok=True)
        bad_file = check_dir / "bad.py"
        bad_file.write_text('MODEL = "gemini-4-helium"\nPREV = "gemini-4-hydrogen"\n', encoding="utf-8")
        self.assertFalse(harness_cli.audit_models(str(check_dir), fix=False))
        self.assertTrue(harness_cli.audit_models(str(check_dir), fix=True))
        fixed_text = bad_file.read_text(encoding="utf-8")
        self.assertIn('MODEL = "gemini-helium"', fixed_text)
        self.assertIn('PREV = "gemini-4-hydrogen"', fixed_text)
        self.assertTrue(harness_cli.audit_models(str(check_dir), fix=False))

        helium_dir = harness_cli.init_workshop(
            name="gemini-helium-lab",
            topic="Gemini 4 헬륨 에이전트 실습",
            target_dir=str(self.temp_dir),
            live_versions=False,
        )
        manifest = json.loads((helium_dir / "workshop.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["models"]["cloud"], "gemini-helium")
        self.assertTrue(harness_cli.test_workshop(str(helium_dir)))

    def test_26_claude_5_6_routing_and_normalization(self):
        """Verify Claude 5.6 (claude-sonnet-5-6 / claude-opus-5-6) routing, dot-notation fixes, and 5.5 retention."""
        ko_sonnet = harness_cli.parse_natural_prompt("클로드 5.6 소넷 5.6 최신 모델로 워크숍 만들어줘")
        self.assertEqual(ko_sonnet["model"], "claude-sonnet-5-6")
        self.assertIn("claude", ko_sonnet["stack"].split(","))
        self.assertEqual(ko_sonnet["lang"], "ko")

        ko_opus = harness_cli.parse_natural_prompt("클로드 오퍼스 5.6으로 멀티 에이전트 실습 만들어줘")
        self.assertEqual(ko_opus["model"], "claude-opus-5-6")

        dot_norm = harness_cli.parse_natural_prompt("Build a workshop with claude-sonnet-5.6")
        self.assertEqual(dot_norm["model"], "claude-sonnet-5-6")

        explicit_55 = harness_cli.parse_natural_prompt("Claude Sonnet 5.5로 실습 만들어줘")
        self.assertEqual(explicit_55["model"], "claude-sonnet-5-5")

        check_dir = self.temp_dir / "claude_56_audit"
        check_dir.mkdir(parents=True, exist_ok=True)
        bad_file = check_dir / "bad.py"
        bad_file.write_text(
            'SONNET = "claude-sonnet-5.6"\nOPUS = "claude-opus-5.6"\nPREV = "claude-sonnet-5-5"\n',
            encoding="utf-8",
        )
        self.assertFalse(harness_cli.audit_models(str(check_dir), fix=False))
        self.assertTrue(harness_cli.audit_models(str(check_dir), fix=True))
        fixed = bad_file.read_text(encoding="utf-8")
        self.assertIn('SONNET = "claude-sonnet-5-6"', fixed)
        self.assertIn('OPUS = "claude-opus-5-6"', fixed)
        self.assertIn('PREV = "claude-sonnet-5-5"', fixed)
        self.assertTrue(harness_cli.audit_models(str(check_dir), fix=False))

        c56_dir = harness_cli.init_workshop(
            name="claude-56-lab",
            topic="클로드 소넷 5.6 에이전트 실습",
            target_dir=str(self.temp_dir),
            stack_str="python,claude",
            live_versions=False,
        )
        pyproject = (c56_dir / "pyproject.toml").read_text(encoding="utf-8")
        manifest = json.loads((c56_dir / "workshop.json").read_text(encoding="utf-8"))
        self.assertIn("anthropic>=2.25.0", pyproject)
        self.assertEqual(manifest["models"]["cloud"], "claude-sonnet-5-6")
        self.assertTrue(harness_cli.test_workshop(str(c56_dir)))

    def test_27_facilitator_readiness_and_live_structured_output_templates(self):
        """Verify metadata sync, dynamic skill installer, agy env checks, dynamic SDK loop versions, and real Lab 2 Structured Output code."""
        import io
        from contextlib import redirect_stdout

        # 1. Version and pyproject metadata consistency
        self.assertEqual(harness_cli.__version__, "2026.12.26")
        pyproject_text = (harness_cli.HARNESS_ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn("24-Skill Suite", pyproject_text)
        self.assertIn('requires-python = ">=3.10"', pyproject_text)

        # 2. scripts/install_skills.sh uses dynamic SKILL.md discovery (no hardcoded 22)
        installer_path = harness_cli.HARNESS_ROOT / "scripts" / "install_skills.sh"
        installer_text = installer_path.read_text(encoding="utf-8")
        self.assertIn('SKILL.md', installer_text)
        self.assertNotIn("22 Workshop Harness", installer_text)
        self.assertEqual(subprocess.run(["bash", "-n", str(installer_path)], capture_output=True).returncode, 0)

        # 3. check_env.sh and check_env.ps1 check for agy CLI
        check_sh = harness_cli.HARNESS_ROOT / "templates" / "script-templates" / "check_env.sh"
        check_ps1 = harness_cli.HARNESS_ROOT / "templates" / "script-templates" / "check_env.ps1"
        self.assertIn("command -v agy", check_sh.read_text(encoding="utf-8"))
        self.assertIn("Get-Command agy", check_ps1.read_text(encoding="utf-8"))
        self.assertEqual(subprocess.run(["bash", "-n", str(check_sh)], capture_output=True).returncode, 0)

        # 4. Scaffold default Python workshops across Gemini and Claude, check audit_persona_loop dynamic SDK versions & real Lab 2 code
        py_dir = harness_cli.init_workshop(
            name="facilitator-so-lab",
            topic="Structured Output Facilitator Readiness Lab",
            target_dir=str(self.temp_dir),
            stack_str="python",
            live_versions=False,
        )
        claude_dir = harness_cli.init_workshop(
            name="facilitator-claude-lab",
            topic="Claude Structured Output Lab",
            target_dir=str(self.temp_dir),
            stack_str="python,claude",
            live_versions=False,
        )
        openai_dir = harness_cli.init_workshop(
            name="facilitator-openai-lab",
            topic="OpenAI Structured Output Lab",
            target_dir=str(self.temp_dir),
            stack_str="python,openai",
            live_versions=False,
        )

        harness_cli.audit_persona_loop("Gemini Lab", str(py_dir))
        gem_report = (py_dir / "docs" / "00-persona-loop-review-report.md").read_text(encoding="utf-8")
        self.assertIn("google-genai >= 3.8.0", gem_report)
        self.assertNotIn("google-genai >= 3.0.0", gem_report)

        harness_cli.audit_persona_loop("Claude Lab", str(claude_dir))
        cl_report = (claude_dir / "docs" / "00-persona-loop-review-report.md").read_text(encoding="utf-8")
        self.assertIn("anthropic >= 2.25.0", cl_report)
        self.assertNotIn("anthropic >= 2.8.0", cl_report)

        harness_cli.audit_persona_loop("OpenAI Lab", str(openai_dir))
        oa_report = (openai_dir / "docs" / "00-persona-loop-review-report.md").read_text(encoding="utf-8")
        self.assertIn("openai >= 3.67.0", oa_report)

        # 5. Generated 02_final/main.py includes real Structured Output SDK calls, gpt-6.2-sol fallback, and runs cleanly offline
        final_main_py = py_dir / "workshop" / "02_final" / "main.py"
        final_code = final_main_py.read_text(encoding="utf-8")
        self.assertIn("response_schema", final_code)
        self.assertIn("messages.parse", final_code)
        self.assertIn("responses.parse", final_code)
        self.assertIn("gpt-6.2-sol", final_code)
        self.assertNotIn("gpt-6.1-sol", final_code)

        run_res = subprocess.run([sys.executable, str(final_main_py)], capture_output=True, text=True)
        self.assertEqual(run_res.returncode, 0, msg=run_res.stderr)
        self.assertIn('"status": "success"', run_res.stdout)

        # 6. doctor_workshop reports [WARN] for placeholders and [PASS] when repo & survey_url are finalized
        buf_warn = io.StringIO()
        with redirect_stdout(buf_warn):
            ok_warn = harness_cli.doctor_workshop(str(py_dir))
        self.assertTrue(ok_warn)
        self.assertIn("[WARN] Stage metadata finalized (repo & survey_url)", buf_warn.getvalue())

        ready_dir = harness_cli.init_workshop(
            name="facilitator-ready-lab",
            topic="Stage Ready Workshop",
            target_dir=str(self.temp_dir),
            stack_str="python",
            repo="gdg-seoul/stage-ready-lab",
            survey_url="https://forms.gle/REAL123",
            live_versions=False,
        )
        buf_pass = io.StringIO()
        with redirect_stdout(buf_pass):
            ok_pass = harness_cli.doctor_workshop(str(ready_dir))
        self.assertTrue(ok_pass)
        self.assertIn("[PASS] Stage metadata finalized (repo & survey_url)", buf_pass.getvalue())

    def test_28_agent_workshop_patterns_claude_sdk_and_react_loop(self):
        """Verify ADK workflow/HITL patterns, OpenAI guardrails/max_turns, Claude Agent SDK track, and pure ReAct loop track."""
        # 1. Google ADK production patterns: SequentialAgent, output_key, before_tool_callback (HITL + Guardrail)
        adk_dir = harness_cli.init_workshop(
            name="adk-patterns-lab",
            topic="ADK SequentialAgent and HITL Workshop",
            target_dir=str(self.temp_dir),
            stack_str="python,adk,mcp",
            live_versions=False,
        )
        adk_agent = (adk_dir / "workshop" / "02_final" / "agent.py").read_text(encoding="utf-8")
        adk_pkg_agent = (adk_dir / "workshop" / "02_final" / "sre_agent" / "agent.py").read_text(encoding="utf-8")
        for text in (adk_agent, adk_pkg_agent):
            self.assertIn("SequentialAgent", text)
            self.assertIn("output_key", text)
            self.assertIn("before_tool_callback", text)
            self.assertIn("hitl_and_guardrail_before_tool_callback", text)
            self.assertIn("PENDING_HUMAN_APPROVAL", text)
        self.assertTrue(harness_cli.test_workshop(str(adk_dir)))

        # 2. OpenAI Agents SDK: @input_guardrail, GuardrailFunctionOutput, max_turns=5, HITL helper
        oa_dir = harness_cli.init_workshop(
            name="openai-patterns-lab",
            topic="OpenAI Agents SDK Guardrails Lab",
            target_dir=str(self.temp_dir),
            stack_str="python,openai,openai-agents",
            live_versions=False,
        )
        oa_code = (oa_dir / "workshop" / "02_final" / "openai_agent.py").read_text(encoding="utf-8")
        self.assertIn("input_guardrail", oa_code)
        self.assertIn("GuardrailFunctionOutput", oa_code)
        self.assertIn("max_turns=5", oa_code)
        self.assertIn("check_hitl_approval", oa_code)
        self.assertTrue(harness_cli.test_workshop(str(oa_dir)))

        # 3. Claude Agent SDK routing & dedicated track
        claude_route = harness_cli.parse_natural_prompt("클로드 5.6으로 멀티 에이전트 워크숍 만들어줘")
        self.assertEqual(claude_route["model"], "claude-sonnet-5-6")
        self.assertIn("claude-agent-sdk", claude_route["stack"].split(","))

        ca_dir = harness_cli.init_workshop(
            name="claude-sdk-agent-lab",
            topic="클로드 5.6 멀티 에이전트 워크숍",
            target_dir=str(self.temp_dir),
            stack_str=claude_route["stack"],
            model_name=claude_route["model"],
            live_versions=False,
        )
        self.assertTrue((ca_dir / "workshop" / "01_starter" / "claude_agent.py").exists())
        ca_final = (ca_dir / "workshop" / "02_final" / "claude_agent.py").read_text(encoding="utf-8")
        self.assertIn("ClaudeAgentOptions", ca_final)
        self.assertIn("query(", ca_final)
        self.assertIn("max_turns", ca_final)
        self.assertIn("evaluate_tool_permission", ca_final)
        self.assertTrue(harness_cli.test_workshop(str(ca_dir)))

        # 4. Framework-free Pure Python ReAct loop routing & dedicated track
        react_route = harness_cli.parse_natural_prompt("AI 에이전트 원리 핸즈온 워크숍 만들어줘")
        self.assertIn("agent-loop", react_route["stack"].split(","))

        ra_dir = harness_cli.init_workshop(
            name="react-loop-lab",
            topic="AI 에이전트 원리 핸즈온 워크숍",
            target_dir=str(self.temp_dir),
            stack_str=react_route["stack"],
            model_name=react_route["model"],
            live_versions=False,
        )
        self.assertTrue((ra_dir / "workshop" / "01_starter" / "react_agent.py").exists())
        ra_final = (ra_dir / "workshop" / "02_final" / "react_agent.py").read_text(encoding="utf-8")
        self.assertIn("run_react_loop", ra_final)
        self.assertIn("max_turns", ra_final)
        self.assertIn("check_input_guardrail", ra_final)
        self.assertIn("submit_booking_request", ra_final)
        self.assertTrue(harness_cli.test_workshop(str(ra_dir)))

        # 5. Template sync & doctor check
        self.assertTrue(harness_cli.doctor_workshop())


if __name__ == "__main__":
    unittest.main()

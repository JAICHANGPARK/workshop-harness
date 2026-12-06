# -*- coding: utf-8 -*-
"""
harness/exporters.py - PDF, Open Codelabs, Google Colab, Presentation Slides & 9-Step Orchestrator
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

from .auditors import audit_compatibility, audit_models, audit_persona_loop, audit_typography, doctor_workshop
from .facilitator import generate_facilitator_kit, render_runbook
from .registry import HARNESS_ROOT, MODEL_REGISTRY, TEMPLATES_DIR, ensure_uv_dependencies
from .router import parse_natural_prompt
from .scaffolder import init_workshop


def _run_python_script(args_list) -> int:
    """Execute a python script using uv's harness project environment if available, otherwise sys.executable."""
    if shutil.which("uv"):
        res = subprocess.run(["uv", "run", "--project", str(HARNESS_ROOT), "python"] + args_list, check=False)
    else:
        res = subprocess.run([sys.executable] + args_list, check=False)
    return res.returncode


def test_workshop(target_dir: str) -> bool:
    target = Path(target_dir).resolve()
    if not target.exists():
        print(f"❌ Error: Target directory '{target}' does not exist.")
        return False
    script = target / "scripts" / "verify_workshop.py"
    if not script.exists():
        script = TEMPLATES_DIR / "script-templates" / "verify_workshop.py"

    print(f"🔍 Running Workshop Integrity Audit on '{target}'...")
    return _run_python_script([str(script), str(target)]) == 0


def build_pdf(target_dir: str) -> bool:
    target = Path(target_dir).resolve()
    if not target.exists():
        print(f"❌ Error: Target directory '{target}' does not exist.")
        return False
    ensure_uv_dependencies()
    docs_dir = target / "docs"
    script = target / "scripts" / "generate_prep_pdf.py"
    output_pdf = target / "output" / "pdf" / f"{target.name}-prep-guide.pdf"
    preview_dir = target / "tmp" / "pdfs"

    if not script.exists():
        print(f"❌ Error: Script '{script}' not found.")
        return False

    print(f"📄 Building PDF for {target.name}...")
    return _run_python_script([str(script), str(docs_dir), str(output_pdf), str(preview_dir)]) == 0


def export_codelab(
    target_dir: str,
    output_dir: str = None,
    push: bool = False,
    codelab_id: str = None,
    profile: str = None,
    base_url: str = None,
    session_file: str = None,
) -> bool:
    target = Path(target_dir).resolve()
    if not target.exists():
        print(f"❌ Error: Target directory '{target}' does not exist.")
        return False
    script = target / "scripts" / "export_open_codelabs.py"
    if not script.exists():
        script = HARNESS_ROOT / "scripts" / "export_open_codelabs.py"

    print(f"📦 Exporting Open Codelabs Bundle for '{target.name}'...")
    cmd = [str(script), "--target", str(target)]
    if output_dir:
        cmd.extend(["--output", str(output_dir)])
    if push:
        cmd.append("--push")
    if codelab_id:
        cmd.extend(["--id", str(codelab_id)])
    if profile:
        cmd.extend(["--profile", str(profile)])
    if base_url:
        cmd.extend(["--base-url", str(base_url)])
    if session_file:
        cmd.extend(["--session-file", str(session_file)])

    return _run_python_script(cmd) == 0


def export_colab(target_dir: str, output_dir: str = None, repo: str = None, test: bool = False) -> bool:
    target = Path(target_dir).resolve()
    if not target.exists():
        print(f"❌ Error: Target directory '{target}' does not exist.")
        return False
    script = target / "scripts" / "export_colab.py"
    if not script.exists():
        script = HARNESS_ROOT / "scripts" / "export_colab.py"

    print(f"📦 Exporting Google Colab Notebooks for '{target.name}'...")
    cmd = [str(script), "--target", str(target)]
    if output_dir:
        cmd.extend(["--output", str(output_dir)])
    if repo:
        cmd.extend(["--repo", str(repo)])
    if test:
        cmd.append("--test")

    return _run_python_script(cmd) == 0


def test_colab(target_dir: str) -> bool:
    target = Path(target_dir).resolve()
    if not target.exists():
        print(f"❌ Error: Target directory '{target}' does not exist.")
        return False
    script = target / "scripts" / "export_colab.py"
    if not script.exists():
        script = HARNESS_ROOT / "scripts" / "export_colab.py"

    print(f"🧪 Testing Google Colab Notebooks via Colab CLI for '{target.name}'...")
    return _run_python_script([str(script), "--target", str(target), "--test"]) == 0


def build_slides(target_dir: str, output_dir: str = None, export_pdf: bool = False) -> bool:
    target = Path(target_dir).resolve()
    if not target.exists():
        print(f"❌ Error: Target directory '{target}' does not exist.")
        return False
    ensure_uv_dependencies()
    script = target / "scripts" / "build_slides.py"
    if not script.exists():
        script = HARNESS_ROOT / "scripts" / "build_slides.py"

    print(f"🎨 Building Presentation Slides for '{target.name}'...")
    cmd = [str(script), "--target", str(target)]
    if output_dir:
        cmd.extend(["--output", str(output_dir)])
    if export_pdf:
        cmd.append("--export-pdf")

    return _run_python_script(cmd) == 0


def generate_all(
    name: str,
    topic: str,
    stack_str: str = None,
    target_dir: str = None,
    model_name: str = None,
    lang: str = None,
    duration_minutes: int = 60,
    facilitator: str = None,
    event_name: str = None,
    repo: str = None,
    survey_url: str = None,
    live_versions: bool = False,
):
    if not stack_str:
        inferred = parse_natural_prompt(topic or name or "")
        inferred_list = inferred["stack"].split(",")
        if any(k in inferred_list for k in ["claude", "openai", "adk", "flutter", "android", "typescript", "go", "java", "kotlin"]):
            stack_str = inferred["stack"]
            if not model_name:
                model_name = inferred["model"]
        else:
            stack_str = "python,ollama,docker"
            if not model_name and inferred["model"] != MODEL_REGISTRY["google-gemini"]["default_workhorse"]:
                model_name = inferred["model"]

    print("=" * 70)
    print(f"⚡ [ONE-CLICK FULL ORCHESTRATOR - uv Powered] Building Workshop: '{name}' ({duration_minutes} min)")
    print("=" * 70)

    ensure_uv_dependencies()

    # 1. Scaffolding Structure
    proj_dir = init_workshop(
        name,
        topic,
        target_dir,
        stack_str,
        model_name,
        lang=lang,
        duration_minutes=duration_minutes,
        facilitator=facilitator,
        event_name=event_name,
        repo=repo,
        survey_url=survey_url,
        live_versions=live_versions,
    )

    # 2. Audit Cross-Architecture Compatibility
    print("\n[Step 2/9] Auditing Cross-Architecture Compatibility...")
    audit_compatibility(stack_str, str(proj_dir))

    # 3. Audit Model, SDK Currency & Typography (No Em Dash)
    print("\n[Step 3/9] Auditing 2026 Frontier Model, SDK Currency & Typography (No Em Dash)...")
    audit_models(str(proj_dir), fix=True)
    audit_typography(str(proj_dir), fix=True)

    # 4. Export Open Codelabs Bundle & Manifest
    print("\n[Step 4/9] Exporting Open Codelabs Interactive Bundle & Manifest...")
    if not export_codelab(str(proj_dir)):
        sys.exit(1)

    # 5. Export Google Colab Notebooks (.ipynb) & Badges
    print("\n[Step 5/9] Exporting Google Colab Interactive Notebooks & Badges...")
    if not export_colab(str(proj_dir)):
        sys.exit(1)

    # 6. Build Presentation Slide Deck (Marp, PPTX & Web HTML)
    print("\n[Step 6/9] Building Presentation Slide Decks (Marp, PPTX & Web HTML)...")
    if not build_slides(str(proj_dir)):
        sys.exit(1)

    # 7. Loop Engineering Multi-Persona Evaluation (after bundles are generated so checks verify real outputs)
    print("\n[Step 7/9] Running Loop Engineering 4-Persona Review...")
    audit_persona_loop(topic, str(proj_dir))

    # 8. Build Publication PDF Handout & Previews (includes finalized 4-persona report)
    print("\n[Step 8/9] Building Publication PDF Handouts & Previews...")
    if not build_pdf(str(proj_dir)):
        sys.exit(1)

    # 9. Final Integrity, Artifact, Link & Smoke Code Execution Gate
    print("\n[Step 9/9] Running Final Workshop Code, Bundle & Link Integrity Verification...")
    if not test_workshop(str(proj_dir)):
        sys.exit(1)

    print("\n" + "=" * 70)
    print(f"🎉 SUCCESS! Complete Workshop Package '{proj_dir.name}' generated in ONE-CLICK via uv!")
    print(f"📁 Path: {proj_dir}")
    print("=" * 70)
    return proj_dir


def generate_from_prompt(
    prompt: str,
    target_dir: str = None,
    init_only: bool = False,
    name_override: str = None,
    stack_override: str = None,
    model_override: str = None,
    lang_override: str = None,
    duration_override: int = None,
    facilitator: str = None,
    event_name: str = None,
    repo: str = None,
    survey_url: str = None,
    live_versions: bool = False,
) -> Path:
    """Zero-config natural language prompt entrypoint: infers name, topic, stack, lang, duration, and 2026 model."""
    parsed = parse_natural_prompt(prompt)
    final_name = name_override or parsed["name"]
    final_topic = parsed["topic"]
    final_stack = stack_override or parsed["stack"]
    final_model = model_override or parsed["model"]
    final_lang = lang_override or parsed["lang"]
    final_duration = int(duration_override) if duration_override else parsed.get("duration", 60)

    print("=" * 70)
    print("🗣️  [NATURAL LANGUAGE PROMPT ROUTER] Resolved Workshop Spec:")
    print(f"   • Prompt   : {prompt}")
    print(f"   • Name     : {final_name}")
    print(f"   • Topic    : {final_topic}")
    print(f"   • Stack    : {final_stack}")
    print(f"   • Model    : {final_model}")
    print(f"   • Lang     : {final_lang}")
    print(f"   • Duration : {final_duration} min")
    print("=" * 70)

    if init_only:
        return init_workshop(
            final_name,
            final_topic,
            target_dir,
            final_stack,
            final_model,
            lang=final_lang,
            duration_minutes=final_duration,
            facilitator=facilitator,
            event_name=event_name,
            repo=repo,
            survey_url=survey_url,
            live_versions=live_versions,
        )
    return generate_all(
        final_name,
        final_topic,
        final_stack,
        target_dir,
        final_model,
        lang=final_lang,
        duration_minutes=final_duration,
        facilitator=facilitator,
        event_name=event_name,
        repo=repo,
        survey_url=survey_url,
        live_versions=live_versions,
    )


def rebuild_workshop(target_dir: str, refresh_facilitator: bool = False) -> bool:
    """Re-sync all exported bundles (Codelabs, Colab, Slides, PDFs, Audit) from workshop.json without touching lab code."""
    target = Path(target_dir).resolve()
    if not target.exists():
        print(f"❌ Error: Target directory '{target}' does not exist.")
        return False
    manifest_path = target / "workshop.json"
    if not manifest_path.exists():
        print(f"❌ Error: '{manifest_path}' not found. Run `init` or `prompt` first.")
        return False

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"❌ Error reading '{manifest_path}': {exc}")
        return False

    name = manifest.get("name") or target.name
    topic = manifest.get("topic") or "Hands-on Workshop"
    lang = (manifest.get("lang") or "en").lower()
    stack = manifest.get("stack") or ["python"]
    stack_str = ",".join(stack)
    duration_minutes = int(manifest.get("duration_minutes") or 60)
    provider_label = manifest.get("provider_label") or "Google GenAI"
    primary_api_key_env = manifest.get("primary_api_key_env") or "GEMINI_API_KEY"
    models_cfg = manifest.get("models") or {}
    default_cloud = models_cfg.get("cloud") or "gemini-4-hydrogen"
    default_flagship = models_cfg.get("flagship") or "gemini-4-carbon"
    default_local = models_cfg.get("local") or "gemma4:e4b"
    default_local_emb = models_cfg.get("local_embedding") or "embeddinggemma-2"
    ev = manifest.get("event") or {}
    facilitator = ev.get("facilitator")
    event_name = ev.get("event_name")
    repo = ev.get("repo")
    survey_url = ev.get("survey_url")

    print("=" * 70)
    print(f"🔄 Rebuilding Workshop Bundles for '{name}' ({duration_minutes}m, lang={lang})")
    print("=" * 70)

    ensure_uv_dependencies()

    if refresh_facilitator:
        print("\n[Step 1/6] Refreshing RUNBOOK.md & docs/facilitator/ from workshop.json...")
        runbook_md = render_runbook(
            name=name,
            topic=topic,
            stack_str=stack_str,
            provider_label=provider_label,
            primary_api_key_env=primary_api_key_env,
            default_cloud_model=default_cloud,
            default_flagship_model=default_flagship,
            default_local_model=default_local,
            default_local_embedding_model=default_local_emb,
            duration_minutes=duration_minutes,
            lang=lang,
            facilitator=facilitator,
            event_name=event_name,
            repo=repo,
            survey_url=survey_url,
        )
        (target / "RUNBOOK.md").write_text(runbook_md, encoding="utf-8")
        generate_facilitator_kit(
            project_dir=target,
            name=name,
            topic=topic,
            stack=stack,
            provider_label=provider_label,
            primary_api_key_env=primary_api_key_env,
            default_cloud_model=default_cloud,
            default_flagship_model=default_flagship,
            default_local_model=default_local,
            duration_minutes=duration_minutes,
            lang=lang,
            facilitator=facilitator,
            event_name=event_name,
            repo=repo,
            survey_url=survey_url,
        )

    print("\n[Step 2/6] Auditing Model Currency & Typography...")
    audit_models(str(target), fix=True)
    audit_typography(str(target), fix=True)

    print("\n[Step 3/6] Re-exporting Open Codelabs & Google Colab...")
    if not export_codelab(str(target)):
        return False
    if not export_colab(str(target), repo=repo):
        return False

    print("\n[Step 4/6] Rebuilding Presentation Slides...")
    if not build_slides(str(target)):
        return False

    print("\n[Step 5/6] Refreshing 4-Persona Audit & Dual PDFs...")
    audit_persona_loop(topic, str(target))
    if not build_pdf(str(target)):
        return False

    print("\n[Step 6/6] Running Integrity Test & Stage-Readiness Doctor...")
    if not test_workshop(str(target)):
        return False
    return doctor_workshop(str(target))

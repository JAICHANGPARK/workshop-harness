#!/usr/bin/env python3
"""
export_open_codelabs.py - Converts a Workshop Harness project into an Open Codelabs bundle & pushes via `oc` CLI.
Synced with workshop.json (event, facilitator, repo, survey_url, duration_minutes) and safe YAML string quoting.
"""

import argparse
import json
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


def sanitize_codelab_markdown(text: str) -> str:
    """Sanitize em-dashes and convert relative local links into inline code references so exported steps have zero broken links."""
    text = sanitize_no_em_dash(text)
    text = re.sub(r"\[([^\]]+)\]\((?!https?://|mailto:|#)([^)]+)\)", r"**\1** (`\2`)", text)
    return text


def _yaml_quote(value: str) -> str:
    """Safely encode a string as a double-quoted YAML 1.2 scalar."""
    return json.dumps(sanitize_no_em_dash(str(value or "")), ensure_ascii=False)


def _extract_json_object(stdout: str):
    """Parse JSON from stdout, tolerating any preamble lines before the final JSON object."""
    text = (stdout or "").strip()
    if not text:
        return {}
    try:
        data = json.loads(text)
        return data if isinstance(data, dict) else {}
    except Exception:
        pass
    decoder = json.JSONDecoder()
    for idx in range(len(text) - 1, -1, -1):
        if text[idx] == "{":
            try:
                obj, _ = decoder.raw_decode(text[idx:])
                if isinstance(obj, dict):
                    return obj
            except Exception:
                continue
    return {}


def _upsert_manifest_id(manifest_text: str, codelab_id: str) -> str:
    """Insert or replace top-level `id:` immediately after `version: 1` in codelab.yaml."""
    id_line = f"id: {_yaml_quote(codelab_id)}"
    if re.search(r"^id:\s*.*$", manifest_text, re.MULTILINE):
        return re.sub(r"^id:\s*.*$", id_line, manifest_text, count=1, flags=re.MULTILINE)
    if re.search(r"^version:\s*1\s*$", manifest_text, re.MULTILINE):
        return re.sub(r"^(version:\s*1\s*)$", rf"\1\n{id_line}", manifest_text, count=1, flags=re.MULTILINE)
    return f"{id_line}\n{manifest_text}"


def export_to_open_codelabs(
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
        print(f"[ERROR] Workshop directory '{target}' does not exist.")
        return False

    out_path = Path(output_dir).resolve() if output_dir else target / "output" / "open-codelabs"
    steps_path = out_path / "steps"
    steps_path.mkdir(parents=True, exist_ok=True)
    manifest_out = out_path / "codelab.yaml"

    # Read workshop metadata from workshop.json first, fallback to README.md
    manifest_path = target / "workshop.json"
    readme_path = target / "README.md"
    title = target.name
    description = f"Hands-on Workshop generated from {target.name}"
    author = "Workshop Facilitator"
    repo = f"YOUR_ORG/{target.name}"
    survey_url = None
    manifest_codelab_id = None

    if manifest_path.exists():
        try:
            m = json.loads(manifest_path.read_text(encoding="utf-8"))
            title = m.get("name") or title
            description = m.get("topic") or description
            ev = m.get("event") or {}
            author = ev.get("facilitator") or author
            repo = ev.get("repo") or repo
            survey_url = ev.get("survey_url")
            oc_cfg = m.get("open_codelabs") or {}
            if isinstance(oc_cfg, dict):
                raw_oc_id = oc_cfg.get("codelab_id")
                if isinstance(raw_oc_id, str) and raw_oc_id.strip():
                    manifest_codelab_id = raw_oc_id.strip()
        except Exception:
            pass
    elif readme_path.exists():
        content = readme_path.read_text(encoding="utf-8")
        title_match = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
        if title_match:
            title = title_match.group(1).strip()
        topic_match = re.search(r"> Topic:\s*(.+)$", content, re.MULTILINE)
        if topic_match:
            description = topic_match.group(1).strip()

    # Resolve codelab_id: explicit --id > workshop.json open_codelabs.codelab_id > existing codelab.yaml id
    existing_yaml_id = None
    if manifest_out.exists():
        try:
            existing_yaml = manifest_out.read_text(encoding="utf-8")
            id_match = re.search(r'^id:\s*"?([^"\n#]+?)"?\s*$', existing_yaml, re.MULTILINE)
            if id_match and id_match.group(1).strip():
                existing_yaml_id = id_match.group(1).strip()
        except Exception:
            pass

    resolved_id = (codelab_id.strip() if isinstance(codelab_id, str) and codelab_id.strip() else None) or manifest_codelab_id or existing_yaml_id

    # Build guide.md from SETUP_GUIDE.md (with legacy gemma4-local-setup-guide.md fallback) or docs
    guide_file = (
        target / "SETUP_GUIDE.md"
        if (target / "SETUP_GUIDE.md").exists()
        else target / "gemma4-local-setup-guide.md"
    )
    guide_content = ""
    if guide_file.exists():
        guide_content = guide_file.read_text(encoding="utf-8")
    else:
        prereq = target / "docs" / "02-prerequisites.md"
        env_doc = target / "docs" / "01-hardware-and-env.md"
        if prereq.exists():
            guide_content += prereq.read_text(encoding="utf-8") + "\n\n"
        if env_doc.exists():
            guide_content += env_doc.read_text(encoding="utf-8")

    if not guide_content:
        guide_content = f"# Preparation Guide for {title}\n\nWelcome to {title}. Please follow facilitator instructions."

    (out_path / "guide.md").write_text(sanitize_codelab_markdown(guide_content), encoding="utf-8")

    # Build steps from workshop/03_labs/01_lab_*.md or workshop/03_labs/README.md
    labs_dir = target / "workshop" / "03_labs"
    labs_file = labs_dir / "README.md"
    steps_meta = []

    lab_step_files = sorted(labs_dir.glob("[0-9][0-9]_lab_*.md")) if labs_dir.exists() else []
    if lab_step_files:
        for step_idx, lf in enumerate(lab_step_files, 1):
            sec = sanitize_codelab_markdown(lf.read_text(encoding="utf-8").strip())
            header_match = re.match(r"^#\s+(.+)$", sec, re.MULTILINE)
            step_title = header_match.group(1).strip() if header_match else lf.stem
            filename = f"step_{step_idx:02d}.md"
            (steps_path / filename).write_text(sec, encoding="utf-8")
            steps_meta.append({"title": step_title, "file": f"steps/{filename}"})
    elif labs_file.exists():
        labs_content = sanitize_codelab_markdown(labs_file.read_text(encoding="utf-8"))
        sections = re.split(r"(?=\n##\s+)", "\n" + labs_content)
        step_idx = 1
        for sec in sections:
            sec = sec.strip()
            if not sec:
                continue
            header_match = re.match(r"^##\s+(.+)$", sec, re.MULTILINE)
            if header_match:
                step_title = header_match.group(1).strip()
                filename = f"step_{step_idx:02d}.md"
                (steps_path / filename).write_text(sec, encoding="utf-8")
                steps_meta.append({"title": step_title, "file": f"steps/{filename}"})
                step_idx += 1

    if not steps_meta:
        step_filename = "step_01.md"
        (steps_path / step_filename).write_text(
            "# Lab 01: Getting Started\n\nOpen `workshop/01_starter` and inspect main code.",
            encoding="utf-8",
        )
        steps_meta.append({"title": "Lab 01: Getting Started", "file": f"steps/{step_filename}"})

    repo_url = f"https://github.com/{repo}"
    colab_url = f"https://colab.research.google.com/github/{repo}/blob/main/output/colab/workshop_starter.ipynb"

    manifest_lines = [
        "version: 1",
    ]
    if resolved_id:
        manifest_lines.append(f"id: {_yaml_quote(resolved_id)}")
    manifest_lines.extend([
        f"title: {_yaml_quote(title)}",
        f"description: {_yaml_quote(description)}",
        f"author: {_yaml_quote(author)}",
        "is_public: true",
        "quiz_enabled: false",
        "require_quiz: false",
        "require_feedback: true",
        "require_submission: false",
        'guide_markdown: "guide.md"',
        "steps:",
    ])
    for s in steps_meta:
        manifest_lines.append(f"  - title: {_yaml_quote(s['title'])}")
        manifest_lines.append(f"    file: {_yaml_quote(s['file'])}")

    manifest_lines.extend([
        "materials:",
        '  - title: "Workshop Repository & Starter Code"',
        '    type: "link"',
        f"    url: {_yaml_quote(repo_url)}",
        '  - title: "Google Colab Starter Notebook"',
        '    type: "link"',
        f"    url: {_yaml_quote(colab_url)}",
    ])
    if survey_url:
        manifest_lines.extend([
            '  - title: "Post-Session Feedback Survey"',
            '    type: "link"',
            f"    url: {_yaml_quote(survey_url)}",
        ])

    manifest_content = sanitize_no_em_dash("\n".join(manifest_lines) + "\n")
    manifest_out.write_text(manifest_content, encoding="utf-8")

    print(f"[OK] Exported Open Codelabs Bundle to: {out_path}")
    print(f"   Manifest: {manifest_out}")
    print(f"   Guide: {out_path / 'guide.md'}")
    print(f"   Steps: {len(steps_meta)} step files created in {steps_path}")

    if push:
        oc_bin = shutil.which("oc")
        if not oc_bin:
            print("[ERROR] `oc` CLI tool not found in PATH.")
            print("Install `oc` CLI via `cargo install --path backend --bin oc` inside open-codelabs repo.")
            return False

        print("[INFO] Pushing manifest bundle to Open Codelabs via `oc codelab push`...")
        cmd = [oc_bin, "--json"]
        if profile:
            cmd.extend(["--profile", profile])
        if base_url:
            cmd.extend(["--base-url", base_url])
        if session_file:
            cmd.extend(["--session-file", session_file])
        cmd.extend(["codelab", "push", "--manifest", str(manifest_out)])
        if resolved_id:
            cmd.extend(["--id", resolved_id])

        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0:
            print(f"[ERROR] `oc codelab push` failed with exit code {res.returncode}")
            if res.stderr and res.stderr.strip():
                print(res.stderr.strip())
            if res.stdout and res.stdout.strip():
                print(res.stdout.strip())
            print("Hint: Run `oc init` or `oc auth login` and verify with `oc connect status`.")
            return False

        data = _extract_json_object(res.stdout)
        pushed_id = data.get("codelab_id")
        operation = data.get("operation") or "pushed"
        if isinstance(pushed_id, str) and pushed_id.strip():
            pushed_id = pushed_id.strip()
            print(f"[OK] Open Codelabs {operation} completed successfully (codelab_id: {pushed_id}).")
            if resolved_id != pushed_id:
                updated_yaml = _upsert_manifest_id(manifest_content, pushed_id)
                manifest_out.write_text(sanitize_no_em_dash(updated_yaml), encoding="utf-8")
            if manifest_path.exists():
                try:
                    m = json.loads(manifest_path.read_text(encoding="utf-8"))
                    oc_cfg = m.setdefault("open_codelabs", {})
                    if isinstance(oc_cfg, dict):
                        oc_cfg["codelab_id"] = pushed_id
                        if profile:
                            oc_cfg["profile"] = profile
                    manifest_path.write_text(
                        json.dumps(m, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8",
                    )
                except Exception:
                    pass
        else:
            print(f"[OK] Open Codelabs {operation} completed successfully.")

    return True


def main():
    parser = argparse.ArgumentParser(description="Export Workshop Harness project to Open Codelabs bundle")
    parser.add_argument("--target", required=True, help="Path to target workshop directory")
    parser.add_argument("--output", default=None, help="Output directory for Open Codelabs bundle")
    parser.add_argument("--push", action="store_true", help="Automatically push bundle via `oc codelab push`")
    parser.add_argument("--id", dest="codelab_id", default=None, help="Existing Open Codelabs codelab ID for idempotent updates")
    parser.add_argument("--profile", default=None, help="Saved `oc` connection profile name")
    parser.add_argument("--base-url", default=None, help="Open Codelabs backend base URL override")
    parser.add_argument("--session-file", default=None, help="`oc` session file path override")

    args = parser.parse_args()
    if not export_to_open_codelabs(
        args.target,
        args.output,
        args.push,
        codelab_id=args.codelab_id,
        profile=args.profile,
        base_url=args.base_url,
        session_file=args.session_file,
    ):
        sys.exit(1)


if __name__ == "__main__":
    main()

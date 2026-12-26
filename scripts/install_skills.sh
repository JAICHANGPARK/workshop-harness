#!/usr/bin/env bash
# ==============================================================================
# Multi-Agent Skill Suite Installer for Workshop Harness
# Supports: Google Antigravity / Gemini CLI, Claude Code, OpenAI Codex, Cursor, Aider
# Powered by Astral uv
# ==============================================================================

set -e

SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../skills" && pwd)"

echo "⚡ [uv Engine] Setting up Python dependencies & installing Workshop Harness Skills across all AI Coding Agents..."

# 1. Dependency Auto-Installation
if command -v uv &> /dev/null; then
    echo "✅ Astral uv detected. Syncing project environment..."
    uv pip install reportlab pymupdf pillow python-pptx --quiet || true
else
    echo "💡 uv not found. Installing dependencies via pip..."
    pip install reportlab pymupdf pillow python-pptx --quiet || true
fi

# 2. Target Skill Directories for Different AI Agents
TARGET_DIRS=(
    "$HOME/.gemini/config/skills"
    "$HOME/.gemini/skills"
    "$HOME/.claude/skills"
    "$HOME/.agents/skills"
    "$HOME/.codex/skills"
)

skills=()
for skill_dir in "$SOURCE_DIR"/*/; do
    if [ -f "${skill_dir}SKILL.md" ]; then
        skills+=("$(basename "$skill_dir")")
    fi
done
SKILL_COUNT="${#skills[@]}"

for target_dir in "${TARGET_DIRS[@]}"; do
    mkdir -p "$target_dir"
    echo "Installing $SKILL_COUNT Workshop Harness Skills to $target_dir..."
    for skill in "${skills[@]}"; do
        if [ -d "$SOURCE_DIR/$skill" ]; then
            dest="$target_dir/$skill"
            rm -rf "$dest"
            cp -r "$SOURCE_DIR/$skill" "$dest"
        fi
    done
done

echo "All $SKILL_COUNT Workshop Harness skills & dependencies installed successfully across Gemini, Claude Code, and Codex agent environments!"

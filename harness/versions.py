# -*- coding: utf-8 -*-
"""
harness/versions.py - Canonical SDK Version Snapshot (December 2026) & Live Registry Resolver
Supports PyPI, npm, pub.dev, Go module proxy, and Maven Central with parallel fetching,
in-memory caching, strict prerelease/downgrade guards, and automatic offline fallback.
"""

import copy
import json
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List, Optional, Tuple

# Verified December 2026 Stable SDK & Framework Snapshot
DEFAULT_SDK_VERSIONS: Dict[str, Dict[str, str]] = {
    "python": {
        "google-genai": "3.8.0",
        "anthropic": "2.25.0",
        "openai": "3.67.0",
        "google-adk": "2.14.0",
        "mcp": "1.20.0",
        "litellm": "1.84.0",
        "claude-agent-sdk": "0.2.204",
        "openai-agents": "0.26.2",
        "pydantic": "2.10.0",
        "requests": "2.32.0",
        "pillow": "11.1.0",
        "google-antigravity": "0.1.0",
    },
    "npm": {
        "@google/genai": "3.6.1",
        "@google/adk": "2.5.0",
        "@anthropic-ai/sdk": "1.25.0",
        "openai": "7.74.0",
        "@openai/agents": "0.23.2",
        "zod": "3.24.0",
        "dotenv": "16.4.7",
        "tsx": "4.19.0",
        "typescript": "5.7.0",
    },
    "pub": {
        "genui": "0.10.0",
        "firebase_ai": "2.0.0",
        "google_generative_ai": "0.4.7",
        "cupertino_icons": "1.0.8",
        "flutter_lints": "5.0.0",
    },
    "go": {
        "go_toolchain": "1.24",
        "google.golang.org/adk/v2": "v2.1.0",
        "google.golang.org/genai": "v1.78.0",
    },
    "maven": {
        "androidx.compose:compose-bom": "2026.11.01",
        "androidx.core:core-ktx": "1.16.0",
        "androidx.lifecycle:lifecycle-runtime-ktx": "2.9.0",
        "androidx.activity:activity-compose": "1.10.1",
        "com.google.genai:google-genai-kotlin": "2.3.0",
        "com.google.adk:google-adk": "1.15.0",
        "com.google.adk:google-adk-kotlin-core": "1.15.0",
        "com.google.genai:google-genai": "2.3.0",
        "org.jetbrains.kotlinx:kotlinx-coroutines-core": "1.10.2",
    },
}

_LIVE_VERSION_CACHE: Dict[Tuple[str, str], str] = {}


def _is_stable_version(ver: str) -> bool:
    """Return True if version string is non-empty and not a prerelease tag."""
    if not ver or not isinstance(ver, str):
        return False
    low = ver.strip().lower()
    if any(tok in low for tok in ["alpha", "beta", "rc", "dev", "preview", "snapshot"]):
        return False
    if re.search(r"(?:\d[ab]\d+|-[ab]\d*$|-\d+\.\w+)", low):
        return False
    return bool(re.search(r"\d+\.\d+", low))


def _parse_version_tuple(ver: str) -> Tuple[int, ...]:
    """Parse numeric components from a version string (e.g. 'v2.14.0' -> (2, 14, 0))."""
    cleaned = re.sub(r"^[vV^~>=<\s]+", "", (ver or "").strip())
    nums = re.findall(r"\d+", cleaned)
    return tuple(int(n) for n in nums) if nums else (0,)


def _http_get_json(url: str, timeout: float = 2.5) -> Optional[dict]:
    """Fetch JSON from URL with short timeout and User-Agent; returns None on any error."""
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "workshop-harness/1.0", "Accept": "application/json"},
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return None
            return json.loads(resp.read().decode("utf-8", errors="ignore"))
    except Exception:
        return None


def _fetch_pypi(pkg: str, timeout: float = 2.5) -> Optional[str]:
    data = _http_get_json(f"https://pypi.org/pypi/{urllib.parse.quote(pkg)}/json", timeout=timeout)
    if isinstance(data, dict):
        return (data.get("info") or {}).get("version")
    return None


def _fetch_npm(pkg: str, timeout: float = 2.5) -> Optional[str]:
    encoded = urllib.parse.quote(pkg, safe="")
    data = _http_get_json(f"https://registry.npmjs.org/{encoded}/latest", timeout=timeout)
    if isinstance(data, dict):
        return data.get("version")
    return None


def _fetch_pub(pkg: str, timeout: float = 2.5) -> Optional[str]:
    data = _http_get_json(f"https://pub.dev/api/packages/{urllib.parse.quote(pkg)}", timeout=timeout)
    if isinstance(data, dict):
        return (data.get("latest") or {}).get("version")
    return None


def _fetch_go(mod: str, timeout: float = 2.5) -> Optional[str]:
    escaped = re.sub(r"([A-Z])", lambda m: "!" + m.group(1).lower(), mod)
    data = _http_get_json(f"https://proxy.golang.org/{escaped}/@latest", timeout=timeout)
    if isinstance(data, dict):
        return data.get("Version")
    return None


def _fetch_maven(coord: str, timeout: float = 2.5) -> Optional[str]:
    if ":" not in coord:
        return None
    group_id, artifact_id = coord.split(":", 1)
    q = urllib.parse.quote(f"g:{group_id} AND a:{artifact_id}")
    data = _http_get_json(f"https://search.maven.org/solrsearch/select?q={q}&rows=1&wt=json", timeout=timeout)
    if isinstance(data, dict):
        docs = (data.get("response") or {}).get("docs") or []
        if docs and isinstance(docs[0], dict):
            return docs[0].get("latestVersion")
    return None


_FETCHERS = {
    "python": _fetch_pypi,
    "npm": _fetch_npm,
    "pub": _fetch_pub,
    "go": _fetch_go,
    "maven": _fetch_maven,
}


def _relevant_packages_for_stack(stack: Optional[List[str]]) -> List[Tuple[str, str]]:
    """Return the minimal list of (ecosystem, package_name) pairs relevant to the given stack."""
    if not stack:
        pairs: List[Tuple[str, str]] = []
        for eco, pkgs in DEFAULT_SDK_VERSIONS.items():
            for pkg in pkgs:
                if eco == "go" and pkg == "go_toolchain":
                    continue
                pairs.append((eco, pkg))
        return pairs

    s = {item.strip().lower() for item in stack if item.strip()}
    pairs = []

    is_flutter = any(k in s for k in ["flutter", "dart", "genui", "a2ui"])
    is_android = any(k in s for k in ["android", "compose", "jetpack"])
    is_ts = any(k in s for k in ["typescript", "ts", "javascript", "js", "node"])
    is_go = any(k in s for k in ["go", "golang"])
    is_java = "java" in s and not is_android
    is_kotlin = any(k in s for k in ["kotlin", "kt"]) and not is_android
    is_polyglot = "polyglot" in s

    if is_flutter:
        for pkg in DEFAULT_SDK_VERSIONS["pub"]:
            pairs.append(("pub", pkg))
    elif is_android:
        for pkg in [
            "androidx.compose:compose-bom",
            "androidx.core:core-ktx",
            "androidx.lifecycle:lifecycle-runtime-ktx",
            "androidx.activity:activity-compose",
            "com.google.genai:google-genai-kotlin",
        ]:
            pairs.append(("maven", pkg))
    elif is_ts and not is_polyglot:
        for pkg in DEFAULT_SDK_VERSIONS["npm"]:
            pairs.append(("npm", pkg))
    elif is_go and not is_polyglot:
        pairs.extend([("go", "google.golang.org/adk/v2"), ("go", "google.golang.org/genai")])
    elif is_java and not is_polyglot:
        pairs.extend([("maven", "com.google.adk:google-adk"), ("maven", "com.google.genai:google-genai")])
    elif is_kotlin and not is_polyglot:
        pairs.extend([
            ("maven", "com.google.adk:google-adk"),
            ("maven", "com.google.adk:google-adk-kotlin-core"),
            ("maven", "org.jetbrains.kotlinx:kotlinx-coroutines-core"),
        ])
    else:
        for pkg in DEFAULT_SDK_VERSIONS["python"]:
            pairs.append(("python", pkg))
        if is_polyglot:
            pairs.extend([
                ("npm", "@google/adk"),
                ("npm", "@google/genai"),
                ("go", "google.golang.org/adk/v2"),
                ("go", "google.golang.org/genai"),
                ("maven", "com.google.adk:google-adk"),
            ])

    return list(dict.fromkeys(pairs))


def resolve_sdk_versions(
    stack: Optional[List[str]] = None,
    live: bool = False,
    timeout: float = 2.5,
) -> dict:
    """Resolve SDK versions using DEFAULT_SDK_VERSIONS and optional parallel live registry lookups."""
    resolved = copy.deepcopy(DEFAULT_SDK_VERSIONS)
    live_updated: Dict[str, str] = {}

    if not live:
        return {"versions": resolved, "source": "snapshot", "live_updated": live_updated}

    targets = _relevant_packages_for_stack(stack)
    to_fetch: List[Tuple[str, str]] = []

    for eco, pkg in targets:
        cache_key = (eco, pkg)
        if cache_key in _LIVE_VERSION_CACHE:
            cached = _LIVE_VERSION_CACHE[cache_key]
            floor = resolved[eco][pkg]
            if _parse_version_tuple(cached) >= _parse_version_tuple(floor):
                resolved[eco][pkg] = cached
                if cached != floor:
                    live_updated[f"{eco}:{pkg}"] = cached
        else:
            to_fetch.append(cache_key)

    if to_fetch:
        def _query(item: Tuple[str, str]) -> Tuple[str, str, Optional[str]]:
            eco_name, pkg_name = item
            fetcher = _FETCHERS.get(eco_name)
            if not fetcher:
                return eco_name, pkg_name, None
            return eco_name, pkg_name, fetcher(pkg_name, timeout=timeout)

        with ThreadPoolExecutor(max_workers=min(8, len(to_fetch))) as pool:
            for eco_name, pkg_name, fetched_ver in pool.map(_query, to_fetch):
                if not fetched_ver or not _is_stable_version(fetched_ver):
                    continue
                floor = resolved[eco_name][pkg_name]
                if eco_name == "go" and floor.startswith("v") and not fetched_ver.startswith("v"):
                    fetched_ver = f"v{fetched_ver}"
                if _parse_version_tuple(fetched_ver) >= _parse_version_tuple(floor):
                    _LIVE_VERSION_CACHE[(eco_name, pkg_name)] = fetched_ver
                    resolved[eco_name][pkg_name] = fetched_ver
                    if fetched_ver != floor:
                        live_updated[f"{eco_name}:{pkg_name}"] = fetched_ver

    source = "live" if live_updated or any((e, p) in _LIVE_VERSION_CACHE for e, p in targets) else "snapshot"
    return {"versions": resolved, "source": source, "live_updated": live_updated}


def print_sdk_versions(stack_str: str = None, live: bool = True) -> dict:
    """Print resolved SDK versions across ecosystems for CLI `check-versions`."""
    stack = [s.strip().lower() for s in stack_str.split(",") if s.strip()] if stack_str else None
    res = resolve_sdk_versions(stack=stack, live=live)
    versions = res["versions"]

    print("=" * 72)
    print(f"📦 Workshop Harness - SDK Version Matrix (Source: {res['source'].upper()})")
    print("=" * 72)
    for eco, pkgs in versions.items():
        if stack is not None:
            relevant = {p for e, p in _relevant_packages_for_stack(stack) if e == eco}
            if not relevant:
                continue
        else:
            relevant = set(pkgs.keys())
        print(f"\n[{eco.upper()}]")
        for pkg, ver in pkgs.items():
            if pkg not in relevant:
                continue
            tag = " (live)" if f"{eco}:{pkg}" in res["live_updated"] else ""
            print(f"  - {pkg:<44}: {ver}{tag}")
    print("\n" + "=" * 72)
    return res

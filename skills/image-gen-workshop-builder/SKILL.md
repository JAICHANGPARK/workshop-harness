---
name: image-gen-workshop-builder
description: Builds hands-on AI image generation and editing workshops using Gemini Nano Banana 3 (gemini-nano-banana-3), Nano Banana 2.1, google-genai >= 3.8.0 Interactions API v1beta, native RGBA alpha transparency, multi-turn editing, and layer decomposition.
---

# Image Generation Workshop Builder Skill

## Purpose
Guides facilitators and AI coding agents in scaffolding end-to-end image generation and conversational editing workshops using **Gemini Nano Banana 3 (`gemini-nano-banana-3`)** on the unified `google-genai >= 3.8.0` Python SDK (`Interactions API v1beta`), with stable fallbacks (`gemini-nano-banana-2.1`, `gemini-3.1-flash-lite-image`, `gpt-image-2.6-sunburst`) and offline `--check` smoke testing.

---

## Verified 2026 Model Lineup & API Patterns

| Model ID | Tier / Role | Primary API | Key Capabilities |
|---|---|---|---|
| **`gemini-nano-banana-3`** | Flagship Image Generation & Editing (Default) | `client.interactions.create` (`v1beta`) | Native RGBA alpha transparency (`background="transparent"`), multi-turn editing (`previous_interaction_id`), pixel-registered Layer Decomposition (`thinking_level="high"`), `1K`/`2K`/`4K`/`8K` |
| **`gemini-nano-banana-2.1`** | Stable Production / High-Efficiency Fallback | `client.interactions.create` / `generate_content` | Fast generation, conversational editing (up to 14 reference images), `1K`/`2K`/`4K` |
| **`gemini-3.1-flash-lite-image`** | Ultra-Low-Latency / High-Volume | `client.models.generate_content` | High-throughput image generation at lowest latency |
| **`gpt-image-2.6-sunburst`** | OpenAI Image Flagship (`OPENAI_API_KEY`) | `client.images.generate` / `client.images.edit` | High-detail PNG, SVG vector, animated GIF, and markup-guided editing (`openai >= 3.67.0`) |
| **`gpt-image-2.6-flare`** | OpenAI Image Fast Iteration | `client.images.generate` / `client.images.edit` | Low-latency SVG/GIF/PNG iteration (supersedes retired `gpt-image-1.5` / `chatgpt-image-latest`) |

### Required Client Configuration (`google-genai >= 3.8.0`, `pillow >= 11.1.0`)
```python
from google import genai

# v1beta and extended timeout are required for Nano Banana 3 advanced image features
client = genai.Client(http_options={"api_version": "v1beta", "timeout": 300_000})
```

---

## 3-Stage Hands-on Lab Architecture (`image_studio.py`)

1. **Lab 01: Environment Setup & Native Alpha Transparency (`build_transparent_request`)**:
   - Configure `client.interactions.create` with `response_format={"type": "image", "background": "transparent", "mime_type": "image/png", "aspect_ratio": "1:1", "image_size": "2K"}`.
   - Run offline smoke check: `python3 workshop/01_starter/image_studio.py --check`.
2. **Lab 02: Multi-Turn Conversational Editing (`build_edit_request`)**:
   - Pass `previous_interaction_id` to iterate on lighting, materials, or style while preserving scene composition.
   - Compare `aspect_ratio` (`1:1`, `16:9`, `9:16`) and `image_size` (`1K`, `2K`, `4K`, `8K`).
3. **Lab 03: Layer Decomposition & Automated Verification (`build_layer_decomposition_request`)**:
   - Set `generation_config={"thinking_level": "high"}` to split a scene into `Layer 0` (clean inpainted background) and pixel-registered transparent RGBA foreground layers (`Layer 1+`).
   - Verify with `python3 workshop/02_final/image_studio.py --check` and `python3 scripts/verify_workshop.py .`.

---

## Workshop Guardrails & Cost Controls

- **Paid-Tier Quota & Offline Fallback**: Nano Banana 3 `v1beta` features require a paid-tier `GEMINI_API_KEY`. Always include an offline stdlib PNG fallback and `--check` mode so attendees without active billing can still complete and verify every lab.
- **Per-Layer Billing**: Layer decomposition bills each output layer as an individual generated image. Keep workshop defaults at `image_size="2K"` and 3-4 layers max.
- **Watermarking**: All generated images embed invisible **SynthID** watermarks and **C2PA Content Credentials**.

---

## References

- **Google Gemini Image Generation Docs**: [https://ai.google.dev/gemini-api/docs/image-generation](https://ai.google.dev/gemini-api/docs/image-generation)
- **Google GenAI Python SDK (`google-genai`)**: [https://pypi.org/project/google-genai/](https://pypi.org/project/google-genai/)
- **Workshop Harness Repository**: [https://github.com/JAICHANGPARK/workshop-harness](https://github.com/JAICHANGPARK/workshop-harness)

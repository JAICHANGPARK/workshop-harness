# Workshop Prerequisites & SDK / API Key Setup Guide

To avoid download delays and configuration errors caused by venue WiFi congestion, **please complete all language, SDK, and API Key setup before the event**.

---

## 1. Google AI Studio & Gemini API Key Setup

Individual developers and workshop attendees can obtain a free Gemini API Key in under one minute via **Google AI Studio**.

### Issuance Steps
1. **Visit Google AI Studio**: Sign in at [https://aistudio.google.com](https://aistudio.google.com)
2. **Create API Key**:
   - Click the **"Get API key"** button in the left sidebar
   - Select **"Create API key"** (link to a new or existing GCP project)
3. **Copy API Key**: Copy the generated key in `AIzaSy...` format.
4. **Set Local Environment Variable**:
   - Create a `.env` file in the workshop project root and save the key:
     ```bash
     GEMINI_API_KEY="AIzaSyYourGeneratedApiKeyHere"
     ```

> **Critical Security Warning**:
> Your API Key is equivalent to a personal password. **Never commit it to a GitHub repository.**
> Verify that `.gitignore` includes `.env` and `*.json` entries.

---

## 1B. Anthropic Claude & OpenAI API Key Setup (Optional Multi-Provider Tracks)

If your workshop track uses **Anthropic Claude** (`claude-fable-5-2`, `claude-opus-5-6`, `claude-sonnet-5-6`, `claude-haiku-5-5`) or **OpenAI** (`gpt-6.3-astra`, `gpt-6.2-sol`, `gpt-6.1-terra`, `gpt-6-luna`), configure the corresponding API key in `.env`:

- **Anthropic Console**: Visit [https://console.anthropic.com](https://console.anthropic.com) > **API Keys** > Create Key:
  ```bash
  ANTHROPIC_API_KEY="YOUR_ANTHROPIC_API_KEY_HERE"
  ```
- **OpenAI Platform**: Visit [https://platform.openai.com/api-keys](https://platform.openai.com/api-keys) > **Create new secret key**:
  ```bash
  OPENAI_API_KEY="YOUR_OPENAI_API_KEY_HERE"
  ```

---

## 2. Google Cloud Platform (GCP) Vertex AI Key Setup

For enterprise or GCP-based workshops, connect via the Vertex AI API.

### GCP Console Setup Steps
1. **Visit Google Cloud Console**: [https://console.cloud.google.com](https://console.cloud.google.com)
2. **Enable Vertex AI API**:
   - Search for `Vertex AI API` and click **[Enable]**
   - Or use Google Cloud SDK terminal:
     ```bash
     gcloud services enable aiplatform.googleapis.com
     ```
3. **Create Service Account & JSON Key**:
   - Navigate to `IAM & Admin` > `Service Accounts`
   - Click **[Create Service Account]** (Role: `Vertex AI User`)
   - In the Keys tab, select **[Add Key] > [JSON]** to download
4. **Set Local Authentication Environment Variable**:
   - **macOS / Linux**:
     ```bash
     export GOOGLE_APPLICATION_CREDENTIALS="/path/to/your-gcp-key.json"
     ```
   - **Windows (PowerShell)**:
     ```powershell
     $env:GOOGLE_APPLICATION_CREDENTIALS="C:\path\to\your-gcp-key.json"
     ```

---

## 3. Development Language & SDK Installation by OS

### Python (3.9+) & `uv` Package Manager
- **macOS**:
  ```bash
  brew install python@3.11
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```
- **Windows (PowerShell)**:
  ```powershell
  winget install Python.Python.3.11
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  ```
  *(Note: Ensure "Add Python to PATH" is checked during installation)*
- **Linux**:
  ```bash
  sudo apt update && sudo apt install -y python3 python3-pip python3-venv
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```

---

### Node.js & npm (v20+)
- **macOS**: `brew install node`
- **Windows**: `winget install OpenJS.NodeJS`
- **Linux**: `curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash - && sudo apt install -y nodejs`

---

### Flutter SDK, GenUI & Flutter Agent Plugins

#### 1. Install Flutter SDK & Dart
- **macOS**: `brew install --cask flutter`
- **Windows**: `winget install Flutter.Flutter`
- **Linux**: `sudo snap install flutter --classic`

#### 2. Install Official Flutter Agent Skills (`flutter/agent-plugins`)
Equip your AI coding assistant with official Flutter/Dart procedural skills and diagnostics:
```bash
# Option A: Universal Skills CLI
npx skills add flutter/agent-plugins --skill '*' --agent universal --yes

# Option B: Discover bundled package skills from dependencies
dart run skills@ get
```

#### 3. Essential GenAI & GenUI Packages
- **Gemini SDK & Generative UI**: `flutter pub add google_generative_ai genui`
- **On-Device LiteRT**: `flutter pub add google_litert`


---

### Android Development & Google `android` CLI

To streamline environment setup, project scaffolding, and headless emulator management, install the official **Google `android` CLI**:

#### 1. Install `android` CLI
- **macOS Apple Silicon (`arm64`)**:
  ```bash
  curl -fsSL https://dl.google.com/android/cli/latest/darwin_arm64/install.sh | bash
  ```
- **macOS Intel (`x86_64`)**:
  ```bash
  curl -fsSL https://dl.google.com/android/cli/latest/darwin_x86_64/install.sh | bash
  ```
- **Linux (`x86_64`)**:
  ```bash
  curl -fsSL https://dl.google.com/android/cli/latest/linux_x86_64/install.sh | bash
  ```
- **Windows (PowerShell)**:
  ```powershell
  curl.exe -fsSL https://dl.google.com/android/cli/latest/windows_x86_64/install.cmd -o "$env:TEMP\i.cmd"; & "$env:TEMP\i.cmd"
  ```

#### 2. Initialize Android Skills
Initialize the Android CLI and install official Android Agent Skills (`edge-to-edge`, `camerax`, `adaptive`, `navigation-3`, `appfunctions`, `testing-setup`):
```bash
android init
android skills add --all
```

#### 3. Verify Android Environment & Emulator
```bash
# Check SDK configuration and connected devices
android info

# List and launch AVD emulator
android emulator list
android emulator start <avd-name>
```

---

### Google Agent Development Kit (ADK) & Google Agents CLI (`google-agents-cli`)

For autonomous agent and multi-agent workshops, install the official ADK SDK for your language track and the Google Agents CLI skill suite:

- **Python (`google-adk` & `google-agents-cli`)**:
  ```bash
  uv add google-adk google-genai pydantic
  uvx google-agents-cli setup
  ```
- **Go (`google.golang.org/adk/v2`)**:
  ```bash
  go get google.golang.org/adk/v2@latest
  ```
- **Java 21+ / Kotlin (`com.google.adk:google-adk`)**:
  Add `com.google.adk:google-adk:0.5.0` (and `com.google.adk:google-adk-kotlin-core:0.5.0` for Kotlin) in Gradle or Maven.
- **TypeScript / Node.js (`@google/adk`)**:
  ```bash
  npm install @google/adk @google/genai zod
  npx skills add google/agents-cli
  ```

---

## Pre-Download Checklist

1. **Download Ollama / LM Studio & pull Gemma 4 + EmbeddingGemma 2 models ahead of time**:
   ```bash
   ollama pull gemma4:e4b
   ollama pull embeddinggemma-2
   ```
   *(For 8GB RAM laptops, pull lightweight `ollama pull gemma4:e2b` and `ollama pull embeddinggemma-2:270m` instead.)*

2. **Sync project dependencies in advance**:
   ```bash
   cd workshop/01_starter
   uv sync
   ```

---

## References

- **Google AI Studio Key Issuance**: [https://aistudio.google.com](https://aistudio.google.com)
- **GCP Vertex AI Setup**: [https://cloud.google.com/vertex-ai/docs](https://cloud.google.com/vertex-ai/docs)
- **Official Android CLI & Skills**: [https://developer.android.com/tools/agents/android-cli](https://developer.android.com/tools/agents/android-cli)
- **Flutter AI Development Guide**: [https://docs.flutter.dev/ai/get-started](https://docs.flutter.dev/ai/get-started)
- **Flutter Package Skills**: [https://docs.flutter.dev/ai/package-skills](https://docs.flutter.dev/ai/package-skills)
- **Flutter Agent Plugins**: [https://github.com/flutter/agent-plugins](https://github.com/flutter/agent-plugins)
- **A2UI Open Protocol**: [https://a2ui.org](https://a2ui.org)



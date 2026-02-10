Here is the official `README.md` for your project. You can copy-paste this directly into the root of your repository.

---

# Code Context CLI (`ctx`)

**Code Context** is a developer utility designed to aggregate your entire software project into a single, LLM-friendly XML format. It handles token counting, file filtering, and clipboard management, making it easy to paste your codebase into tools like ChatGPT, Claude, or Gemini for high-level architecture reviews and debugging.

## 🚀 Features

* **Smart Filtering:** Respects `.gitignore` by default but allows for powerful overrides.
* **Security First:** "Hard Ignore" lists prevent accidental leakage of `.env` files and secrets.
* **Token Awareness:** built-in token counter (using `tiktoken`) warns you if you exceed context windows.
* **Binary Detection:** Automatically skips images, compiled binaries, and massive files.
* **Clipboard Ready:** One command to scan, format, and copy to clipboard.

---

## 📦 Installation

### Option A: Local Development (Editable Install)

Use this if you are developing the tool or want it installed globally on your machine from the source.

1. Clone the repository.
2. Navigate to the root directory.
3. Create a virtual environment (optional but recommended).
4. Install in editable mode:

```bash
pip install -e .

```

### Option B: As a Dependency in Another Project

To use this tool within another team project without copying the code, add it to your `requirements.txt` or `pyproject.toml` as a Git dependency.

**requirements.txt:**

```text
# Replace 'your-username' with your actual GitHub handle
git+https://github.com/your-username/code-context.git@main#egg=code-context

```

Then run:

```bash
pip install -r requirements.txt

```

---

## ⚡ Quick Start

1. **Initialize Configuration:**
Run this in the root of the project you want to scan.
```bash
ctx init

```


*Creates a `config.yaml` with default ignore rules.*
2. **Run & Copy:**
Scans the project and copies the result to your clipboard.
```bash
ctx run --copy

```


3. **Dry Run (Preview):**
See what files *would* be included without generating the full output.
```bash
ctx run --dry-run

```



---

## ⚙️ Configuration (`config.yaml`)

The `config.yaml` file controls exactly what gets sent to the LLM. It uses standard **glob patterns** (wildcards).

### 1. Hard Ignore (Security)

**Priority: Highest.**
Files matching these patterns are **always** ignored. They cannot be whitelisted. Use this for secrets and massive folders.

```yaml
hard_ignore:
  - ".env"
  - "secrets.json"
  - "**/*.pem"       # Block key files in any subdirectory
  - ".git/"          # Always ignore git history

```

### 2. Whitelist (Overrides)

**Priority: High.**
Files matching these patterns are included **even if** they are in `.gitignore` or `default_exclusions`.

```yaml
whitelist:
  - ".github/workflows/*.yml"  # Include CI configs (usually hidden)
  - "dist/build_log.txt"

```

### 3. Default Exclusions (Noise)

**Priority: Low.**
Standard files to ignore to save tokens (e.g., lock files, images).

```yaml
default_exclusions:
  - "*.lock"
  - "node_modules/"
  - "*.png"

```

### 4. Prompt Injections

A list of strings prepended to the final output. Use this to set the "Persona" for the LLM.

```yaml
prompt_injections:
  - "You are a Senior Python Backend Engineer."
  - "Review the code below for potential SQL injection vulnerabilities."

```

---

## 🧠 How It Works (The Logic Funnel)

When you run `ctx run`, every file in your directory goes through a specific decision funnel. A file is **only** included if it passes all checks.

1. **Hard Ignore Check:** Is the file in `hard_ignore`? -> **SKIP**.
2. **Whitelist Check:** Is the file in `whitelist`? -> **KEEP** (Bypass next 2 steps).
3. **GitIgnore Check:** Is the file ignored by git? -> **SKIP**.
4. **Default Exclusion:** Is the file in `default_exclusions`? -> **SKIP**.
5. **Sanity Checks:**
* Is the file larger than `max_file_size_kb` (Default 500KB)? -> **SKIP**.
* Is the file binary (e.g., `.exe`, image)? -> **SKIP**.



**Result:** The remaining valid text files are wrapped in XML tags (`<file path="...">...`) and combined into a single output.

---

## 🛠 Command Line Reference

### `ctx init`

Generates the configuration file.

* `--path <file>`: Custom path for the generated config (default: `config.yaml`).

### `ctx run`

Executes the scan.

| Flag | Description |
| --- | --- |
| `-c, --config <path>` | Path to a specific config file (default: `config.yaml`). |
| `-o, --out <path>` | Override the output filename. |
| `--copy / --no-copy` | Automatically copy the XML result to the clipboard. |
| `--dry-run` | Print the tree structure and token count without writing the file. |
| `--threshold <int>` | Override the token warning limit (e.g., 128000 for GPT-4). |
| `--chunk <text>` | Add an extra instruction to the top of the prompt on the fly. |

**Example:**

```bash
# Run with a custom config, copy to clipboard, and add a quick instruction
ctx run --config ./configs/fast.yaml --copy --chunk "Focus on the auth logic"

```
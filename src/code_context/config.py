import yaml
from pathlib import Path
from typing import Dict, Any

# --- Default Configuration Template ---
# This dictionary serves as both the fallback and the template for 'init'
DEFAULT_CONFIG = {
    "project_root": ".",
    "output_file": "context_out.xml",
    "max_tokens": 100000,
    "max_file_size_kb": 500,  # 500KB limit per file
    "encoding": "utf-8",
    
    # SAFETY: These patterns are ALWAYS ignored, regardless of whitelist
    "hard_ignore": [
        ".env*",
        "*.pem",
        "*.key",
        "id_rsa*",
        "secrets.*",
        "credentials.json",
        ".git/",
        "__pycache__/",
        "*.egg-info/",
    ],

    # NOISE: These are standard ignores that can be overridden
    "default_exclusions": [
        "*.pyc",
        "*.o",
        "*.exe",
        "*.dll",
        "*.so",
        "*.dylib",
        "node_modules/",
        ".venv/",
        "venv/",
        ".idea/",
        ".vscode/",
        "*.lock",
        "package-lock.json",
        "yarn.lock",
        "poetry.lock",
        "*.png",
        "*.jpg",
        "*.jpeg",
        "*.gif",
        "*.ico",
        "*.svg",
        "*.pdf",
        "*.zip",
        "*.tar.gz",
    ],

    # OVERRIDE: Specific files to include even if ignored by gitignore/exclusions
    "whitelist": [],

    # CONTEXT: Optional strings to prepend to the XML output
    "prompt_injections": [
        "You are an expert software architect reviewing a codebase.",
        "Please analyze the following project structure and file contents.",
    ]
}

def load_config(config_path: str = "config.yaml") -> Dict[str, Any]:
    """
    Loads the YAML config file. 
    If file doesn't exist, returns the DEFAULT_CONFIG.
    If file exists, merges it ON TOP of defaults (user overrides).
    """
    path = Path(config_path)
    
    if not path.exists():
        if config_path != "config.yaml":
            raise FileNotFoundError(f"Custom config file not found: {config_path}")
        return DEFAULT_CONFIG.copy()

    try:
        with open(path, "r", encoding="utf-8") as f:
            user_config = yaml.safe_load(f) or {}
            
        # Merge: Start with defaults, update with user values
        final_config = DEFAULT_CONFIG.copy()
        final_config.update(user_config)
        
        # Ensure lists are actually lists (in case of empty YAML fields)
        for list_key in ["hard_ignore", "default_exclusions", "whitelist", "prompt_injections"]:
            if final_config.get(list_key) is None:
                final_config[list_key] = []
                
        return final_config

    except Exception as e:
        print(f"[WARN] Error loading {config_path}: {e}")
        print("[WARN] Falling back to default configuration.")
        return DEFAULT_CONFIG.copy()

def write_default_config(path: str = "config.yaml") -> bool:
    """
    Writes the DEFAULT_CONFIG to a YAML file.
    Returns True if successful, False if file already exists.
    """
    p = Path(path)
    if p.exists():
        return False
        
    try:
        with open(p, "w", encoding="utf-8") as f:
            # Dump with sort_keys=False to preserve the logical grouping of our dict
            yaml.dump(DEFAULT_CONFIG, f, default_flow_style=False, sort_keys=False)
        return True
    except Exception as e:
        print(f"[ERROR] Could not write config file: {e}")
        return False

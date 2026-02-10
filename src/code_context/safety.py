import os
import pathspec
from pathlib import Path
from typing import List, Tuple, Optional

def is_binary_file(file_path: Path) -> bool:
    """
    Checks if a file is binary by looking for null bytes in the first 1kb.
    Returns True if binary, False if text.
    """
    try:
        with open(file_path, 'rb') as f:
            chunk = f.read(1024)
            if b'\0' in chunk:
                return True
            return False
    except (IOError, OSError):
        # If we can't read it, treat it as "unsafe" / binary to be skipped
        return True

def load_gitignore_spec(root_dir: Path) -> Optional[pathspec.PathSpec]:
    """
    Loads the .gitignore file from the project root if it exists.
    Returns a PathSpec object or None.
    """
    gitignore_path = root_dir / ".gitignore"
    if gitignore_path.exists() and gitignore_path.is_file():
        try:
            with open(gitignore_path, 'r', encoding='utf-8') as f:
                return pathspec.PathSpec.from_lines('gitwildmatch', f)
        except Exception as e:
            print(f"[WARN] Could not read .gitignore: {e}")
            return None
    return None

def build_spec_from_list(patterns: List[str]) -> pathspec.PathSpec:
    """
    Helper to convert a list of glob patterns (from config) into a PathSpec.
    """
    return pathspec.PathSpec.from_lines('gitwildmatch', patterns)

def should_ignore(
    rel_path: str,
    hard_ignore_spec: pathspec.PathSpec,
    exclusion_spec: pathspec.PathSpec,
    gitignore_spec: Optional[pathspec.PathSpec],
    whitelist_spec: pathspec.PathSpec
) -> Tuple[bool, str]:
    """
    Decides if a file should be ignored based on a priority hierarchy.
    
    Returns:
        (bool, str): (True if ignored, Reason string)
    
    Priority:
        1. Hard Ignore (Security) - CANNOT be whitelisted
        2. Whitelist (User override)
        3. GitIgnore (Project settings)
        4. Default Exclusions (Config noise filters)
    """
    
    # Normalize to POSIX-style separators for pathspec/gitignore matching
    # Ensures Windows backslashes do not break rule matching
    check_path = rel_path.replace(os.sep, "/")

    # 1. SECURITY CHECK (Highest Priority)
    if hard_ignore_spec.match_file(check_path):
        return True, "Hard Ignore (Security)"

    # 2. WHITELIST CHECK
    if whitelist_spec.match_file(check_path):
        return False, "Whitelisted"

    # 3. GITIGNORE CHECK
    if gitignore_spec and gitignore_spec.match_file(check_path):
        return True, "GitIgnore"

    # 4. CONFIG EXCLUSION CHECK
    if exclusion_spec.match_file(check_path):
        return True, "Config Exclusion"

    return False, ""

import os
import pathspec
import tiktoken
from pathlib import Path
from typing import List, Dict, Any, Tuple

from . import config as cfg
from . import safety

def count_tokens(text: str, model: str = "gpt-4") -> int:
    """
    Returns the number of tokens in a text string.
    """
    try:
        encoding = tiktoken.encoding_for_model(model)
    except KeyError:
        encoding = tiktoken.get_encoding("cl100k_base")
    return len(encoding.encode(text))

def generate_tree(
    root_dir: Path,
    hard_ignore: pathspec.PathSpec,
    exclusions: pathspec.PathSpec,
    gitignore: pathspec.PathSpec,
    whitelist: pathspec.PathSpec
) -> str:
    """
    Generates a visual tree structure of the included files.
    """
    tree_lines = []
    
    # Walk the directory
    for root, dirs, files in os.walk(root_dir):
        # Calculate current level and indentation
        level = root.replace(str(root_dir), '').count(os.sep)
        indent = ' ' * 4 * level
        
        # Filter directories in-place to prevent walking down ignored paths
        # Use explicit loop to ensure directory patterns (ending with os.sep) match
        allowed_dirs = []
        for d in dirs:
            dir_path = os.path.join(root, d)
            rel_path = os.path.relpath(dir_path, root_dir)
            # Append separator so directory-only patterns like "__pycache__/" match
            rel_path_with_slash = rel_path + os.sep
            should_ignore, _ = safety.should_ignore(
                rel_path_with_slash, hard_ignore, exclusions, gitignore, whitelist
            )
            if not should_ignore:
                allowed_dirs.append(d)
        dirs[:] = allowed_dirs

        # Add the directory name to the tree
        subindent = ' ' * 4 * (level)
        tree_lines.append(f"{subindent}{os.path.basename(root)}/")

        # Filter and add files
        for f in files:
            file_path = os.path.join(root, f)
            rel_path = os.path.relpath(file_path, root_dir)
            
            should_skip, _ = safety.should_ignore(
                rel_path, hard_ignore, exclusions, gitignore, whitelist
            )
            
            if not should_skip:
                subindent_file = ' ' * 4 * (level + 1)
                tree_lines.append(f"{subindent_file}{f}")
                
    return "\n".join(tree_lines)

def generate_xml(config: Dict[str, Any], extra_chunks: List[str] = None) -> Tuple[str, int, List[str], str]:
    """
    Main function to generate the XML context.
    Returns: (xml_content, token_count, warning_messages, tree_str)
    """
    root_path = Path(config["project_root"]).resolve()
    warnings = []
    
    # 1. Compile PathSpecs
    hard_ignore_spec = pathspec.PathSpec.from_lines('gitwildmatch', config["hard_ignore"])
    exclusion_spec = pathspec.PathSpec.from_lines('gitwildmatch', config["default_exclusions"])
    whitelist_spec = pathspec.PathSpec.from_lines('gitwildmatch', config["whitelist"])
    gitignore_spec = safety.load_gitignore_spec(root_path)

    # 2. Start building XML
    xml_parts = ["<project_context>"]

    # 3. Add Prompt Injections
    injections = config.get("prompt_injections", [])
    if extra_chunks:
        injections.extend(extra_chunks)
        
    if injections:
        xml_parts.append("  <prompt_injections>")
        for injection in injections:
            xml_parts.append(f"    <injection>{injection}</injection>")
        xml_parts.append("  </prompt_injections>")

    # 4. Generate and Add Tree View
    try:
        tree_str = generate_tree(root_path, hard_ignore_spec, exclusion_spec, gitignore_spec, whitelist_spec)
        xml_parts.append("  <file_structure>")
        xml_parts.append(f"<![CDATA[\n{tree_str}\n]]>")
        xml_parts.append("  </file_structure>")
    except Exception as e:
        warnings.append(f"Failed to generate tree view: {e}")

    # 5. Process Files
    xml_parts.append("  <files>")
    
    for root, dirs, files in os.walk(root_path):
        # Apply directory filtering (same logic as tree generation)
        allowed_dirs = []
        for d in dirs:
            dir_path = os.path.join(root, d)
            rel_path = os.path.relpath(dir_path, root_path)
            rel_path_with_slash = rel_path + os.sep
            should_ignore, _ = safety.should_ignore(
                rel_path_with_slash, hard_ignore_spec, exclusion_spec, gitignore_spec, whitelist_spec
            )
            if not should_ignore:
                allowed_dirs.append(d)
        dirs[:] = allowed_dirs

        for filename in files:
            file_path = Path(root) / filename
            rel_path = os.path.relpath(file_path, root_path)
            
            # Check Ignore Rules
            should_skip, reason = safety.should_ignore(
                rel_path, hard_ignore_spec, exclusion_spec, gitignore_spec, whitelist_spec
            )
            
            if should_skip:
                # Optional: verbose logging could go here
                continue

            # Check File Size
            file_size_kb = file_path.stat().st_size / 1024
            if file_size_kb > config["max_file_size_kb"]:
                warnings.append(f"Skipped {rel_path}: Too large ({file_size_kb:.2f} KB > {config['max_file_size_kb']} KB)")
                continue

            # Check Binary
            if safety.is_binary_file(file_path):
                warnings.append(f"Skipped {rel_path}: Binary content detected")
                continue

            # Read Content
            try:
                with open(file_path, 'r', encoding=config["encoding"]) as f:
                    content = f.read()
                    
                # Append to XML
                xml_parts.append(f'    <file path="{rel_path}">')
                xml_parts.append(f'<![CDATA[\n{content}\n]]>')
                xml_parts.append('    </file>')
                
            except UnicodeDecodeError:
                warnings.append(f"Skipped {rel_path}: Encoding error (not {config['encoding']})")
            except Exception as e:
                warnings.append(f"Skipped {rel_path}: Read error ({str(e)})")

    xml_parts.append("  </files>")
    xml_parts.append("</project_context>")
    
    full_xml = "\n".join(xml_parts)
    total_tokens = count_tokens(full_xml)
    
    return full_xml, total_tokens, warnings, tree_str

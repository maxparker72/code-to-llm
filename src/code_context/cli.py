import sys
import click
import pyperclip
from pathlib import Path
from typing import Optional

from . import config as cfg
from . import core

@click.group()
@click.version_option()
def main():
    """
    Code Context CLI
    
    Aggregate your repository into a single XML context for LLMs.
    """
    pass

@main.command()
@click.option('--path', default='config.yaml', help='Path to generate the config file.')
def init(path):
    """
    Generates a default 'config.yaml' in the current directory.
    """
    if cfg.write_default_config(path):
        click.echo(f"? Generated default configuration at: {path}")
        click.echo("   You can now edit this file to customize ignores and prompt injections.")
    else:
        click.echo(f"??  Configuration file already exists at: {path}")
        click.echo("   Skipping generation to avoid overwriting your settings.")

@main.command()
@click.option('--config', '-c', default='config.yaml', help='Path to configuration file.')
@click.option('--out', '-o', default=None, help='Output XML file path (overrides config).')
@click.option('--copy/--no-copy', default=False, help='Copy the output to clipboard automatically.')
@click.option('--chunk', multiple=True, help='Add extra prompt injections (can use multiple times).')
@click.option('--threshold', type=int, default=None, help='Override token warning threshold.')
@click.option('--dry-run', is_flag=True, help='Scan files without generating output.')
def run(config, out, copy, chunk, threshold, dry_run):
    """
    Scans the project and generates the XML context.
    """
    # 1. Load Configuration
    try:
        conf = cfg.load_config(config)
    except FileNotFoundError as e:
        click.echo(f"? Critical Error: {e}", err=True)
        sys.exit(1)

    # 2. Apply CLI Overrides
    if out:
        conf['output_file'] = out
    if threshold:
        conf['max_tokens'] = threshold

    output_path = Path(conf['output_file'])

    click.echo(f"?? Scanning project root: {conf['project_root']}")

    # 3. Generate Content
    try:
        # We pass the list of chunks (prompt injections) directly
        xml_content, tokens, warnings, tree_str = core.generate_xml(conf, list(chunk))
    except Exception as e:
        click.echo(f"? Critical Error: {e}", err=True)
        sys.exit(1)

    # 4. Display Warnings
    if warnings:
        click.echo("\n??  Warnings encountered:")
        for w in warnings:
            click.echo(f"   - {w}")
        click.echo("")

    # 5. Token Check
    token_limit = conf.get('max_tokens', 100000)
    status = 'PASS' if tokens <= token_limit else 'FAIL'
    click.echo(f"Tokens: {tokens:,} / Limit: {token_limit:,} -> {status}")

    # 6. Dry-run: show tree and stats, don't write or copy
    if dry_run:
        click.echo("\nProject Tree Structure (Preview):")
        click.echo(tree_str)
        click.echo(f"\nEstimated Tokens: {tokens:,}")
        click.echo(f"Token Check: {status}")
        if copy:
            click.echo("? Cannot copy to clipboard in dry-run mode.")
        click.echo("\nDry run active: No output file written.")
        return

    # 7. Write to File
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(xml_content)
        click.echo(f"?? Context saved to: {output_path.absolute()}")
    except IOError as e:
        click.echo(f"? Failed to write output file: {e}", err=True)
        sys.exit(1)

    # 8. Clipboard Handling
    if copy:
        try:
            try:
                size_bytes = len(xml_content.encode('utf-8'))
                if size_bytes > 1_000_000:
                    mb = size_bytes / (1024*1024)
                    click.echo(f"? Output is large ({mb:.2f} MB). Copying might be slow.")
            except Exception:
                pass
            pyperclip.copy(xml_content)
            click.echo("?? Content copied to clipboard!")
        except pyperclip.PyperclipException:
            click.echo("? Copy failed: Clipboard mechanism not found on this system.", err=True)
        except Exception as e:
            click.echo(f"? Copy failed: {e}", err=True)

if __name__ == '__main__':
    main()

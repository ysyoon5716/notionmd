"""CLI interface for NotionMD."""

import sys
from pathlib import Path
import click

from notionmd.parser import MarkdownParser
from notionmd.converter import NotionConverter
from notionmd.notion_api import NotionClient


@click.command()
@click.argument('markdown_file', type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.argument('page_id', type=str)
@click.option('--token', '-t', envvar='NOTION_API_KEY', help='Notion API token (or set NOTION_API_KEY env variable)')
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose output')
def main(markdown_file: Path, page_id: str, token: str, verbose: bool):
    """Upload a markdown file to a Notion page.

    MARKDOWN_FILE: Path to the markdown file to upload
    PAGE_ID: Notion page ID (32-character alphanumeric string)

    Example:
        notionmd test.md 28d9226b7b8d80039a08ee933f33faa7
    """
    # Check if token is available (Click's envvar handles reading from NOTION_API_KEY)
    if not token:
        click.echo("Error: Notion API token not found.", err=True)
        click.echo("Please set NOTION_API_KEY environment variable or use --token option.", err=True)
        click.echo("See: https://www.notion.so/my-integrations", err=True)
        sys.exit(1)

    # Validate page ID format (32 hex characters, may include hyphens)
    cleaned_page_id = page_id.replace('-', '')
    if len(cleaned_page_id) != 32 or not all(c in '0123456789abcdefABCDEF' for c in cleaned_page_id):
        click.echo(f"Error: Invalid Notion page ID format: {page_id}", err=True)
        click.echo("Page ID should be a 32-character hexadecimal string.", err=True)
        sys.exit(1)

    try:
        if verbose:
            click.echo(f"Reading markdown file: {markdown_file}")

        # Parse markdown file
        parser = MarkdownParser()
        markdown_content = markdown_file.read_text(encoding='utf-8')
        parsed_blocks = parser.parse(markdown_content)

        if verbose:
            click.echo(f"Parsed {len(parsed_blocks)} blocks from markdown")

        # Convert to Notion blocks
        converter = NotionConverter()
        notion_blocks = converter.convert_to_notion_blocks(parsed_blocks)

        if verbose:
            click.echo(f"Converted to {len(notion_blocks)} Notion blocks")

        # Append to Notion
        client = NotionClient(token)
        if verbose:
            click.echo(f"Appending to Notion page: {page_id}")

        client.append_page_content(page_id, notion_blocks)

        click.echo(f"✓ Successfully appended {markdown_file.name} to Notion page {page_id}")

    except FileNotFoundError:
        click.echo(f"Error: File not found: {markdown_file}", err=True)
        sys.exit(1)
    except PermissionError:
        click.echo(f"Error: Permission denied reading file: {markdown_file}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()

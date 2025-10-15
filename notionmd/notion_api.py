"""Notion API client for page operations."""

from typing import List, Dict, Any
from notion_client import Client
from notion_client.errors import APIResponseError


class NotionClient:
    """Client for interacting with Notion API."""

    def __init__(self, api_token: str):
        """Initialize Notion client.

        Args:
            api_token: Notion integration API token
        """
        self.client = Client(auth=api_token)

    def append_page_content(self, page_id: str, blocks: List[Dict[str, Any]]):
        """Append new content blocks to a Notion page.

        This will add new blocks to the end of the existing content.

        Args:
            page_id: Notion page ID
            blocks: List of Notion block objects

        Raises:
            APIResponseError: If the API request fails
            ValueError: If page_id or blocks are invalid
        """
        if not page_id:
            raise ValueError("page_id cannot be empty")

        if not blocks:
            raise ValueError("blocks list cannot be empty")

        # Clean page ID (remove hyphens if present)
        page_id = page_id.replace('-', '')

        try:
            # First, verify we have access to the page
            try:
                self.client.pages.retrieve(page_id=page_id)
            except APIResponseError as e:
                if e.code == 'object_not_found':
                    raise ValueError(
                        f"Page not found or not shared with integration: {page_id}\n"
                        "Make sure to share the page with your integration."
                    )
                elif e.code == 'unauthorized':
                    raise ValueError(
                        "Invalid API token or insufficient permissions.\n"
                        "Check your NOTION_API_KEY."
                    )
                raise

            # Append new blocks
            # Notion API has a limit of 100 blocks per request
            batch_size = 100
            for i in range(0, len(blocks), batch_size):
                batch = blocks[i:i + batch_size]
                self.client.blocks.children.append(
                    block_id=page_id,
                    children=batch
                )

        except APIResponseError as e:
            error_msg = f"Notion API error: {e.code}"
            if e.message:
                error_msg += f" - {e.message}"
            raise RuntimeError(error_msg) from e

    def verify_access(self, page_id: str) -> bool:
        """Verify that we have access to a page.

        Args:
            page_id: Notion page ID

        Returns:
            True if we have access, False otherwise
        """
        try:
            page_id = page_id.replace('-', '')
            self.client.pages.retrieve(page_id=page_id)
            return True
        except APIResponseError:
            return False

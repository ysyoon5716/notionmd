"""Converter from parsed markdown to Notion block format."""

from typing import List, Dict, Any


class NotionConverter:
    """Convert parsed markdown blocks to Notion API block format."""

    def convert_to_notion_blocks(self, blocks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Convert parsed markdown blocks to Notion blocks.

        Args:
            blocks: List of parsed markdown blocks

        Returns:
            List of Notion block objects
        """
        notion_blocks = []

        for block in blocks:
            block_type = block.get('type')

            if block_type == 'heading':
                notion_blocks.append(self._create_heading(block))

            elif block_type == 'paragraph':
                notion_blocks.append(self._create_paragraph(block))

            elif block_type == 'bulleted_list':
                for item in block.get('items', []):
                    notion_blocks.append(self._create_bulleted_list_item(item))

            elif block_type == 'numbered_list':
                for item in block.get('items', []):
                    notion_blocks.append(self._create_numbered_list_item(item))

            elif block_type == 'code':
                notion_blocks.append(self._create_code_block(block))

            elif block_type == 'quote':
                notion_blocks.append(self._create_quote(block))

            elif block_type == 'divider':
                notion_blocks.append(self._create_divider())

            elif block_type == 'equation':
                notion_blocks.append(self._create_equation_block(block.get('content', '')))

        return notion_blocks

    def _create_heading(self, block: Dict[str, Any]) -> Dict[str, Any]:
        """Create a Notion heading block.

        Args:
            block: Parsed heading block

        Returns:
            Notion heading block object
        """
        level = block.get('level', 1)
        # Notion supports heading_1, heading_2, heading_3
        if level > 3:
            level = 3

        heading_type = f'heading_{level}'
        rich_text = self._convert_content_to_rich_text(block.get('content', []))

        return {
            'object': 'block',
            'type': heading_type,
            heading_type: {
                'rich_text': rich_text,
                'is_toggleable': False
            }
        }

    def _create_paragraph(self, block: Dict[str, Any]) -> Dict[str, Any]:
        """Create a Notion paragraph block.

        Args:
            block: Parsed paragraph block

        Returns:
            Notion paragraph block object
        """
        rich_text = self._convert_content_to_rich_text(block.get('content', []))

        return {
            'object': 'block',
            'type': 'paragraph',
            'paragraph': {
                'rich_text': rich_text
            }
        }

    def _create_bulleted_list_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """Create a Notion bulleted list item block.

        Args:
            item: Parsed list item

        Returns:
            Notion bulleted list item block object
        """
        rich_text = self._convert_content_to_rich_text(item.get('content', []))

        return {
            'object': 'block',
            'type': 'bulleted_list_item',
            'bulleted_list_item': {
                'rich_text': rich_text
            }
        }

    def _create_numbered_list_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """Create a Notion numbered list item block.

        Args:
            item: Parsed list item

        Returns:
            Notion numbered list item block object
        """
        rich_text = self._convert_content_to_rich_text(item.get('content', []))

        return {
            'object': 'block',
            'type': 'numbered_list_item',
            'numbered_list_item': {
                'rich_text': rich_text
            }
        }

    def _create_code_block(self, block: Dict[str, Any]) -> Dict[str, Any]:
        """Create a Notion code block.

        Args:
            block: Parsed code block

        Returns:
            Notion code block object
        """
        language = block.get('language', 'plain text')
        content = block.get('content', '')

        # Map common language names to Notion's language codes
        language_map = {
            'js': 'javascript',
            'ts': 'typescript',
            'py': 'python',
            'rb': 'ruby',
            'sh': 'shell',
            'bash': 'shell',
            'yml': 'yaml',
        }

        language = language_map.get(language.lower(), language.lower())

        return {
            'object': 'block',
            'type': 'code',
            'code': {
                'rich_text': [{
                    'type': 'text',
                    'text': {'content': content}
                }],
                'language': language
            }
        }

    def _create_quote(self, block: Dict[str, Any]) -> Dict[str, Any]:
        """Create a Notion quote block.

        Args:
            block: Parsed quote block

        Returns:
            Notion quote block object
        """
        rich_text = self._convert_content_to_rich_text(block.get('content', []))

        return {
            'object': 'block',
            'type': 'quote',
            'quote': {
                'rich_text': rich_text
            }
        }

    def _create_divider(self) -> Dict[str, Any]:
        """Create a Notion divider block.

        Returns:
            Notion divider block object
        """
        return {
            'object': 'block',
            'type': 'divider',
            'divider': {}
        }

    def _convert_content_to_rich_text(self, content: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Convert content segments to Notion rich text format.

        Args:
            content: List of content segments (text, equation, etc.)

        Returns:
            List of Notion rich text objects
        """
        rich_text = []

        for segment in content:
            segment_type = segment.get('type')

            if segment_type == 'text':
                text_content = segment.get('content', '')
                if not text_content:
                    continue

                annotations = segment.get('annotations', {})

                rich_text.append({
                    'type': 'text',
                    'text': {
                        'content': text_content
                    },
                    'annotations': {
                        'bold': annotations.get('bold', False),
                        'italic': annotations.get('italic', False),
                        'strikethrough': annotations.get('strikethrough', False),
                        'underline': annotations.get('underline', False),
                        'code': annotations.get('code', False)
                    }
                })

            elif segment_type == 'equation':
                equation_type = segment.get('equation_type', 'inline')
                equation_content = segment.get('content', '')

                # Only handle inline equations in rich text context
                # Block equations should have been extracted as separate blocks by the parser
                if equation_type == 'inline':
                    rich_text.append({
                        'type': 'equation',
                        'equation': {
                            'expression': equation_content
                        }
                    })
                # Block equations should never appear here after parser splitting
                # If they do, skip them (they should be top-level equation blocks)

        return rich_text

    def _create_equation_block(self, equation_content: str) -> Dict[str, Any]:
        """Create a Notion equation block.

        Args:
            equation_content: LaTeX equation content

        Returns:
            Notion equation block object
        """
        return {
            'object': 'block',
            'type': 'equation',
            'equation': {
                'expression': equation_content
            }
        }

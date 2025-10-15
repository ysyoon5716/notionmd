"""Markdown parser with LaTeX equation support."""

import re
from typing import List, Dict, Any
from markdown_it import MarkdownIt
from markdown_it.token import Token


class MarkdownParser:
    """Parse markdown content with special handling for LaTeX equations."""

    def __init__(self):
        self.md = MarkdownIt()

    def parse(self, content: str) -> List[Dict[str, Any]]:
        """Parse markdown content and return structured blocks.

        Args:
            content: Raw markdown content

        Returns:
            List of parsed blocks with type and content information
        """
        # First, preprocess to extract LaTeX equations
        content_with_placeholders, equations = self._extract_equations(content)

        # Parse markdown
        tokens = self.md.parse(content_with_placeholders)

        # Convert tokens to blocks
        blocks = self._tokens_to_blocks(tokens, equations)

        # Split blocks that contain block equations
        blocks = self._split_blocks_by_block_equations(blocks)

        return blocks

    def _extract_equations(self, content: str) -> tuple[str, Dict[str, Dict[str, str]]]:
        """Extract LaTeX equations and replace with placeholders.

        Args:
            content: Raw markdown content

        Returns:
            Tuple of (content with placeholders, dict of equation info)
        """
        equations = {}
        counter = 0

        # Extract block equations ($$...$$) first to avoid conflicts
        def replace_block_equation(match):
            nonlocal counter
            placeholder = f"ΞEQUATION_BLOCK_{counter}Ξ"
            equations[placeholder] = {
                'type': 'block',
                'content': match.group(1).strip()
            }
            counter += 1
            return placeholder

        # Match $$...$$ (block equations)
        # Use DOTALL to match across lines
        content = re.sub(r'\$\$(.*?)\$\$', replace_block_equation, content, flags=re.DOTALL)

        # Extract inline equations ($...$)
        def replace_inline_equation(match):
            nonlocal counter
            placeholder = f"ΞEQUATION_INLINE_{counter}Ξ"
            equations[placeholder] = {
                'type': 'inline',
                'content': match.group(1).strip()
            }
            counter += 1
            return placeholder

        # Match $...$ (inline equations)
        # Avoid matching $$ which would be block equations
        content = re.sub(r'(?<!\$)\$(?!\$)(.*?)(?<!\$)\$(?!\$)', replace_inline_equation, content)

        return content, equations

    def _tokens_to_blocks(self, tokens: List[Token], equations: Dict[str, Dict[str, str]]) -> List[Dict[str, Any]]:
        """Convert markdown-it tokens to block structures.

        Args:
            tokens: List of markdown-it tokens
            equations: Dictionary of equation placeholders

        Returns:
            List of block dictionaries
        """
        blocks = []
        i = 0

        while i < len(tokens):
            token = tokens[i]

            if token.type == 'heading_open':
                # Get heading level
                level = int(token.tag[1])  # h1 -> 1, h2 -> 2, etc.
                # Get content from next token
                if i + 1 < len(tokens) and tokens[i + 1].type == 'inline':
                    content = self._process_inline_content(tokens[i + 1], equations)
                    blocks.append({
                        'type': 'heading',
                        'level': level,
                        'content': content
                    })
                i += 3  # Skip heading_open, inline, heading_close

            elif token.type == 'paragraph_open':
                # Get paragraph content
                if i + 1 < len(tokens) and tokens[i + 1].type == 'inline':
                    content = self._process_inline_content(tokens[i + 1], equations)
                    blocks.append({
                        'type': 'paragraph',
                        'content': content
                    })
                i += 3  # Skip paragraph_open, inline, paragraph_close

            elif token.type == 'bullet_list_open':
                # Process bullet list
                list_items, skip = self._process_list(tokens, i, equations, ordered=False)
                blocks.append({
                    'type': 'bulleted_list',
                    'items': list_items
                })
                i += skip

            elif token.type == 'ordered_list_open':
                # Process ordered list
                list_items, skip = self._process_list(tokens, i, equations, ordered=True)
                blocks.append({
                    'type': 'numbered_list',
                    'items': list_items
                })
                i += skip

            elif token.type == 'code_block' or token.type == 'fence':
                blocks.append({
                    'type': 'code',
                    'language': token.info or 'plain text',
                    'content': token.content
                })
                i += 1

            elif token.type == 'blockquote_open':
                # Process blockquote
                quote_content, skip = self._process_blockquote(tokens, i, equations)
                blocks.append({
                    'type': 'quote',
                    'content': quote_content
                })
                i += skip

            elif token.type == 'hr':
                blocks.append({
                    'type': 'divider'
                })
                i += 1

            else:
                i += 1

        return blocks

    def _process_inline_content(self, token: Token, equations: Dict[str, Dict[str, str]]) -> List[Dict[str, Any]]:
        """Process inline content including text, equations, and formatting.

        Args:
            token: Inline token
            equations: Dictionary of equation placeholders

        Returns:
            List of content segments
        """
        content = []

        if not token.children:
            # Check for equation placeholders
            text = token.content
            segments = self._split_by_equations(text, equations)
            return segments

        # Process children while tracking formatting state
        i = 0
        while i < len(token.children):
            child = token.children[i]

            if child.type == 'text':
                segments = self._split_by_equations(child.content, equations)
                content.extend(segments)
                i += 1

            elif child.type == 'code_inline':
                content.append({
                    'type': 'text',
                    'content': child.content,
                    'annotations': {'code': True}
                })
                i += 1

            elif child.type == 'strong_open':
                # Find matching strong_close and process content in between
                text_content, end_idx = self._extract_formatted_text(token.children, i + 1, 'strong_close')
                if text_content:
                    segments = self._split_by_equations(text_content, equations)
                    # Apply bold annotation to all text segments
                    for seg in segments:
                        if seg.get('type') == 'text':
                            if 'annotations' not in seg:
                                seg['annotations'] = {}
                            seg['annotations']['bold'] = True
                    content.extend(segments)
                i = end_idx + 1

            elif child.type == 'em_open':
                # Find matching em_close and process content in between
                text_content, end_idx = self._extract_formatted_text(token.children, i + 1, 'em_close')
                if text_content:
                    segments = self._split_by_equations(text_content, equations)
                    # Apply italic annotation to all text segments
                    for seg in segments:
                        if seg.get('type') == 'text':
                            if 'annotations' not in seg:
                                seg['annotations'] = {}
                            seg['annotations']['italic'] = True
                    content.extend(segments)
                i = end_idx + 1

            elif child.type == 'link_open':
                # Find matching link_close and process content in between
                text_content, end_idx = self._extract_formatted_text(token.children, i + 1, 'link_close')
                link_url = child.attrGet('href') if hasattr(child, 'attrGet') else ''
                if text_content:
                    segments = self._split_by_equations(text_content, equations)
                    # For links, we'll just treat as regular text for now
                    # (Notion links require different handling)
                    content.extend(segments)
                i = end_idx + 1

            elif child.type in ['strong_close', 'em_close', 'link_close']:
                # These should be handled by their corresponding open tags
                i += 1

            else:
                # For other inline elements, extract text content
                if child.content:
                    segments = self._split_by_equations(child.content, equations)
                    content.extend(segments)
                i += 1

        return content if content else [{'type': 'text', 'content': token.content}]

    def _extract_formatted_text(self, children: List[Token], start_idx: int, close_type: str) -> tuple[str, int]:
        """Extract text content between formatting tags.

        Args:
            children: List of child tokens
            start_idx: Starting index to search from
            close_type: Type of closing tag to look for

        Returns:
            Tuple of (extracted text content, index of closing tag)
        """
        text_parts = []
        i = start_idx

        while i < len(children):
            child = children[i]

            if child.type == close_type:
                return ''.join(text_parts), i

            elif child.type == 'text':
                text_parts.append(child.content)

            elif child.type == 'code_inline':
                # For now, include code content as text
                text_parts.append(child.content)

            # Handle nested formatting by recursively extracting
            elif child.type in ['strong_open', 'em_open']:
                # For nested formatting, we still extract the text
                # but we lose the nested formatting (limitation for now)
                nested_text, end_idx = self._extract_formatted_text(
                    children, i + 1,
                    'strong_close' if child.type == 'strong_open' else 'em_close'
                )
                text_parts.append(nested_text)
                i = end_idx

            i += 1

        # If we didn't find closing tag, return what we have
        return ''.join(text_parts), len(children) - 1

    def _split_by_equations(self, text: str, equations: Dict[str, Dict[str, str]]) -> List[Dict[str, Any]]:
        """Split text by equation placeholders.

        Args:
            text: Text potentially containing equation placeholders
            equations: Dictionary of equation placeholders

        Returns:
            List of text and equation segments
        """
        if not text:
            return []

        segments = []
        remaining = text

        # Process text to find and replace all placeholders
        while remaining:
            # Find the earliest placeholder in remaining text
            earliest_pos = len(remaining)
            earliest_placeholder = None
            earliest_eq_info = None

            for placeholder, eq_info in equations.items():
                pos = remaining.find(placeholder)
                if pos != -1 and pos < earliest_pos:
                    earliest_pos = pos
                    earliest_placeholder = placeholder
                    earliest_eq_info = eq_info

            if earliest_placeholder is None:
                # No more placeholders found, add remaining text
                if remaining:
                    segments.append({
                        'type': 'text',
                        'content': remaining
                    })
                break

            # Add text before placeholder
            if earliest_pos > 0:
                segments.append({
                    'type': 'text',
                    'content': remaining[:earliest_pos]
                })

            # Add equation
            segments.append({
                'type': 'equation',
                'equation_type': earliest_eq_info['type'],
                'content': earliest_eq_info['content']
            })

            # Continue with text after placeholder
            remaining = remaining[earliest_pos + len(earliest_placeholder):]

        return segments if segments else [{'type': 'text', 'content': text}]

    def _process_list(self, tokens: List[Token], start_idx: int,
                     equations: Dict[str, Dict[str, str]], ordered: bool) -> tuple[List[Dict[str, Any]], int]:
        """Process list items.

        Args:
            tokens: List of all tokens
            start_idx: Starting index
            equations: Dictionary of equation placeholders
            ordered: Whether this is an ordered list

        Returns:
            Tuple of (list items, number of tokens to skip)
        """
        items = []
        i = start_idx + 1  # Skip list_open
        close_type = 'ordered_list_close' if ordered else 'bullet_list_close'

        while i < len(tokens) and tokens[i].type != close_type:
            if tokens[i].type == 'list_item_open':
                # Find the inline content
                if i + 2 < len(tokens) and tokens[i + 2].type == 'inline':
                    content = self._process_inline_content(tokens[i + 2], equations)
                    items.append({'content': content})
                # Skip list_item_open, paragraph_open, inline, paragraph_close, list_item_close
                i += 5
            else:
                i += 1

        return items, i - start_idx + 1

    def _process_blockquote(self, tokens: List[Token], start_idx: int,
                           equations: Dict[str, Dict[str, str]]) -> tuple[List[Dict[str, Any]], int]:
        """Process blockquote content.

        Args:
            tokens: List of all tokens
            start_idx: Starting index
            equations: Dictionary of equation placeholders

        Returns:
            Tuple of (quote content, number of tokens to skip)
        """
        content = []
        i = start_idx + 1  # Skip blockquote_open

        while i < len(tokens) and tokens[i].type != 'blockquote_close':
            if tokens[i].type == 'paragraph_open':
                if i + 1 < len(tokens) and tokens[i + 1].type == 'inline':
                    content.extend(self._process_inline_content(tokens[i + 1], equations))
                i += 3
            else:
                i += 1

        return content, i - start_idx + 1

    def _split_blocks_by_block_equations(self, blocks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Split blocks that contain block equations into separate equation blocks.

        Args:
            blocks: List of parsed blocks

        Returns:
            List of blocks with block equations extracted as separate blocks
        """
        result_blocks = []

        for block in blocks:
            block_type = block.get('type')

            # Only split paragraph and heading blocks
            if block_type in ['paragraph', 'heading']:
                content = block.get('content', [])

                # Check if content contains block equations
                has_block_eq = any(
                    seg.get('type') == 'equation' and seg.get('equation_type') == 'block'
                    for seg in content
                )

                if has_block_eq:
                    # Split content by block equations
                    split_blocks = self._split_content_by_block_equations(
                        content, block_type, block.get('level')
                    )
                    result_blocks.extend(split_blocks)
                else:
                    result_blocks.append(block)
            else:
                result_blocks.append(block)

        return result_blocks

    def _split_content_by_block_equations(
        self, content: List[Dict[str, Any]], original_type: str, level: int = None
    ) -> List[Dict[str, Any]]:
        """Split content by block equations.

        Args:
            content: List of content segments
            original_type: Original block type ('paragraph' or 'heading')
            level: Heading level (if original_type is 'heading')

        Returns:
            List of blocks with equations extracted
        """
        result = []
        current_content = []

        for segment in content:
            if segment.get('type') == 'equation' and segment.get('equation_type') == 'block':
                # Add preceding content as paragraph/heading if not empty
                if current_content:
                    new_block = {
                        'type': original_type,
                        'content': current_content
                    }
                    if original_type == 'heading' and level is not None:
                        new_block['level'] = level
                    result.append(new_block)
                    current_content = []

                # Add equation block
                result.append({
                    'type': 'equation',
                    'content': segment.get('content', '')
                })
            else:
                current_content.append(segment)

        # Add remaining content if not empty
        if current_content:
            new_block = {
                'type': original_type,
                'content': current_content
            }
            if original_type == 'heading' and level is not None:
                new_block['level'] = level
            result.append(new_block)

        return result

import re
from typing import Any, Dict, List


class TextChunker:
    """
    Splits source documents into atomic text chunks suitable for GraphRAG-lite.
    Preserves structural integrity, paragraph boundaries, and computes token counts.
    """

    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    @staticmethod
    def estimate_token_count(text: str) -> int:
        """
        Estimates the number of tokens in the given text.
        Combines whitespace word count and char-ratio approximation.
        """
        if not text or not text.strip():
            return 0
        words = text.strip().split()
        return max(1, len(words))

    def chunk_text(
        self,
        text: str,
        chunk_size: int = None,
        chunk_overlap: int = None
    ) -> List[Dict[str, Any]]:
        """
        Splits text into chunks, each annotated with chunk_index, token_count, and text_content.
        """
        size = chunk_size or self.chunk_size
        overlap = chunk_overlap if chunk_overlap is not None else self.chunk_overlap

        if not text or not text.strip():
            return []

        cleaned_text = text.strip()

        # If text is already within chunk_size, return as single chunk
        if len(cleaned_text) <= size:
            return [{
                'chunk_index': 0,
                'text_content': cleaned_text,
                'token_count': self.estimate_token_count(cleaned_text),
            }]

        chunks = []
        start = 0
        chunk_index = 0
        text_len = len(cleaned_text)

        while start < text_len:
            end = start + size

            if end >= text_len:
                chunk_slice = cleaned_text[start:].strip()
                if chunk_slice:
                    chunks.append({
                        'chunk_index': chunk_index,
                        'text_content': chunk_slice,
                        'token_count': self.estimate_token_count(chunk_slice),
                    })
                break

            # Try to break at paragraph boundary or newline near end
            split_pos = cleaned_text.rfind('\n', start + overlap, end)
            if split_pos == -1 or split_pos <= start:
                # Try to break at sentence or space boundary
                split_pos = cleaned_text.rfind('. ', start + overlap, end)
                if split_pos != -1:
                    split_pos += 1  # include period
                else:
                    split_pos = cleaned_text.rfind(' ', start + overlap, end)

            if split_pos == -1 or split_pos <= start:
                split_pos = end

            chunk_slice = cleaned_text[start:split_pos].strip()
            if chunk_slice:
                chunks.append({
                    'chunk_index': chunk_index,
                    'text_content': chunk_slice,
                    'token_count': self.estimate_token_count(chunk_slice),
                })
                chunk_index += 1

            # Advance start with overlap
            start = max(split_pos - overlap, start + 1)

        return chunks

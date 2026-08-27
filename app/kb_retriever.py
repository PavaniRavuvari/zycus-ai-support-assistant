from pathlib import Path
import re


class KnowledgeBase:
    """Loads, chunks, and searches the Markdown knowledge base."""

    def __init__(self, kb_dir: str | Path = "knowledge-base"):
        self.kb_dir = Path(kb_dir)
        self.chunks = self._load_and_chunk_documents()

    def _load_and_chunk_documents(self) -> list[dict]:
        """Load Markdown files and split them into searchable chunks."""

        chunks = []

        for path in self.kb_dir.rglob("*.md"):
            content = path.read_text(encoding="utf-8")

            document_chunks = self._chunk_markdown(
                content=content,
                source=str(path),
                filename=path.name,
            )

            chunks.extend(document_chunks)

        return chunks

    def _chunk_markdown(
        self,
        content: str,
        source: str,
        filename: str,
    ) -> list[dict]:
        """
        Split Markdown into chunks.

        The primary boundary is the horizontal rule '---'.
        Heading information is preserved as metadata.
        """

        sections = re.split(r"\n\s*---\s*\n", content)

        chunks = []

        current_heading = None

        for index, section in enumerate(sections):
            section = section.strip()

            if not section:
                continue

            headings = re.findall(
                r"^#{1,6}\s+(.+)$",
                section,
                flags=re.MULTILINE,
            )

            if headings:
                current_heading = headings[-1].strip()

            chunks.append(
                {
                    "chunk_id": f"{filename}:{index}",
                    "source": source,
                    "filename": filename,
                    "section": current_heading,
                    "content": section,
                }
            )

        return chunks

    def get_chunks(self) -> list[dict]:
        """Return all KB chunks."""
        return self.chunks
    def search(
        self,
        query: str,
        top_k: int = 3,
        product: str | None = None,
    ) -> list[dict]:
        """
        Search KB chunks using a simple relevance score.

        Scoring considers:
        1. Exact phrase matches
        2. Keyword matches
        3. Filename relevance
        4. Section heading relevance
        5. Product relevance
        6. Troubleshooting metadata
        """

        normalized_query = query.lower().strip()
        query_terms = self._tokenize(query)
        normalized_product = (product or "").lower().strip()

        scored_chunks = []

        for chunk in self.chunks:
            content = chunk["content"].lower()
            filename = chunk["filename"].lower()
            source = chunk["source"].lower()
            section = (chunk["section"] or "").lower()

            # Start every chunk with a score of zero
            score = 0

            # ---------------------------------------
            # 1. Exact phrase match
            # ---------------------------------------
            if normalized_query in content:
                score += 10

            # ---------------------------------------
            # 2. Keyword matches
            # ---------------------------------------
            for term in query_terms:
                if term in content:
                    score += 1

            # ---------------------------------------
            # 3. Filename relevance
            # ---------------------------------------
            for term in query_terms:
                if term in filename:
                    score += 3

            # ---------------------------------------
            # 4. Section heading relevance
            # ---------------------------------------
            for term in query_terms:
                if term in section:
                    score += 4

            # ---------------------------------------
            # 5. Product relevance
            # ---------------------------------------
            if normalized_product:
                product_terms = self._tokenize(normalized_product)

                for term in product_terms:
                    if term in filename:
                        score += 12

                    if term in content:
                        score += 4

            # ---------------------------------------
            # 6. Troubleshooting boost
            # ---------------------------------------
            error_like_query = (
                "err_" in normalized_query
                or "error" in normalized_query
                or "timeout" in normalized_query
                or "403" in normalized_query
                or "401" in normalized_query
            )

            if error_like_query and "troubleshooting" in source:
                score += 5

            # ---------------------------------------
            # Keep only relevant chunks
            # ---------------------------------------
            if score > 0:
                scored_chunks.append(
                    {
                        **chunk,
                        "score": score,
                    }
                )

        # ---------------------------------------
        # Rank highest score first
        # ---------------------------------------
        scored_chunks.sort(
            key=lambda item: item["score"],
            reverse=True,
        )

        # ---------------------------------------
        # Return diverse sources
        # Avoid returning multiple chunks
        # from the same document.
        # ---------------------------------------
        selected_chunks = []
        seen_sources = set()

        for chunk in scored_chunks:
            source = chunk["source"]

            if source in seen_sources:
                continue

            selected_chunks.append(chunk)
            seen_sources.add(source)

            if len(selected_chunks) >= top_k:
                break

        return selected_chunks
    @staticmethod
    def _tokenize(text: str) -> set[str]:
        """Convert text into normalized keyword tokens."""

        words = re.findall(
            r"\b[a-zA-Z0-9_]+\b",
            text.lower(),
        )

        return {
            word
            for word in words
            if len(word) >= 3
        }

    
"""Keyless AI provider: extractive answers from retrieved context.

Not pretending to be an LLM — it returns the most relevant retrieved passages
verbatim, clearly labeled. This keeps the full RAG plumbing (retrieve →
assemble context → answer) testable end-to-end without spending a token.
"""
from app.services.ai.provider import AIProvider


class MockProvider(AIProvider):
    name = "mock"

    def answer(self, question: str, context_chunks: list[str]) -> str:
        if not context_chunks:
            return (
                "No relevant sheets found for that question. "
                "(Mock AI provider — set ANTHROPIC_API_KEY for real answers.)"
            )
        excerpts = "\n---\n".join(chunk[:400] for chunk in context_chunks[:3])
        return (
            f"[Mock AI provider — set ANTHROPIC_API_KEY for synthesized answers]\n"
            f"Most relevant passages for: \"{question}\"\n\n{excerpts}"
        )

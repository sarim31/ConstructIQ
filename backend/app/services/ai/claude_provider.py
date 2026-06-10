"""Real AI provider backed by the Claude API. Activates when ANTHROPIC_API_KEY is set."""
import anthropic

from app.services.ai.provider import AIProvider

SYSTEM = (
    "You are ConstructIQ, an assistant for construction project managers. "
    "Answer questions using ONLY the provided drawing-sheet excerpts. "
    "Cite sheet numbers when you reference them. If the excerpts don't "
    "contain the answer, say so plainly."
)


class ClaudeProvider(AIProvider):
    name = "claude"

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-6"):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    def answer(self, question: str, context_chunks: list[str]) -> str:
        context = "\n\n=== SHEET EXCERPT ===\n".join(context_chunks[:8])
        msg = self.client.messages.create(
            model=self.model,
            max_tokens=1024,
            system=SYSTEM,
            messages=[
                {
                    "role": "user",
                    "content": f"Drawing excerpts:\n{context}\n\nQuestion: {question}",
                }
            ],
        )
        return msg.content[0].text


from .tokenizer import TokenCounter


class ExtractiveCompressor:
    """
    Conservative extractive compressor.

    Keeps recent messages verbatim and creates a token-bounded
    extractive summary of older messages.

    Original messages remain in SQLite.
    """

    def __init__(
        self,
        counter: TokenCounter,
        max_summary_tokens: int = 1000,
        max_excerpt_tokens: int = 120,
    ):
        self.counter = counter
        self.max_summary_tokens = max_summary_tokens
        self.max_excerpt_tokens = max_excerpt_tokens

        if max_summary_tokens < 1:
            raise ValueError("max_summary_tokens must be positive")

        if max_excerpt_tokens < 1:
            raise ValueError("max_excerpt_tokens must be positive")

    def compress(
        self,
        messages: list[dict[str, str]],
        keep_recent: int = 6,
    ):
        if keep_recent < 0:
            raise ValueError("keep_recent cannot be negative")

        if len(messages) <= keep_recent:
            return messages, False

        if keep_recent == 0:
            old, recent = messages, []
        else:
            old = messages[:-keep_recent]
            recent = messages[-keep_recent:]

        header = (
            "Conversation notes "
            "(compressed; original archive is retained):"
        )

        lines = [header]

        for msg in old:
            content = " ".join(
                msg.get("content", "").split()
            )

            if not content:
                continue

            role = msg.get("role", "unknown")
            prefix = f"- {role}: "

            current_summary = "\n".join(lines)
            remaining = (
                self.max_summary_tokens
                - self.counter.count_text(current_summary)
            )

            prefix_tokens = self.counter.count_text(prefix)

            available = min(
                self.max_excerpt_tokens,
                remaining - prefix_tokens - 1,
            )

            if available <= 0:
                break

            excerpt = self.counter.truncate_text(
                content,
                available,
            )

            if not excerpt:
                continue

            candidate = "\n".join(
                lines + [prefix + excerpt]
            )

            if self.counter.count_text(candidate) > self.max_summary_tokens:
                continue

            lines.append(prefix + excerpt)

        summary = {
            "role": "system",
            "content": "\n".join(lines),
        }

        return [summary, *recent], True

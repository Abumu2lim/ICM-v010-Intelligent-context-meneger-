import json


class TokenCounter:
    """
    Best-effort token counter.
    Exact counts require the target model tokenizer/template.
    """

    def __init__(self):
        try:
            import tiktoken
            self.encoder = tiktoken.get_encoding("o200k_base")
        except Exception:
            self.encoder = None

    def count_text(self, text: str) -> int:
        if not text:
            return 0

        if self.encoder is not None:
            return len(self.encoder.encode(text))

        return max(1, (len(text) + 2) // 3)

    def count_messages(self, messages: list[dict[str, str]]) -> int:
        return sum(
            self.count_text(m.get("content", "")) + 8
            for m in messages
        )

    def count_object(self, value) -> int:
        return self.count_text(
            json.dumps(value, ensure_ascii=False)
        )

    def truncate_text(
        self,
        text: str,
        max_tokens: int,
        suffix: str = ""
    ) -> str:
        """
        Truncate text to a maximum token budget.
        Best-effort when using fallback estimation.
        """

        if max_tokens <= 0 or not text:
            return ""

        if self.count_text(text) <= max_tokens:
            return text

        if self.encoder is not None:
            tokens = self.encoder.encode(text)

            if suffix:
                suffix_tokens = self.encoder.encode(suffix)
                available = max_tokens - len(suffix_tokens)

                if available <= 0:
                    return ""

                result = self.encoder.decode(tokens[:available])

                if self.count_text(result + suffix) <= max_tokens:
                    return result + suffix

            return self.encoder.decode(tokens[:max_tokens])

        # Fallback: binary search by character count.
        left, right = 0, len(text)
        best = ""

        while left <= right:
            mid = (left + right) // 2
            candidate = text[:mid]

            if self.count_text(candidate) <= max_tokens:
                best = candidate
                left = mid + 1
            else:
                right = mid - 1

        return best

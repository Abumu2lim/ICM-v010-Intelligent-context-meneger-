
from .models import ContextResult
from .tokenizer import TokenCounter


class ContextBuilder:
    def __init__(self, counter: TokenCounter, memory, compressor):
        self.counter = counter
        self.memory = memory
        self.compressor = compressor

    def build(
        self,
        query,
        messages,
        token_budget,
        memory_limit=6,
        keep_recent=6,
    ):
        if token_budget <= 0:
            raise ValueError("token_budget must be positive")

        if keep_recent < 1:
            raise ValueError("keep_recent must be at least 1")

        warnings = []
        retrieved = self.memory.search(query, limit=memory_limit)

        memory_text = ""
        if retrieved:
            memory_text = "Relevant long-term memory:\n" + "\n".join(
                f"- [{m.category}] {m.content}" for m in retrieved
            )

        # Reserve at most 25% of the budget for retrieved memory.
        memory_budget = min(2048, token_budget // 4)
        memory_text = self.counter.truncate_text(
            memory_text, memory_budget
        )

        working = [dict(message) for message in messages]
        compression_applied = False

        def assemble():
            memory_message = (
                [{"role": "system", "content": memory_text}]
                if memory_text else []
            )
            return memory_message + working

        final_messages = assemble()
        estimated = self.counter.count_messages(final_messages)

        # First attempt: compress old conversation history.
        if estimated > token_budget and working:
            working, compression_applied = self.compressor.compress(
                working,
                keep_recent=keep_recent,
                max_summary_tokens=min(1024, token_budget // 5),
            )
            final_messages = assemble()
            estimated = self.counter.count_messages(final_messages)

        # Second attempt: progressively reduce retrieved memory.
        while estimated > token_budget and memory_text:
            current_memory_tokens = self.counter.count_text(memory_text)

            if current_memory_tokens <= 1:
                memory_text = ""
            else:
                memory_text = self.counter.truncate_text(
                    memory_text,
                    current_memory_tokens // 2,
                )

            final_messages = assemble()
            estimated = self.counter.count_messages(final_messages)

        # Third attempt: remove oldest non-system messages.
        while estimated > token_budget:
            removable = next(
                (
                    i for i, message in enumerate(working[:-1])
                    if message.get("role") != "system"
                ),
                None,
            )

            if removable is None:
                break

            working.pop(removable)
            final_messages = assemble()
            estimated = self.counter.count_messages(final_messages)

        # Last resort: truncate the newest non-system message.
        if estimated > token_budget and working:
            newest_index = len(working) - 1
            newest = working[newest_index]

            if newest.get("role") != "system":
                other_messages = [
                    message
                    for i, message in enumerate(final_messages)
                    if not (
                        i == len(final_messages) - 1
                        and message is newest
                    )
                ]

                available = (
                    token_budget
                    - self.counter.count_messages(other_messages)
                    - 8
                )

                if available > 0:
                    newest["content"] = self.counter.truncate_text(
                        str(newest.get("content", "")),
                        available,
                    )

                final_messages = assemble()
                estimated = self.counter.count_messages(final_messages)

        if estimated > token_budget:
            warnings.append(
                "Context remains above budget. System messages alone "
                "may exceed the available token budget."
            )

        included_memory_ids = (
            [record.id for record in retrieved]
            if memory_text else []
        )

        return ContextResult(
            messages=final_messages,
            text="\n".join(
                str(message.get("content", ""))
                for message in final_messages
            ),
            estimated_tokens=estimated,
            memory_ids=included_memory_ids,
            compression_applied=compression_applied,
            warnings=warnings,
        )


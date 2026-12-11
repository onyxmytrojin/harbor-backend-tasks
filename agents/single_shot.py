"""One model call, no tools, no feedback: the model sees the instruction and the file, and returns the new file.

A reply that is cut off or has no code block raises, so it is counted as a failed run of the harness
and not as a score of 0 for the model.
"""
import json
import re
import tempfile
from pathlib import Path

import litellm
from harbor.agents.base import BaseAgent

PROMPT = """{instruction}

The current contents of {path}:

```python
{code}
```

Reply with the complete new contents of {path} in a single ```python code block."""


class SingleShot(BaseAgent):
    @staticmethod
    def name() -> str:
        return "single-shot"

    def version(self) -> str:
        return "1"

    async def setup(self, environment) -> None:
        pass

    async def run(self, instruction, environment, context) -> None:
        path = re.search(r"Only `(/app/\w+\.py)` is graded", instruction).group(1)
        code = (await environment.exec(f"cat {path}")).stdout
        reply = await litellm.acompletion(
            model=self.model_name,
            messages=[{"role": "user", "content": PROMPT.format(instruction=instruction, path=path, code=code)}],
            max_tokens=6000,
            num_retries=6,
        )
        choice = reply.choices[0]
        usage = reply.usage
        context.n_input_tokens, context.n_output_tokens = usage.prompt_tokens, usage.completion_tokens
        (self.logs_dir / "reply.json").write_text(
            json.dumps({"finish_reason": choice.finish_reason, "content": choice.message.content}), encoding="utf-8"
        )
        blocks = re.findall(r"```(?:python)?\n(.*?)```", choice.message.content or "", re.S)
        if choice.finish_reason != "stop" or not blocks:
            raise RuntimeError(f"unusable reply: finish_reason={choice.finish_reason}, code blocks={len(blocks)}")
        with tempfile.TemporaryDirectory() as folder:
            new_file = Path(folder) / "submission.py"
            new_file.write_text(max(blocks, key=len), encoding="utf-8", newline="\n")
            await environment.upload_file(new_file, path)

import json
import re
import uuid

from openai import BadRequestError, OpenAI

from core.llm_types import LLMMessage, MessageParam, TextBlock, ToolUseBlock


class Groq:
    def __init__(self, model: str, api_key: str):
        self.client = OpenAI(
            api_key=api_key,
            base_url="https://api.groq.com/openai/v1",
        )
        self.model = model

    def add_user_message(self, messages: list, message):
        user_message = {
            "role": "user",
            "content": message.content
            if isinstance(message, LLMMessage)
            else message,
        }
        messages.append(user_message)

    def add_assistant_message(self, messages: list, message: LLMMessage):
        messages.append({"role": "assistant", "content": message.content})

    def text_from_message(self, message: LLMMessage) -> str:
        return "\n".join(
            block.text for block in message.content if block.type == "text"
        )

    def _build_tools(self, tools: list[dict] | None) -> list[dict] | None:
        if not tools:
            return None

        return [
            {
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool.get("description") or "",
                    "parameters": tool.get("input_schema") or {"type": "object"},
                },
            }
            for tool in tools
        ]

    def _to_openai_messages(
        self, messages: list[MessageParam]
    ) -> list[dict]:
        openai_messages: list[dict] = []

        for message in messages:
            role = message["role"]
            content = message["content"]

            if role == "user":
                if isinstance(content, str):
                    openai_messages.append({"role": "user", "content": content})
                    continue

                for block in content:
                    if not isinstance(block, dict):
                        continue
                    if block.get("type") != "tool_result":
                        continue

                    openai_messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": block.get("tool_use_id", ""),
                            "content": block.get("content", ""),
                        }
                    )
                continue

            if role == "assistant":
                text_parts: list[str] = []
                tool_calls: list[dict] = []

                for block in content:
                    if isinstance(block, TextBlock):
                        if block.type == "text" and block.text:
                            text_parts.append(block.text)
                        elif block.type == "tool_use":
                            tool_calls.append(
                                {
                                    "id": block.id,
                                    "type": "function",
                                    "function": {
                                        "name": block.name,
                                        "arguments": json.dumps(block.input),
                                    },
                                }
                            )
                    elif isinstance(block, dict):
                        if block.get("type") == "text":
                            text_parts.append(block.get("text", ""))
                        elif block.get("type") == "tool_use":
                            tool_calls.append(
                                {
                                    "id": block["id"],
                                    "type": "function",
                                    "function": {
                                        "name": block["name"],
                                        "arguments": json.dumps(
                                            block.get("input", {})
                                        ),
                                    },
                                }
                            )

                assistant_message: dict = {"role": "assistant"}
                if text_parts:
                    assistant_message["content"] = "\n".join(text_parts)
                else:
                    assistant_message["content"] = None

                if tool_calls:
                    assistant_message["tool_calls"] = tool_calls

                openai_messages.append(assistant_message)

        return openai_messages

    def _to_llm_message(self, response) -> LLMMessage:
        choice = response.choices[0]
        message = choice.message
        blocks: list[TextBlock | ToolUseBlock] = []

        if message.content:
            blocks.append(TextBlock(text=message.content))

        if message.tool_calls:
            for tool_call in message.tool_calls:
                args = tool_call.function.arguments
                blocks.append(
                    ToolUseBlock(
                        id=tool_call.id or f"call_{uuid.uuid4().hex[:12]}",
                        name=tool_call.function.name,
                        input=json.loads(args) if isinstance(args, str) else args,
                    )
                )

        stop_reason = (
            "tool_use"
            if choice.finish_reason == "tool_calls" or message.tool_calls
            else "end_turn"
        )
        return LLMMessage(content=blocks, stop_reason=stop_reason)

    def _recover_failed_tool_call(self, error: BadRequestError) -> LLMMessage | None:
        body = getattr(error, "body", None)
        if not isinstance(body, dict):
            return None

        err = body.get("error", {})
        if err.get("code") != "tool_use_failed":
            return None

        failed = err.get("failed_generation", "")
        match = re.search(
            r"<function=(\w+)\s*(\{.*?\})\s*</function>",
            failed,
            re.DOTALL,
        )
        if not match:
            return None

        return LLMMessage(
            content=[
                ToolUseBlock(
                    id=f"call_{uuid.uuid4().hex[:12]}",
                    name=match.group(1),
                    input=json.loads(match.group(2)),
                )
            ],
            stop_reason="tool_use",
        )

    def chat(
        self,
        messages,
        system=None,
        temperature=1.0,
        stop_sequences=None,
        tools=None,
        thinking=False,
        thinking_budget=1024,
    ) -> LLMMessage:
        params: dict = {
            "model": self.model,
            "messages": self._to_openai_messages(messages),
            "temperature": temperature,
            "max_tokens": 8000,
        }

        if system:
            params["messages"] = [
                {"role": "system", "content": system},
                *params["messages"],
            ]

        if stop_sequences:
            params["stop"] = stop_sequences

        groq_tools = self._build_tools(tools)
        if groq_tools:
            params["tools"] = groq_tools
            params["tool_choice"] = "auto"

        try:
            response = self.client.chat.completions.create(**params)
            return self._to_llm_message(response)
        except BadRequestError as error:
            recovered = self._recover_failed_tool_call(error)
            if recovered:
                return recovered
            raise

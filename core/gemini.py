import uuid

from google import genai
from google.genai import types

from core.llm_types import LLMMessage, MessageParam, TextBlock, ToolUseBlock


class Gemini:
    def __init__(self, model: str, api_key: str):
        self.client = genai.Client(api_key=api_key)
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

    def _build_tools(self, tools: list[dict] | None) -> list[types.Tool] | None:
        if not tools:
            return None

        declarations = [
            types.FunctionDeclaration(
                name=tool["name"],
                description=tool.get("description") or "",
                parameters_json_schema=tool.get("input_schema") or {"type": "object"},
            )
            for tool in tools
        ]
        return [types.Tool(function_declarations=declarations)]

    def _to_gemini_contents(
        self, messages: list[MessageParam]
    ) -> list[types.Content]:
        contents: list[types.Content] = []

        for message in messages:
            role = message["role"]
            content = message["content"]

            if role == "user":
                if isinstance(content, str):
                    contents.append(
                        types.Content(
                            role="user",
                            parts=[types.Part.from_text(text=content)],
                        )
                    )
                    continue

                tool_result_parts = []
                for block in content:
                    if not isinstance(block, dict):
                        continue
                    if block.get("type") != "tool_result":
                        continue

                    tool_result_parts.append(
                        types.Part.from_function_response(
                            name=block.get("tool_name", "tool"),
                            response={"result": block.get("content", "")},
                        )
                    )

                if tool_result_parts:
                    contents.append(
                        types.Content(role="tool", parts=tool_result_parts)
                    )
                continue

            if role == "assistant":
                parts: list[types.Part] = []
                for block in content:
                    if isinstance(block, TextBlock):
                        if block.type == "text" and block.text:
                            parts.append(types.Part.from_text(text=block.text))
                        elif block.type == "tool_use":
                            parts.append(
                                types.Part.from_function_call(
                                    name=block.name,
                                    args=block.input,
                                )
                            )
                    elif isinstance(block, dict):
                        if block.get("type") == "text":
                            parts.append(
                                types.Part.from_text(text=block.get("text", ""))
                            )
                        elif block.get("type") == "tool_use":
                            parts.append(
                                types.Part.from_function_call(
                                    name=block["name"],
                                    args=block.get("input", {}),
                                )
                            )

                if parts:
                    contents.append(types.Content(role="model", parts=parts))

        return contents

    def _to_llm_message(self, response) -> LLMMessage:
        blocks: list[TextBlock | ToolUseBlock] = []
        candidate = response.candidates[0].content if response.candidates else None

        if candidate and candidate.parts:
            for part in candidate.parts:
                if part.text:
                    blocks.append(TextBlock(text=part.text))
                if part.function_call:
                    blocks.append(
                        ToolUseBlock(
                            id=f"call_{uuid.uuid4().hex[:12]}",
                            name=part.function_call.name,
                            input=dict(part.function_call.args or {}),
                        )
                    )

        stop_reason = "tool_use" if response.function_calls else "end_turn"
        return LLMMessage(content=blocks, stop_reason=stop_reason)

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
        config_kwargs: dict = {
            "temperature": temperature,
            "automatic_function_calling": types.AutomaticFunctionCallingConfig(
                disable=True
            ),
        }

        gemini_tools = self._build_tools(tools)
        if gemini_tools:
            config_kwargs["tools"] = gemini_tools

        if system:
            config_kwargs["system_instruction"] = system

        if stop_sequences:
            config_kwargs["stop_sequences"] = stop_sequences

        contents = self._to_gemini_contents(messages)
        response = self.client.models.generate_content(
            model=self.model,
            contents=contents,
            config=types.GenerateContentConfig(**config_kwargs),
        )
        return self._to_llm_message(response)

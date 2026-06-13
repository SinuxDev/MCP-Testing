from dataclasses import dataclass, field
from typing import Any, Literal

MessageParam = dict[str, Any]


@dataclass
class TextBlock:
    type: Literal["text"] = "text"
    text: str = ""


@dataclass
class ToolUseBlock:
    type: Literal["tool_use"] = "tool_use"
    id: str = ""
    name: str = ""
    input: dict[str, Any] = field(default_factory=dict)


@dataclass
class LLMMessage:
    content: list[TextBlock | ToolUseBlock]
    stop_reason: str

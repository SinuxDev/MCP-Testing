# MCP Chat

MCP Chat is a command-line interface application that enables interactive chat capabilities with AI models through the Anthropic API. The application supports document retrieval, command-based prompts, and extensible tool integrations via the MCP (Model Control Protocol) architecture.

## Prerequisites

- Python 3.9+
- An API key from one of the supported providers (see below)

## Setup

### Step 1: Configure the environment variables

1. Create or edit the `.env` file in the project root:

```
# Provider: "anthropic", "gemini", or "groq"
LLM_PROVIDER="groq"

# Anthropic (requires paid credits)
ANTHROPIC_API_KEY=""
CLAUDE_MODEL="claude-sonnet-4-5"

# Google Gemini (free tier — not available in all regions)
GEMINI_API_KEY=""   # Get one at https://aistudio.google.com/apikey
GEMINI_MODEL="gemini-2.0-flash"

# Groq (free tier, no credit card — recommended for Myanmar)
GROQ_API_KEY=""     # Get one at https://console.groq.com/keys
GROQ_MODEL="llama-3.3-70b-versatile"
```

#### Can't pay Anthropic with a Myanmar card?

Anthropic billing often rejects local cards. **Google Gemini free tier also shows `limit: 0` in Myanmar** — meaning zero quota, not just a rate limit.

**Recommended: use Groq** (works globally, no credit card):

1. Sign up at [console.groq.com](https://console.groq.com)
2. Create an API key at [console.groq.com/keys](https://console.groq.com/keys)
3. Set in `.env`:
   ```
   LLM_PROVIDER="groq"
   GROQ_API_KEY="your-key-here"
   ```
4. Run `uv run main.py`

Other options if you need Claude specifically:

- **OpenRouter** — resells Claude models; sometimes accepts more payment methods
- **Virtual/international cards** — Wise, Payoneer, etc. (if available to you)
- **API resellers** — third-party gateways that accept local payment
- **Ollama (local)** — runs models on your PC, completely free


### Step 2: Install dependencies

#### Option 1: Setup with uv (Recommended)

[uv](https://github.com/astral-sh/uv) is a fast Python package installer and resolver.

1. Install uv, if not already installed:

```bash
pip install uv
```

2. Create and activate a virtual environment:

```bash
uv venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

3. Install dependencies:

```bash
uv pip install -e .
```

4. Run the project

```bash
uv run main.py
```

#### Option 2: Setup without uv

1. Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

2. Install dependencies:

```bash
pip install anthropic python-dotenv prompt-toolkit "mcp[cli]==1.8.0"
```

3. Run the project

```bash
python main.py
```

## Usage

### Basic Interaction

Simply type your message and press Enter to chat with the model.

### Document Retrieval

Use the @ symbol followed by a document ID to include document content in your query:

```
> Tell me about @deposition.md
```

### Commands

Use the / prefix to execute commands defined in the MCP server:

```
> /summarize deposition.md
```

Commands will auto-complete when you press Tab.

## Development

### Adding New Documents

Edit the `mcp_server.py` file to add new documents to the `docs` dictionary.

### Implementing MCP Features

To fully implement the MCP features:

1. Complete the TODOs in `mcp_server.py`
2. Implement the missing functionality in `mcp_client.py`

### Linting and Typing Check

There are no lint or type checks implemented.

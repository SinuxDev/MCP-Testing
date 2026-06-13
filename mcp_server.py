import json

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("DocumentMCP", log_level="ERROR")


docs = {
    "deposition.md": "This deposition covers the testimony of Angela Smith, P.E.",
    "report.pdf": "The report details the state of a 20m condenser tower.",
    "financials.docx": "These financials outline the project's budget and expenditures.",
    "outlook.pdf": "This document presents the projected future performance of the system.",
    "plan.md": "The plan outlines the steps for the project's implementation.",
    "spec.txt": "These specifications define the technical requirements for the equipment.",
}


@mcp.tool()
def read_doc(doc_id: str) -> str:
    """Read the contents of a document by its ID."""
    if doc_id not in docs:
        return f"Document '{doc_id}' not found. Available: {', '.join(docs)}"
    return docs[doc_id]


@mcp.tool()
def edit_doc(doc_id: str, content: str) -> str:
    """Create or update a document by ID."""
    existed = doc_id in docs
    docs[doc_id] = content
    if existed:
        return f"Updated document '{doc_id}'."
    return f"Created document '{doc_id}'."


@mcp.resource("docs://documents")
def list_documents() -> str:
    """Return all available document IDs."""
    return json.dumps(list(docs.keys()))


@mcp.resource("docs://documents/{doc_id}")
def get_document(doc_id: str) -> str:
    """Return the contents of a specific document."""
    if doc_id not in docs:
        raise ValueError(f"Document '{doc_id}' not found.")
    return docs[doc_id]


@mcp.prompt(name="summarize", description="Summarize a document")
def summarize(doc_id: str) -> list[dict]:
    content = docs.get(doc_id, "")
    return [
        {
            "role": "user",
            "content": (
                f"Summarize the following document ({doc_id}) concisely:\n\n{content}"
            ),
        }
    ]


@mcp.prompt(name="rewrite", description="Rewrite a document in markdown format")
def rewrite(doc_id: str) -> list[dict]:
    content = docs.get(doc_id, "")
    return [
        {
            "role": "user",
            "content": (
                f"Rewrite the following document ({doc_id}) in clean markdown format:\n\n"
                f"{content}"
            ),
        }
    ]


if __name__ == "__main__":
    mcp.run(transport="stdio")

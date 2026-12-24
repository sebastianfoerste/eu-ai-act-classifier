# Model Context Protocol (MCP) Configuration Guide

The EU AI Act Classifier includes a Model Context Protocol (MCP) server that exposes the classification and obligation reasoning engine directly to AI clients such as Claude Desktop, Cursor, or other compatible workspaces.

This allows agentic workflows to perform compliance evaluations on system architectures in real-time.

## Recommended for Claude: eu-reg-mcp

[eu-reg-mcp](https://github.com/sebastianfoerste/eu-reg-mcp) serves this classifier as its `classify_eu_ai_act_system` tool, next to its MiCAR white paper linter and MiCAR register tools. It is on PyPI and pins a compatible `mcp` itself. The `lint` and `classify` extras install the linter and this classifier in the same environment. eu-reg-mcp and the linter require Python 3.13 or later, as do the classifier's PyPI releases up to 0.5.0, so the command passes `--python 3.13`; without it, uvx fails with `No solution found` when the default Python is older:

```bash
uvx --python 3.13 --from 'eu-reg-mcp[lint,classify]' eu-reg-mcp
```

For Claude Code:

```bash
claude mcp add eu-reg -- uvx --python 3.13 --from 'eu-reg-mcp[lint,classify]' eu-reg-mcp
```

For Claude Desktop, add `"eu-reg": {"command": "uvx", "args": ["--python", "3.13", "--from", "eu-reg-mcp[lint,classify]", "eu-reg-mcp"]}` to the `mcpServers` object. The eu-reg-mcp README documents its tools and their review notices.

The rest of this guide covers this package's own two-tool server.

## Prerequisites

1. Python 3.12+ installed (3.13+ for the PyPI releases up to 0.5.0).
2. The [`eu-ai-act-classifier`](https://pypi.org/project/eu-ai-act-classifier/) package from PyPI with the `[mcp]` extra. Either let [uv](https://docs.astral.sh/uv/) fetch it when the client starts the server, which is what the Claude Desktop example below does:
   ```bash
   uvx --python 3.13 --from "eu-ai-act-classifier[mcp]" --with "mcp<2" eu-ai-act-classifier-mcp
   ```
   or install it into a virtual environment with pip:
   ```bash
   pip install "eu-ai-act-classifier[mcp]" "mcp<2"
   ```
   Keep the `mcp<2` constraint. The server is built on the 1.x `mcp` SDK, and `mcp` 2.x renamed the API the server imports. The `[mcp]` extra pins `mcp<2` from 0.2.1. The 0.2.0 extra does not rule out `mcp` 2.x, and the 0.2.0 server then exits with `The MCP extra is not installed` although the extra is installed. From a clone, `uv run --extra mcp eu-ai-act-classifier-mcp` runs your working copy with the pinned extra.

## SDK version

This server is built on the 1.x MCP Python SDK (`mcp.server.fastmcp.FastMCP`), pinned by the `[mcp]` extra to `mcp>=1.21.1,<2`. MCP Python SDK v2.0.0 (released 28 July 2026) renamed `FastMCP` to `MCPServer`, importable from `mcp.server.mcpserver`, moved every `mcp.server.fastmcp.*` submodule to `mcp.server.mcpserver.*` and raises `ModuleNotFoundError` for the old path; the `@server.tool()` decorator API is unchanged. The v1.x line is in maintenance mode and receives critical bug fixes and security patches only. Sources: the [v2.0.0 release notes](https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.0.0) and the [migration guide](https://py.sdk.modelcontextprotocol.io/migration/). Whether and when to migrate is the owner's decision; until then the `<2` bound stays.

Both tools type their `profile` parameter as the `SystemProfile` model, so a client receives the full input schema (field names, the `prohibited_practices` and `annex_iii_area` codes, date patterns) and the SDK validates the argument before the tool runs. Both carry the tool annotations `readOnlyHint`, `idempotentHint` (true) and `destructiveHint`, `openWorldHint` (false): they read the profile and compute, nothing more.

In releases after 0.5.0, both tool descriptions tell the calling agent how to fill the profile:

- Use only facts the user stated.
- Set `annex_iii_area` to the listed use the system itself performs, and to `III.unsure` when the point is unclear. Working in a listed sector does not by itself meet a point.
- Never assert a prohibited practice or an Art. 6(3) derogation fact on the user's behalf.
- Ask the user about every boolean that does not allow null, because it is false when it is left out.
- Pass null for `is_ai_system`, `eu_nexus`, `used_for_financial_fraud_detection`, `annex_i_component_non_safety_aspects_only` or `annex_i_assessment_solely_non_health_safety` when the user does not know. Left out, the first two are true and the others are false.
- Pass every open question in the report on to the user.

These are instructions to the agent, and nothing enforces them. Compare the profile the agent sent with what you told it before you rely on a result: a profile that holds only a name comes back as minimal risk and `determined`.

## Configuration for Claude Desktop

To add the classifier to Claude Desktop, edit your `claude_desktop_config.json` file.

On macOS, this is located at:
`~/Library/Application Support/Claude/claude_desktop_config.json`

Add the following configuration to the `mcpServers` object:

```json
{
  "mcpServers": {
    "eu-ai-act-classifier": {
      "command": "uvx",
      "args": [
        "--python",
        "3.13",
        "--from",
        "eu-ai-act-classifier[mcp]",
        "--with",
        "mcp<2",
        "eu-ai-act-classifier-mcp"
      ]
    }
  }
}
```

> [!NOTE]
> If Claude Desktop cannot find `uvx`, set `command` to its absolute path (the output of `which uvx`). If you installed the package with pip instead, set `command` to the absolute path of the `eu-ai-act-classifier-mcp` executable in that virtual environment, for example `/path/to/venv/bin/eu-ai-act-classifier-mcp`, and remove `args`.

## Configuration for Cursor / VS Code

In Cursor, you can configure the MCP server by navigating to:
**Settings -> Features -> MCP**

1. Click **+ Add New MCP Server**.
2. Fill in the fields:
   - **Name**: `eu-ai-act-classifier`
   - **Type**: `command`
   - **Command**: `/path/to/venv/bin/eu-ai-act-classifier-mcp`, the server installed with pip as described under Prerequisites

## Verification

Once configured, the following tools will be made available to your assistant:

1. `classify_ai_system`: takes a `SystemProfile` object and returns the `ClassificationReport` as JSON: risk tier, disposition, obligations with article citations, documentation, the application timeline, open questions for review and citations pending verification.
2. `classify_ai_system_text`: the same classification as the human-readable report the CLI prints.

Both accept `include_advisory` to add the nonbinding Commission guidance notes.

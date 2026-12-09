# Claude Code & MCP Host Integration (`SOP.md`)

Because Markdown instructions (`SKILL.md` / `CLAUDE.md`) are advisory, use these drop-in integrations to enforce `SOP.md` routing vetoes (`x`) and contract queries deterministically.

## Option A: Zero-Dependency Stdio MCP Server (`.mcp.json`)

Works across Claude Code, Cursor, Codex CLI, Antigravity, and any MCP-compatible client:

```json
{
  "mcpServers": {
    "sop-md": {
      "command": "uvx",
      "args": ["sop-md", "mcp"]
    }
  }
}
```

Exposes seven structured tools: `sop_activate`, `sop_smell`, `sop_trail`, `sop_backprop`, `sop_init_run`, `sop_update_run`, and `sop_validate_graph`.

## Option B: Deterministic Claude Code `PreToolUse` Hook

Copy [`check_routing_gate.py`](./check_routing_gate.py) into `.claude/hooks/` and merge [`settings.example.json`](./settings.example.json) into `.claude/settings.json`.

- If the current directory tree has neither `sop-workspace.yaml` nor a Level-0 `SOP.md` (and `SOP_WORKSPACE` is unset), the hook exits `0` immediately (zero overhead).
- If a workspace or standalone `SOP.md` exists, the hook queries `sop-md smell --json` and exits `2` (blocking tool execution with a clear explanation) whenever the pending tool call references a hard-inhibited (`x`) target slug.

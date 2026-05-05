# Synapse (忆联) — Cross-Session Decision Memory

> **Persist decisions, facts, blockers, and goals across AI sessions.**
> Structured YAML-style output with versioned JSON file storage.

## Overview

Synapse is a memory layer for AI conversations. It records key decisions, established facts, active blockers, and ongoing goals so that AI assistants can maintain context across completely separate sessions. Records are stored as individual JSON files in `~/.neuroforge/synapse/records/`, making them portable, backup-friendly, and easy to audit.

Each record has a **type**, **status**, **tags**, and **content**, plus optional supersede links for decision versioning.

### Record Types

| Type | Description | Example |
|------|-------------|---------|
| `decision` | An architectural or design decision | "Use FastMCP over custom stdio transport" |
| `fact` | A verified piece of information | "Server requires Python 3.10+" |
| `block` | An active blocker preventing progress | "Awaiting API key from IT department" |
| `goal` | A target or milestone | "Complete migration to v2 by end of sprint" |

## Quick Start

### Install

```bash
pip install mcp
```

### Run

```bash
python3 server.py
```

### MCP Client Configuration

```json
{
  "mcpServers": {
    "synapse": {
      "command": "python3",
      "args": ["/path/to/synapse/server.py"]
    }
  }
}
```

## Tools

### `synapse_record`

Record a decision, fact, blocker, or goal.

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `type` | `string` | Yes | Record type: `decision`, `fact`, `block`, `goal` |
| `content` | `string` | Yes | Body text (markdown) |
| `tags` | `array` | No | Category tags for search |

**Returns:** Formatted record with YAML-style frontmatter.

**Example:**
```
Input:  synapse_record(type="decision", content="Use FastMCP for all MCP servers", tags=["architecture", "tech-stack"])
Output: ---
        id: 20260505-001
        type: decision
        status: active
        tags: [architecture, tech-stack]
        created: 2026-05-05T15:00:00+08:00
        updated: 2026-05-05T15:00:00+08:00
        ---
        Use FastMCP for all MCP servers
```

### `synapse_query`

Search records by keyword and/or tags.

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `query` | `string` | No | Keyword search (case-insensitive, content + ID) |
| `tags` | `array` | No | Filter by tags (ANY match) |
| `limit` | `integer` | No | Max results (default 20) |

### `synapse_get`

Get the full content of a single record by ID.

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `id` | `string` | Yes | Record ID (e.g., `20260505-001`) |

### `synapse_status`

Show a summary overview of all records: counts by type and status, top tags.

No parameters. Returns formatted statistics.

### `synapse_forget`

Soft-delete a record by marking its status as `resolved`.

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `id` | `string` | Yes | Record ID to soft-delete |

### `synapse_supersede`

Replace an old decision with a new one. The old record is marked `superseded` and links to the new record.

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `id` | `string` | Yes | ID of the record being replaced |
| `new_content` | `string` | Yes | Content of the new record |
| `new_tags` | `array` | No | Tags for the new record (defaults to old tags) |

### `synapse_export`

Export all records as a single JSON array (for backup or migration).

## Configuration

Synapse requires no external configuration. It stores records at:

```
~/.neuroforge/synapse/records/
```

The directory is created automatically on first use.

### Record ID Format

Records use a monotonic ID scheme: `YYYYMMDD-NNN` (per-day counter, starting from 001).

### Status Lifecycle

```
active ——> resolved  (via synapse_forget)
active ——> superseded (via synapse_supersede)
```

---

## Upgrade to Synapse Pro

Synapse Pro extends the open-source foundation with enterprise-grade features for teams and power users.

| Feature | Open Source (Free) | Pro |
|---------|:-:|:-:|
| Record creation & query | Yes | Yes |
| Cross-session persistence | Yes | Yes |
| **Cloud sync across devices** | — | Yes |
| **AES-256 encrypted storage** | — | Yes |
| **Web dashboard for browsing records** | — | Yes |
| **Unlimited API rate** | 60 req/min | Unlimited |
| **Priority support** | Community | 24h SLA |
| **Team collaboration** | — | Yes |
| **Export to PDF/CSV** | — | Yes |
| Decision graph visualization | — | Yes |

**Ready for more?** [Explore Synapse Pro](https://neuroforge.ai/pricing)

---

## Design Philosophy

### Immutable Records
Once created, a record's content is never modified. Changes are expressed through supersede chains — old records are marked superseded and linked to their replacements. This provides full auditability of how decisions evolved.

### YAML-Style Frontmatter
Output uses a familiar frontmatter format (inspired by Jekyll/Hugo) for readability and easy parsing. Metadata is in the header, content in the body.

### Tags as Lightweight Categories
Tags are free-form strings, not a rigid taxonomy. They serve as lightweight categories for filtering. Records matching ANY specified tag are returned, making broad searches easy.

### Cross-Session by Default
Synapse is designed for persistence. Records outlive the AI session that created them, providing continuity across the entire project lifecycle.

## Dependencies

- `mcp` (FastMCP) — MCP server framework

## Data Location

```
~/.neuroforge/synapse/records/
```

## Related Products

| Product | Description |
|---------|-------------|
| [Forge](../forge/README.md) | Task orchestration engine powered by Synapse records |
| [Apex](../apex/README.md) | Cognitive analysis with Synapse-backed memory |
| [LifeLog](../lifelog/README.md) | Personal life logging and journaling |

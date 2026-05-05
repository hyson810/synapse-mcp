"""
Synapse / Yi Lian MCP Server

Cross-session decision memory system.
Records key decisions, facts, blockers, and goals across AI sessions.
Structured records with YAML-style output. JSON file storage.
"""

import json
import os
import glob
from datetime import datetime, timezone, timedelta
from mcp.server.fastmcp import FastMCP

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

BASE_DIR = os.path.expanduser("~/.neuroforge/synapse")
RECORDS_DIR = os.path.join(BASE_DIR, "records")

TZ_CN = timezone(timedelta(hours=8))

TYPE_LABELS = {
    "decision": "decision",
    "fact": "fact",
    "block": "block",
    "goal": "goal",
}
VALID_TYPES = set(TYPE_LABELS.keys())

mcp = FastMCP("synapse")

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _now() -> str:
    """Current time in ISO 8601 (Asia/Shanghai)."""
    return datetime.now(TZ_CN).strftime("%Y-%m-%dT%H:%M:%S+08:00")


def _today_prefix() -> str:
    return datetime.now(TZ_CN).strftime("%Y%m%d")


def _ensure_dirs():
    os.makedirs(RECORDS_DIR, exist_ok=True)


def _next_id() -> str:
    """Generate monotonic ID: YYYYMMDD-NNN (per-day counter)."""
    _ensure_dirs()
    prefix = _today_prefix()
    max_num = 0
    for fp in glob.glob(os.path.join(RECORDS_DIR, f"{prefix}-*.json")):
        basename = os.path.splitext(os.path.basename(fp))[0]
        parts = basename.split("-", 1)
        if len(parts) == 2 and parts[0] == prefix:
            try:
                num = int(parts[1])
                if num > max_num:
                    max_num = num
            except ValueError:
                continue
    return f"{prefix}-{max_num + 1:03d}"


def _record_path(record_id: str) -> str:
    return os.path.join(RECORDS_DIR, record_id + ".json")


def _load_record(record_id: str) -> dict | None:
    try:
        with open(_record_path(record_id), "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def _save_record(record: dict):
    path = _record_path(record["id"])
    with open(path, "w", encoding="utf-8") as f:
        json.dump(record, f, ensure_ascii=False, indent=2)


def _list_record_files() -> list[str]:
    _ensure_dirs()
    return glob.glob(os.path.join(RECORDS_DIR, "*.json"))


def _format_frontmatter(record: dict) -> str:
    """Render a record as YAML-like frontmatter + markdown body.

    Matches the format described in synapse-plugin-design.md:
    ---
    id: ...
    type: ...
    status: ...
    tags: [...]
    created: ...
    ---
    # Title ...
    """
    tags_str = (
        "[" + ", ".join(record.get("tags", [])) + "]"
        if record.get("tags")
        else "[]"
    )
    lines = [
        "---",
        f"id: {record['id']}",
        f"type: {record['type']}",
        f"status: {record['status']}",
        f"tags: {tags_str}",
        f"created: {record['created']}",
        f"updated: {record['updated']}",
    ]
    if record.get("superseded_by"):
        lines.append(f"superseded_by: {record['superseded_by']}")
    if record.get("supersedes"):
        lines.append(f"supersedes: {record['supersedes']}")
    lines.append("---")
    lines.append("")
    lines.append(record.get("content", ""))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# MCP Tools
# ---------------------------------------------------------------------------


@mcp.tool()
def synapse_record(
    type: str,
    content: str,
    tags: list[str] | None = None,
) -> str:
    """Record a decision, fact, blocker, or goal.

    type: record type — decision, fact, block, goal
    content: body text (markdown)
    tags: optional list of category tags for search
    """
    if type not in VALID_TYPES:
        valid_display = ", ".join(f"{k}" for k in TYPE_LABELS)
        return f"Invalid type '{type}'. Valid: {valid_display}"

    _ensure_dirs()
    record_id = _next_id()
    now = _now()
    record = {
        "id": record_id,
        "type": type,
        "status": "active",
        "tags": tags or [],
        "content": content,
        "created": now,
        "updated": now,
        "superseded_by": None,
    }
    _save_record(record)

    tag_str = f" [{', '.join(tags)}]" if tags else ""
    return (
        f"[Synapse] Recorded ({type}/{record_id}){tag_str}\n\n"
        f"{_format_frontmatter(record)}"
    )


@mcp.tool()
def synapse_query(
    query: str = "",
    tags: list[str] | None = None,
    limit: int = 20,
) -> str:
    """Search synapse records by keyword and/or tags.

    query: keyword search in content (case-insensitive)
    tags: filter by tags (records matching ANY tag are returned)
    limit: max results (default 20)
    """
    _ensure_dirs()
    results: list[dict] = []
    query_lower = query.lower() if query else ""
    tag_set = set(tags or [])

    for fp in _list_record_files():
        try:
            with open(fp, "r", encoding="utf-8") as f:
                record = json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            continue

        if tag_set and not (tag_set & set(record.get("tags", []))):
            continue

        if query_lower:
            search_text = (
                record.get("id", "") + " " + record.get("content", "")
            ).lower()
            if query_lower not in search_text:
                continue

        results.append(record)

    results.sort(key=lambda r: r.get("created", ""), reverse=True)
    results = results[:limit]

    if not results:
        return "[Synapse] No matching records found."

    lines = [f"[Synapse] Found {len(results)} record(s):"]
    for r in results:
        status_mark = "[A]" if r.get("status") == "active" else "[R]"
        tag_str = (
            " [" + ", ".join(r.get("tags", [])) + "]" if r.get("tags") else ""
        )
        preview = r.get("content", "").split("\n")[0][:80]
        lines.append(
            f"\n  {status_mark} {r['id']} ({r['type']}){tag_str}"
        )
        lines.append(f"    {preview}")

    return "\n".join(lines)


@mcp.tool()
def synapse_get(id: str) -> str:
    """Get the full content of a single record by its ID.

    id: record ID (e.g. 20260505-001)
    """
    record = _load_record(id)
    if not record:
        return f"[Synapse] Record not found: {id}"
    return _format_frontmatter(record)


@mcp.tool()
def synapse_status() -> str:
    """Show a summary overview of all records: counts by type and status, top tags."""
    _ensure_dirs()
    total = 0
    type_count: dict[str, dict[str, int]] = {}
    tag_count: dict[str, int] = {}

    for t in VALID_TYPES:
        type_count[t] = {"total": 0, "active": 0}

    for fp in _list_record_files():
        try:
            with open(fp, "r", encoding="utf-8") as f:
                record = json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            continue

        rtype = record.get("type", "")
        status = record.get("status", "")
        if rtype in type_count:
            type_count[rtype]["total"] += 1
            if status == "active":
                type_count[rtype]["active"] += 1
        total += 1

        for t in record.get("tags", []):
            tag_count[t] = tag_count.get(t, 0) + 1

    lines = ["[Synapse] Statistics", f"  Total records: {total}", ""]
    for t in ["decision", "fact", "block", "goal"]:
        c = type_count.get(t, {"total": 0, "active": 0})
        lines.append(f"  {t}: {c['total']} total, {c['active']} active")
    lines.append("")

    if tag_count:
        lines.append(f"  Tags ({len(tag_count)}):")
        for t, c in sorted(tag_count.items(), key=lambda x: -x[1]):
            lines.append(f"    {t}: {c}")
    else:
        lines.append("  (no tags)")

    return "\n".join(lines)


@mcp.tool()
def synapse_forget(id: str) -> str:
    """Soft-delete a record by marking its status as 'resolved'.

    id: record ID to soft-delete
    """
    record = _load_record(id)
    if not record:
        return f"[Synapse] Record not found: {id}"
    record["status"] = "resolved"
    record["updated"] = _now()
    _save_record(record)
    return f"[Synapse] Soft-deleted {id} (status -> resolved)"


@mcp.tool()
def synapse_supersede(
    id: str,
    new_content: str,
    new_tags: list[str] | None = None,
) -> str:
    """Replace an old decision with a new one. The old record is marked
    'superseded' and links to the new record.

    id: ID of the record being replaced
    new_content: content of the new record
    new_tags: optional tags for the new record (defaults to old tags)
    """
    old = _load_record(id)
    if not old:
        return f"[Synapse] Record not found: {id}"

    # Mark old as superseded
    old["status"] = "superseded"
    old["updated"] = _now()
    _save_record(old)

    # Create new record
    _ensure_dirs()
    new_id = _next_id()
    now = _now()
    new_record = {
        "id": new_id,
        "type": "decision",
        "status": "active",
        "tags": new_tags or old.get("tags", []),
        "content": new_content,
        "created": now,
        "updated": now,
        "supersedes": id,
        "superseded_by": None,
    }
    _save_record(new_record)

    # Link back on old record
    old["superseded_by"] = new_id
    _save_record(old)

    return (
        f"[Synapse] Superseded: {id} -> {new_id}\n"
        f"  Old status: superseded\n\n"
        f"New record:\n{_format_frontmatter(new_record)}"
    )


@mcp.tool()
def synapse_export() -> str:
    """Export all records as a single JSON array (for backup or migration)."""
    _ensure_dirs()
    records: list[dict] = []
    for fp in sorted(_list_record_files()):
        try:
            with open(fp, "r", encoding="utf-8") as f:
                records.append(json.load(f))
        except (json.JSONDecodeError, FileNotFoundError):
            continue
    return json.dumps(records, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    _ensure_dirs()
    mcp.run()

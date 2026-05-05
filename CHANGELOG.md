# Changelog

## [1.0.0] - 2026-05-05
### Features
- Initial release of Synapse MCP Server
- 7 MCP tools: synapse_record, synapse_query, synapse_get, synapse_status, synapse_forget, synapse_supersede, synapse_export
- JSON file-based storage at ~/.neuroforge/synapse/records/
- Record types: decision, fact, block, goal
- Status lifecycle: active -> resolved / superseded
- YAML-style frontmatter output format
- Tag-based search and filtering
- Cross-session persistence

### Design Rationale
- Immutable records with supersede chains for full auditability of decision evolution
- Monotonic ID scheme (YYYYMMDD-NNN) for human-readable record identification
- Tags as lightweight free-form categories rather than rigid taxonomy

### Notes & Caveats
- Soft-delete only (records are marked resolved, never physically deleted)
- No built-in cloud sync (available in Pro version)
- Storage directory auto-created on first use

# Project Map Import, Export and Migration

## Canonical interchange
- `import_project_map(source)` accepts a Python mapping, UTF-8 bytes or JSON text; it validates schema version 1.0.0 and semantic invariants.
- `export_project_map(project)` validates before emitting deterministic UTF-8 JSON (sorted keys, compact separators, no NaN/Infinity).
- Canonical import/export is tested for semantic equality and byte-stable re-export.
- Invalid JSON, non-object roots, invalid UTF-8, unknown versions and legacy maps without an adapter fail closed.

## Legacy adapter contract
Legacy field names and meanings are never inferred. A caller supplies an adapter with exact `source_schema_version` and `migrate(source)` returning a valid canonical v1 map. Output receives full semantic validation.

`migrate_legacy_project_map(source, adapter)` returns a `MigrationBundle` with the canonical map, source version, SHA-256 digest and original source object retained separately. `restore_legacy_source(bundle)` verifies digest and version before returning a deep copy. SHA-256 is an integrity check, not a signature or external trust anchor.

## Boundaries
- No automatic five-stage pipeline to 14-stage lifecycle mapping.
- No invented IDs, ownership, statuses, acceptance evidence, approvals or dependencies.
- No real v4.5.3 adapter is bundled: this repository contains no actual historical `project-map.json` artifact or authoritative field-level fixture.
- Synthetic adapter tests prove the adapter contract and source retention only, not real historical compatibility.
- Original source may contain sensitive data; protect the MigrationBundle as carefully as its source artifact.
- File-system persistence, bulk migration reports and schema-to-schema migration chains are not included in these JSON helpers.

## Required next evidence
Provide the actual v4.5.3 project-map artifact (or sanitized structurally faithful fixture and schema). Then build a version-specific adapter, field-preservation matrix, explicit five-stage/14-stage mapping and golden tests before claiming legacy compatibility.

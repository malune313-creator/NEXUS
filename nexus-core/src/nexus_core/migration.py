"""Explicit, fail-closed Project Intelligence Map import/export and migration helpers."""
from __future__ import annotations
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
from typing import Any, Mapping, Protocol
from .engine import ValidationError, validate_project_map

CANONICAL_SCHEMA_VERSION = "1.0.0"

def _canonical_bytes(document: Mapping[str, Any]) -> bytes:
    try:
        return json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"document is not canonical-JSON serializable: {exc}") from exc

def export_project_map(project: dict[str, Any]) -> str:
    """Validate and serialize a canonical map deterministically as UTF-8 JSON text."""
    validate_project_map(project)
    return _canonical_bytes(project).decode("utf-8") + "\n"

def import_project_map(source: str | bytes | Mapping[str, Any]) -> dict[str, Any]:
    """Import canonical v1 maps. Legacy formats require an explicit adapter."""
    if isinstance(source, bytes):
        try: source = source.decode("utf-8")
        except UnicodeDecodeError as exc: raise ValidationError("project map bytes must be UTF-8") from exc
    if isinstance(source, str):
        try: document = json.loads(source)
        except json.JSONDecodeError as exc: raise ValidationError(f"invalid project map JSON: {exc.msg}") from exc
    elif isinstance(source, Mapping): document = deepcopy(dict(source))
    else: raise ValidationError("project map source must be JSON text, UTF-8 bytes or an object")
    if not isinstance(document, dict): raise ValidationError("project map JSON root must be an object")
    if document.get("schema_version") != CANONICAL_SCHEMA_VERSION:
        raise ValidationError("legacy or unknown schema requires migrate_legacy_project_map with an explicit adapter")
    validate_project_map(document)
    return document

class LegacyProjectMapAdapter(Protocol):
    source_schema_version: str
    def migrate(self, source: Mapping[str, Any]) -> dict[str, Any]: ...

@dataclass(frozen=True)
class MigrationBundle:
    """Canonical map plus separately retained, integrity-checked legacy source."""
    canonical_project: dict[str, Any]
    source_schema_version: str
    source_sha256: str
    source_document: dict[str, Any]

def migrate_legacy_project_map(source: Mapping[str, Any], adapter: LegacyProjectMapAdapter) -> MigrationBundle:
    """Migrate only through an explicit version-matched adapter; retain source separately."""
    if not isinstance(source, Mapping): raise ValidationError("legacy source must be a mapping/object")
    original = deepcopy(dict(source))
    version = original.get("schema_version")
    if not isinstance(version, str) or not version.strip(): raise ValidationError("legacy source requires a non-empty schema_version")
    if version == CANONICAL_SCHEMA_VERSION: raise ValidationError("canonical v1 maps must use import_project_map, not a legacy adapter")
    adapter_version = getattr(adapter, "source_schema_version", None)
    if adapter_version != version: raise ValidationError(f"adapter version mismatch: source={version!r}, adapter={adapter_version!r}")
    source_bytes = _canonical_bytes(original)
    try: migrated = adapter.migrate(deepcopy(original))
    except ValidationError: raise
    except Exception as exc: raise ValidationError(f"legacy adapter failed: {type(exc).__name__}: {exc}") from exc
    if not isinstance(migrated, dict): raise ValidationError("legacy adapter must return a canonical project-map object")
    canonical = deepcopy(migrated)
    validate_project_map(canonical)
    return MigrationBundle(canonical, version, hashlib.sha256(source_bytes).hexdigest(), original)

def restore_legacy_source(bundle: MigrationBundle) -> dict[str, Any]:
    """Return original legacy object only if its digest and schema version still match."""
    if not isinstance(bundle, MigrationBundle): raise ValidationError("a MigrationBundle is required")
    if not isinstance(bundle.source_document, dict): raise ValidationError("retained legacy source is malformed")
    actual = hashlib.sha256(_canonical_bytes(bundle.source_document)).hexdigest()
    if actual != bundle.source_sha256: raise ValidationError("retained legacy source integrity check failed")
    if bundle.source_document.get("schema_version") != bundle.source_schema_version:
        raise ValidationError("retained legacy source schema version changed")
    return deepcopy(bundle.source_document)

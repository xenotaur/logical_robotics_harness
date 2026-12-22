"""Family 2 "Archive Ingestion Record" contract for ``attempt.json`` files.

Family 2 (``PROP-LRH-CONVERSATIONS-EXPORT-MANIFEST-TAXONOMY`` Decision 2) is
bulk, private-archive bookkeeping: what landed in the session archive, when,
and how to recognise a repeat. It is not a reviewable transcript export, so it
is separate from ``export_manifest.ConversationExportManifest`` (Family 1).

Fields required in ``schema_version`` 2, the version written today:

* ``kind``, which fixes ``source_tool`` (see ``SOURCE_TOOL_FOR_KIND``), plus
  ``schema_version`` and ``source_adapter``
* ``operation`` (``export`` or ``import``) and ``status`` (per kind)
* ``attempt_key``: the source's own id for what was archived. Codex uses the
  thread id, falling back to the source directory name; Jules uses the
  session id
* ``started_at`` and ``updated_at``; imports also require ``imported_at``
  (live exports are not imports and must not carry it)
* ``privacy`` and ``authority``, the same baseline as Families 1 and 3

Extra adapter-specific fields (``thread_id``, ``zip_sha256``, ...) are allowed.

``schema_version`` 1 is the ad hoc shape Codex and Jules wrote before this
contract. It stays readable with no migration: it has no ``attempt_key``,
``imported_at``, ``privacy`` or ``authority``, so none of those are required of it.
"""

from __future__ import annotations

import datetime
import typing

from lrh.conversations import export_manifest

SCHEMA_VERSION = 2
LEGACY_SCHEMA_VERSION = 1
KIND_CODEX_ATTEMPT = "lrh_codex_export_attempt"
KIND_JULES_ATTEMPT = "lrh_jules_export_attempt"
SOURCE_TOOL_JULES = "jules"
SOURCE_TOOL_FOR_KIND = {
    KIND_CODEX_ATTEMPT: export_manifest.SOURCE_TOOL_CODEX,
    KIND_JULES_ATTEMPT: SOURCE_TOOL_JULES,
}
OPERATION_EXPORT = "export"
OPERATION_IMPORT = "import"
STATUSES_FOR_KIND = {
    KIND_CODEX_ATTEMPT: (
        "started",
        "succeeded",
        "failed",
        "imported",
        "invalid",
        "partial",
        "empty",
    ),
    KIND_JULES_ATTEMPT: ("imported", "updated"),
}
OPERATIONS_FOR_KIND = {
    KIND_CODEX_ATTEMPT: (OPERATION_EXPORT, OPERATION_IMPORT),
    KIND_JULES_ATTEMPT: (OPERATION_IMPORT,),
}


class ArchiveIngestionRecordError(ValueError):
    """Raised when an archive ingestion record breaks the Family 2 contract."""


def build_record(
    kind: str, fields: typing.Mapping[str, typing.Any]
) -> dict[str, typing.Any]:
    """Return a validated current-version record for ``kind`` from ``fields``."""

    record = {
        **fields,
        "kind": kind,
        "schema_version": SCHEMA_VERSION,
        "source_tool": SOURCE_TOOL_FOR_KIND.get(kind),
        "privacy": export_manifest.DEFAULT_PRIVACY,
        "authority": export_manifest.DEFAULT_AUTHORITY,
    }
    validate_record(record)
    return record


def validate_record(record: typing.Mapping[str, typing.Any]) -> None:
    """Validate a record read from, or about to be written to, ``attempt.json``."""

    kind = record.get("kind")
    _require_in(kind, tuple(SOURCE_TOOL_FOR_KIND), "kind")
    version = record.get("schema_version")
    # bool is an int subclass, so compare the type as well as the value.
    if type(version) is not int or version not in (
        LEGACY_SCHEMA_VERSION,
        SCHEMA_VERSION,
    ):
        raise ArchiveIngestionRecordError(f"unsupported schema_version: {version!r}")
    source_tool = record.get("source_tool")
    if source_tool != SOURCE_TOOL_FOR_KIND[kind]:
        raise ArchiveIngestionRecordError(
            f"source_tool must be {SOURCE_TOOL_FOR_KIND[kind]!r} for kind {kind!r}, "
            f"got {source_tool!r}"
        )
    _require_text(record.get("source_adapter"), "source_adapter")
    operation = record.get("operation")
    _require_in(operation, OPERATIONS_FOR_KIND[kind], "operation")
    _require_in(record.get("status"), STATUSES_FOR_KIND[kind], "status")
    _require_timestamp(record.get("started_at"), "started_at")
    _require_timestamp(record.get("updated_at"), "updated_at")
    if version == LEGACY_SCHEMA_VERSION:
        return
    _require_text(record.get("attempt_key"), "attempt_key")
    if operation == OPERATION_IMPORT:
        _require_timestamp(record.get("imported_at"), "imported_at")
    elif "imported_at" in record:
        raise ArchiveIngestionRecordError("imported_at is only valid for imports")
    _require_in(record.get("privacy"), (export_manifest.DEFAULT_PRIVACY,), "privacy")
    _require_in(
        record.get("authority"), (export_manifest.DEFAULT_AUTHORITY,), "authority"
    )


def _require_in(value: object, allowed: tuple[str, ...], name: str) -> None:
    if not isinstance(value, str) or value not in allowed:
        raise ArchiveIngestionRecordError(f"unsupported {name}: {value!r}")


def _require_text(value: object, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ArchiveIngestionRecordError(f"{name} must be a non-empty string")


def _require_timestamp(value: object, name: str) -> None:
    _require_text(value, name)
    try:
        parsed = datetime.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError as error:
        raise ArchiveIngestionRecordError(f"{name} must be ISO 8601") from error
    if parsed.tzinfo is None:
        raise ArchiveIngestionRecordError(f"{name} must include a timezone")

"""Gate question records: the plan a gate showed, and the hash that names it.

A gate that may accept a signed answer publishes one of these records
(``PROP-LRH-SIGNED-GATE-ANSWERS`` Decision 1). The record carries no authority:
it only tells the maintainer what an answer would cover and gives a verifier
something to compare. The contract is documented in
``docs/reference/schemas/gate-question-record.md``.
"""

from __future__ import annotations

import collections.abc
import dataclasses
import datetime
import hashlib
import json
import os
import pathlib
import re
import secrets
import stat
import typing
import unicodedata

from lrh import atomic_write
from lrh.meta import paths

SCHEMA = "lrh.gate.question-record"
SCHEMA_VERSION = 1

GATE_LAND_MERGE = "lrh-land-step-6"
GATES = (GATE_LAND_MERGE,)

# The replies /lrh-land Step 6 declares on its "Valid replies" line; a test
# keeps the two equal.
LAND_MERGE_REPLIES = ("Merge it", "I'll merge", "Not now")
LAND_MERGE_REPLIES_WITH_WORKSTREAM = (
    "Merge, criteria met",
    "Merge only",
    "I'll merge",
    "Not now",
)

DEFAULT_TTL = datetime.timedelta(hours=2)
MAX_TTL = datetime.timedelta(hours=24)

RECORD_ACTIONS = ("land", "create")

REQUEST_FIELDS = (
    "repository",
    "pr",
    "head_sha",
    "gate",
    "session_id",
    "question",
    "plan",
    "unsettled",
)
RECORD_FIELDS = (
    "schema",
    "schema_version",
    "id",
    "repository",
    "pr",
    "head_sha",
    "gate",
    "session_id",
    "question",
    "plan",
    "plan_hash",
    "valid_replies",
    "nonce",
    "created_at",
    "expires_at",
)
PLAN_FIELDS = (
    "text",
    "merge_command",
    "deferred_threads",
    "execution_records",
    "work_items",
    "blocked_updates",
    "workstreams",
    "proposals",
    "commands",
)

_REPOSITORY_RE = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
_HEAD_SHA_RE = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
_SESSION_ID_RE = re.compile(r"[A-Za-z0-9_.:-]+")
_NONCE_RE = re.compile(r"[0-9a-f]{32}")
_RECORD_ID_RE = re.compile(r"gq-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{12}")
_TIMESTAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
# Unicode categories a terminal shows as nothing or as a placeholder, or lets
# change other text: controls, surrogates, format characters, private-use and
# unassigned characters, and line and paragraph separators.
_HIDDEN_CATEGORIES = ("Cc", "Cs", "Cf", "Co", "Cn", "Zl", "Zp")
# Characters in other categories that show as blank or as a placeholder.
_BLANK_RE = re.compile(
    "[\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180f\u2800\u3164"
    "\ufe00-\ufe0f\uffa0\ufffc\U00013441\U00013442\U00016fe4\U0001d159\U000e0100-\U000e01ef]"
)
_EMOJI_SELECTOR = "\ufe0f"
# Emoji bases outside category So, which U+FE0F may also follow.
_EMOJI_BASES = (
    "#*0123456789\u203c\u2049\u2139\u2194\u25fb\u25fc\u25fd\u25fe\u2934\u2935"
    "\u3030\u303d"
)
# What stands around a value that the text shows: a space, table bar or line end,
# with only quotes, brackets, emphasis or closing punctuation in between. A value
# may also end a path or be the text of a Markdown link.
_BEFORE = r"""(?:^|[\s|/])["'“‘(\[<*]{0,8}"""
_AFTER = r"""[)"'”’\],;:.!?*>`]{0,8}(?:[\s|]|$|(?<=\])\()"""
_CODE_SPAN_RE = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)")
_QUOTE_LIMIT = 100


class RecordError(ValueError):
    """A request, plan or record breaks the schema, or cannot be read."""


class UnsettledInputError(RecordError):
    """The gate still needs an input, so it must stay live-only for this run."""


@dataclasses.dataclass(frozen=True)
class Published:
    """A record that was written, and where."""

    record: dict[str, typing.Any]
    path: pathlib.Path


@dataclasses.dataclass(frozen=True)
class Listing:
    """What :func:`list_pending` found.

    Attributes:
        pending: Valid, unexpired records, oldest first.
        expired: How many valid records were left out as expired.
        invalid: ``(path, reason)`` for each record file that failed to load.
    """

    pending: list[dict[str, typing.Any]]
    expired: int
    invalid: list[tuple[pathlib.Path, str]]


# ---------------------------------------------------------------------------
# Canonical form
# ---------------------------------------------------------------------------


def canonical_plan(plan: typing.Any) -> bytes:
    """Return the canonical bytes of ``plan``.

    JSON with sorted object keys, no insignificant whitespace, list order kept,
    and every non-ASCII character escaped. Floats are refused because their
    text form is not portable.
    """
    _check_canonical(plan, "plan")
    return json.dumps(
        plan, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("ascii")


def plan_hash(plan: typing.Any) -> str:
    """Return ``sha256:<hex>`` over :func:`canonical_plan`."""
    return "sha256:" + hashlib.sha256(canonical_plan(plan)).hexdigest()


def _check_canonical(value: typing.Any, where: str) -> None:
    if value is None or isinstance(value, (str, int)):  # bool is an int
        return
    if isinstance(value, list):
        for index, item in enumerate(value):
            _check_canonical(item, f"{where}[{index}]")
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise RecordError(f"{where}: object keys must be text")
            _check_canonical(item, f"{where}.{key}")
        return
    raise RecordError(f"{where}: {type(value).__name__} is not allowed in a plan")


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def _quote(value: object) -> str:
    """Quote untrusted input for a message: escaped, and cut when long."""
    quoted = ascii(value)
    if len(quoted) > _QUOTE_LIMIT:
        return quoted[:_QUOTE_LIMIT] + "..."
    return quoted


def is_record_id(value: object) -> bool:
    """True for a question-record id."""
    return isinstance(value, str) and bool(_RECORD_ID_RE.fullmatch(value))


def valid_replies(gate: str, plan: dict[str, typing.Any]) -> list[str]:
    """Return the replies ``gate`` declares for ``plan``."""
    if gate != GATE_LAND_MERGE:
        raise RecordError(f"gate: {_quote(gate)} is not one of: {', '.join(GATES)}")
    if plan["workstreams"]:
        return list(LAND_MERGE_REPLIES_WITH_WORKSTREAM)
    return list(LAND_MERGE_REPLIES)


def _check_fields(value: object, fields: tuple[str, ...], where: str) -> dict:
    """Require exactly ``fields``: a field no one knows is one no one shows."""
    if not isinstance(value, dict):
        raise RecordError(f"{where}: must be an object")
    missing = [field for field in fields if field not in value]
    unknown = [_quote(field) for field in value if field not in fields]
    if missing:
        raise RecordError(f"{where}: missing {', '.join(missing)}")
    if unknown:
        raise RecordError(f"{where}: unknown field {', '.join(unknown[:3])}")
    return value


def _check_text(value: object, where: str) -> str:
    """Require non-empty text with no characters a reader cannot see."""
    if not isinstance(value, str) or not value.strip():
        raise RecordError(f"{where}: must be non-empty text")
    previous = ""
    for char in value:
        if _is_hidden(char, previous):
            raise RecordError(f"{where}: hidden character U+{ord(char):04X}")
        previous = char
    return value


def _is_hidden(char: str, previous: str) -> bool:
    if char in "\n\t":
        return False
    if char == _EMOJI_SELECTOR and previous:  # as in a warning sign emoji
        is_symbol = unicodedata.category(previous) == "So"
        return not (is_symbol or previous in _EMOJI_BASES)
    if unicodedata.category(char) in _HIDDEN_CATEGORIES:
        return True
    return bool(_BLANK_RE.match(char))


def _check_list(value: object, where: str) -> list:
    if not isinstance(value, list):
        raise RecordError(f"{where}: must be a list")
    return value


def _check_text_list(value: object, where: str) -> list[str]:
    return [
        _check_text(item, f"{where}[{index}]")
        for index, item in enumerate(_check_list(value, where))
    ]


def _check_match(value: object, pattern: re.Pattern[str], where: str) -> str:
    if not isinstance(value, str) or not pattern.fullmatch(value):
        raise RecordError(f"{where}: {_quote(value)} is not valid")
    return value


def _plain(text: str) -> str:
    """Undo line wrapping and table escaping, keeping paragraphs apart."""
    paragraphs = re.split(r"\n[ \t]*\n", text.replace("\\|", "|"))
    return "\n".join(" ".join(part.split()) for part in paragraphs).strip()


def _split_quote(line: str) -> tuple[str, str]:
    """Split a line into its leading blockquote markers and the rest."""
    match = re.match(r"[ \t]*(?:>(?!=)[ \t]?)*", line)
    end = match.end() if match and ">" in match[0] else 0
    return line[:end], line[end:]


def _unquote(text: str) -> str:
    """Drop blockquote markers; a quote starts a new paragraph."""
    lines: list[str] = []
    was_quoted = False
    for line in text.split("\n"):
        markers, rest = _split_quote(line)
        if markers and not was_quoted:
            lines.append("")
        was_quoted = bool(markers)
        lines.append(rest)
    return "\n".join(lines)


def _shows(text: str, value: str) -> bool:
    """True if ``text`` contains ``value`` whole, not as part of a longer name.

    ``_value_`` and ``__value__`` count, and so does a value that names a
    Markdown file. A line that starts with ``>`` is read both as a quote and as
    written.
    """
    name = re.escape(_plain(value))
    pattern = re.compile(rf"{_BEFORE}(?:`{{0,2}}{name}(?:\.md)?|(__?){name}\1){_AFTER}")
    return any(pattern.search(_plain(form)) for form in (text, _unquote(text)))


def _shows_command(text: str, command: str) -> bool:
    """True if ``text`` has ``command`` exactly, as a whole line or code span."""
    continued = False
    for line in text.split("\n"):
        _, rest = _split_quote(line)
        rest = rest.strip()
        candidates = [match[2].strip() for match in _CODE_SPAN_RE.finditer(rest)]
        if rest.startswith("|"):  # a table row, where \| stands for |
            candidates = [item.replace("\\|", "|") for item in candidates]
        else:
            candidates.append(rest)
        if command in candidates and not continued:
            return True
        continued = rest.endswith("\\")
    return False


def _check_plan(plan: object, *, repository: str, pr: int, head_sha: str) -> None:
    plan = _check_fields(plan, PLAN_FIELDS, "plan")
    text = _check_text(plan["text"], "plan.text")

    # (where, value) for everything the presented text has to contain.
    shown: list[tuple[str, str]] = []
    shown_commands: list[tuple[str, str]] = []

    command = _check_text(plan["merge_command"], "plan.merge_command")
    url = f"https://github.com/{repository}/pull/{pr}"
    allowed = [
        f"lrh vcs merge {url} --{mode} --match-head-commit {head_sha}"
        for mode in ("merge", "squash", "rebase")
    ]
    if command not in allowed:
        raise RecordError(
            "plan.merge_command: must be `lrh vcs merge <pr-url> "
            "--merge|--squash|--rebase --match-head-commit <head_sha>` for this "
            "record's pull request and head"
        )
    shown_commands.append(("plan.merge_command", command))

    for field, target in (
        ("deferred_threads", shown),
        ("proposals", shown),
        ("commands", shown_commands),
    ):
        for index, item in enumerate(_check_text_list(plan[field], f"plan.{field}")):
            target.append((f"plan.{field}[{index}]", item))

    records = _check_list(plan["execution_records"], "plan.execution_records")
    for index, record in enumerate(records):
        where = f"plan.execution_records[{index}]"
        _check_fields(record, ("execution_id", "action", "session_transcript"), where)
        if record["action"] not in RECORD_ACTIONS:
            raise RecordError(
                f"{where}.action: must be one of: {', '.join(RECORD_ACTIONS)}"
            )
        for field in ("execution_id", "session_transcript"):
            value = _check_text(record[field], f"{where}.{field}")
            shown.append((f"{where}.{field}", value))

    work_items = _check_list(plan["work_items"], "plan.work_items")
    for index, item in enumerate(work_items):
        where = f"plan.work_items[{index}]"
        _check_fields(item, ("id", "resolution"), where)
        shown.append((f"{where}.id", _check_match(item["id"], _ID_RE, f"{where}.id")))
        resolution = item["resolution"]
        if resolution is None or (
            isinstance(resolution, str) and not resolution.strip()
        ):
            raise UnsettledInputError(f"{where}.resolution: not stated yet")
        _check_text(resolution, f"{where}.resolution")
        shown.append((f"{where}.resolution", resolution))

    updates = _check_list(plan["blocked_updates"], "plan.blocked_updates")
    for index, item in enumerate(updates):
        where = f"plan.blocked_updates[{index}]"
        _check_fields(item, ("id", "blocked_reason"), where)
        shown.append((f"{where}.id", _check_match(item["id"], _ID_RE, f"{where}.id")))
        if item["blocked_reason"] is not None:  # null clears the blocker
            reason = _check_text(item["blocked_reason"], f"{where}.blocked_reason")
            shown.append((f"{where}.blocked_reason", reason))

    workstreams = _check_list(plan["workstreams"], "plan.workstreams")
    for index, item in enumerate(workstreams):
        where = f"plan.workstreams[{index}]"
        _check_fields(item, ("id", "exit_criteria"), where)
        shown.append((f"{where}.id", _check_match(item["id"], _ID_RE, f"{where}.id")))
        criteria = _check_text_list(item["exit_criteria"], f"{where}.exit_criteria")
        if not criteria:
            raise RecordError(f"{where}.exit_criteria: must not be empty")
        shown.extend(
            (f"{where}.exit_criteria[{number}]", criterion)
            for number, criterion in enumerate(criteria)
        )

    if plan["proposals"] and not workstreams:
        # Step 6 adopts a proposal only with a workstream closeout, whose
        # criteria the maintainer accepts by name.
        raise RecordError("plan.proposals: needs a workstream closeout")

    for where, value in shown:
        if not _shows(text, value):
            raise RecordError(f"{where}: plan.text does not show {_quote(value)}")
    for where, value in shown_commands:
        if not _shows_command(text, value):
            raise RecordError(
                f"{where}: plan.text does not show {_quote(value)} as a whole line "
                "or code span"
            )


def _check_common(data: dict[str, typing.Any]) -> None:
    """Check the fields a publish request and a record share."""
    repository = _check_match(data["repository"], _REPOSITORY_RE, "repository")
    pr = data["pr"]
    if not isinstance(pr, int) or isinstance(pr, bool) or pr < 1:
        raise RecordError(f"pr: {_quote(pr)} is not a pull request number")
    head_sha = _check_match(data["head_sha"], _HEAD_SHA_RE, "head_sha")
    if data["gate"] not in GATES:
        raise RecordError(
            f"gate: {_quote(data['gate'])} is not one of: {', '.join(GATES)}"
        )
    _check_match(data["session_id"], _SESSION_ID_RE, "session_id")
    _check_text(data["question"], "question")
    _check_plan(data["plan"], repository=repository, pr=pr, head_sha=head_sha)


def _parse_timestamp(value: object, where: str) -> datetime.datetime:
    try:
        parsed = datetime.datetime.strptime(str(value), _TIMESTAMP_FORMAT)
    except ValueError as err:
        raise RecordError(
            f"{where}: {_quote(value)} is not YYYY-MM-DDTHH:MM:SSZ"
        ) from err
    if parsed.strftime(_TIMESTAMP_FORMAT) != value:
        raise RecordError(f"{where}: {_quote(value)} is not YYYY-MM-DDTHH:MM:SSZ")
    return parsed.replace(tzinfo=datetime.timezone.utc)


def validate_record(data: object) -> dict[str, typing.Any]:
    """Return ``data`` as a record, or raise :class:`RecordError`.

    This checks a record against itself only: its shape, its plan hash and its
    replies. It says nothing about whether the plan is still current.
    """
    record = _check_fields(data, RECORD_FIELDS, "record")
    if record["schema"] != SCHEMA:
        raise RecordError(f"schema: must be {SCHEMA!r}")
    version = record["schema_version"]
    if type(version) is not int or version != SCHEMA_VERSION:
        raise RecordError(f"schema_version: must be {SCHEMA_VERSION}")
    _check_common(record)
    if record["plan_hash"] != plan_hash(record["plan"]):
        raise RecordError("plan_hash: does not match the plan")
    if record["valid_replies"] != valid_replies(record["gate"], record["plan"]):
        raise RecordError("valid_replies: not the replies this gate declares")
    nonce = _check_match(record["nonce"], _NONCE_RE, "nonce")
    created = _parse_timestamp(record["created_at"], "created_at")
    expires = _parse_timestamp(record["expires_at"], "expires_at")
    if not datetime.timedelta(0) < expires - created <= MAX_TTL:
        raise RecordError("expires_at: must be within 24 hours after created_at")
    if record["id"] != _record_id(created, nonce):
        raise RecordError("id: does not match created_at and nonce")
    return record


# ---------------------------------------------------------------------------
# Reading and writing
# ---------------------------------------------------------------------------


def gates_dir(environ: collections.abc.Mapping[str, str]) -> pathlib.Path:
    """Return the user-level directory that holds question records."""
    return paths.xdg_state_path(dict(environ)) / "gates"


def _record_id(created: datetime.datetime, nonce: str) -> str:
    return f"gq-{created.strftime('%Y%m%dT%H%M%SZ')}-{nonce[:12]}"


def parse_json(text: str) -> typing.Any:
    """Parse JSON, refusing duplicate object keys."""

    def unique(pairs: list[tuple[str, typing.Any]]) -> dict[str, typing.Any]:
        result = dict(pairs)
        if len(result) != len(pairs):
            raise RecordError("not valid JSON: duplicate object key")
        return result

    try:
        return json.loads(text, object_pairs_hook=unique)
    except RecordError:
        raise
    except (ValueError, RecursionError) as err:
        raise RecordError(f"not valid JSON: {err}") from err


def build_record(
    request: object,
    *,
    now: datetime.datetime,
    ttl: datetime.timedelta = DEFAULT_TTL,
    nonce: str | None = None,
) -> dict[str, typing.Any]:
    """Build a valid record from a publish request.

    Raises:
        UnsettledInputError: The gate still needs an input.
        RecordError: The request breaks the schema.
    """
    data = _check_fields(request, REQUEST_FIELDS, "request")
    unsettled = _check_text_list(data["unsettled"], "unsettled")
    if unsettled:
        raise UnsettledInputError(f"unsettled: {'; '.join(unsettled)}")
    _check_common(data)
    created = now.astimezone(datetime.timezone.utc).replace(microsecond=0)
    nonce = nonce or secrets.token_hex(16)
    return validate_record(
        {
            "schema": SCHEMA,
            "schema_version": SCHEMA_VERSION,
            "id": _record_id(created, nonce),
            "repository": data["repository"],
            "pr": data["pr"],
            "head_sha": data["head_sha"],
            "gate": data["gate"],
            "session_id": data["session_id"],
            "question": data["question"],
            "plan": data["plan"],
            "plan_hash": plan_hash(data["plan"]),
            "valid_replies": valid_replies(data["gate"], data["plan"]),
            "nonce": nonce,
            "created_at": created.strftime(_TIMESTAMP_FORMAT),
            "expires_at": (created + ttl).strftime(_TIMESTAMP_FORMAT),
        }
    )


def publish(
    request: object,
    *,
    directory: pathlib.Path,
    now: datetime.datetime,
    ttl: datetime.timedelta = DEFAULT_TTL,
) -> Published:
    """Build a record from ``request`` and write it atomically."""
    record = build_record(request, now=now, ttl=ttl)
    path = directory / f"{record['id']}.json"
    try:
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        # The temporary file is created 0600 and keeps that mode.
        atomic_write.atomic_write(path, json.dumps(record, indent=2) + "\n")
    except OSError as err:
        raise RecordError(f"could not write {path}: {err}") from err
    return Published(record=record, path=path)


def load_record(path: pathlib.Path) -> dict[str, typing.Any]:
    """Read and validate one record file."""
    try:
        # O_NONBLOCK, so that opening a named pipe cannot wait for a writer.
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            os.close(descriptor)
            raise RecordError(f"could not read {path}: not a regular file")
        with open(descriptor, encoding="utf-8") as handle:
            text = handle.read()
    except (OSError, UnicodeDecodeError) as err:
        raise RecordError(f"could not read {path}: {err}") from err
    record = validate_record(parse_json(text))
    if path.name != f"{record['id']}.json":
        raise RecordError("id: does not match the file name")
    return record


def list_pending(directory: pathlib.Path, *, now: datetime.datetime) -> Listing:
    """Read the unexpired records in ``directory``. Changes nothing."""
    try:
        files = [path for path in directory.iterdir() if path.suffix == ".json"]
    except FileNotFoundError:
        files = []
    except OSError as err:
        raise RecordError(f"could not read {directory}: {err}") from err
    pending: list[dict[str, typing.Any]] = []
    invalid: list[tuple[pathlib.Path, str]] = []
    expired = 0
    for path in sorted(files):
        if not is_record_id(path.stem):
            continue  # another file kept here, such as an answer
        try:
            record = load_record(path)
        except RecordError as err:
            invalid.append((path, str(err)))
            continue
        if _parse_timestamp(record["created_at"], "created_at") > now:
            invalid.append((path, "created_at: is in the future"))
        elif _parse_timestamp(record["expires_at"], "expires_at") <= now:
            expired += 1
        else:
            pending.append(record)
    return Listing(pending=pending, expired=expired, invalid=invalid)


def summary(record: dict[str, typing.Any]) -> dict[str, typing.Any]:
    """Return the fields ``lrh approval list`` shows."""
    fields = ("id", "repository", "pr", "gate", "created_at", "expires_at")
    return {field: record[field] for field in fields}

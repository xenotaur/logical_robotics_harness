"""Single-read status view over `project/config/chain-defaults.yaml`.

Backs `lrh chain-defaults status` / the `/lrh-config-gates` skill: reads the
profile file, the local git-config skip-consent hash, and the
`gate_staleness` staleness result together, in one structured call, instead
of the several separate manual reads (`git config --get`, hashing the file,
`lrh chain-defaults check-staleness`, reading the raw YAML) this session's
own `WI-SKILLS-LRH-CONFIG-GATES` was filed to replace.

Only the 4 fields `chain-defaults.md` documents as human-decidable are
reported as configurable; `closeout_with_merge` is reported read-only, per
`chain-defaults.md:40-46` -- it is the shipped, unconditional `/lrh-land`
merge+closeout behavior, not a toggle any gate branches on.
"""

from __future__ import annotations

import dataclasses
import datetime
import hashlib
import importlib.metadata
import json
import os
import pathlib
import re
import subprocess

import yaml

import lrh
from lrh import gate_staleness
from lrh import version as lrh_version

#: Path to the chain-defaults profile, relative to the project root.
CHAIN_DEFAULTS_PATH = "project/config/chain-defaults.yaml"

#: The git-config key `skip_if_opted_in` consent is stored under: the
#: `policy_hash` of the profile (`DEC-CHAIN-DEFAULTS-CONSENT-POLICY-BINDING`).
CONSENT_HASH_CONFIG_KEY = "lrh.chainDefaults.skipConsentPolicyHash"

#: The earlier key, which held the profile's git blob hash. It never makes
#: consent valid; it is read only to tell the user that one regrant is needed.
LEGACY_CONSENT_HASH_CONFIG_KEY = "lrh.chainDefaults.skipConsentHash"

#: The confirmation stamp: the only profile fields `policy_hash` leaves out.
STAMP_FIELDS = ("confirmed_commit", "confirmed_at")

#: The 4 fields `chain-defaults.md` documents as human-decidable.
HUMAN_DECIDABLE_FIELDS = (
    "chain_init_confirmation",
    "confirm_fixes_batch",
    "completion_condition",
    "stop_work_condition",
)

#: Documented read-only per `chain-defaults.md:40-46` -- the shipped,
#: unconditional `/lrh-land` merge+closeout behavior, never a toggle.
READ_ONLY_FIELD = "closeout_with_merge"


#: The `lrh chain-defaults` subcommands this CLI provides. Installed skills
#: name these subcommands; a skill that names one missing here was written for
#: a newer CLI than the one running.
CLI_CAPABILITIES = ("check-staleness", "status", "restamp", "grant-consent")


def coverage_payload(project_root: pathlib.Path) -> dict | None:
    """Which installations the check verifies, and which it does not.

    `verification_scope` is `"configured_targets_only"` unless no LRH skill
    installation exists outside the watch set; callers must not read a clean
    staleness result as covering the `unwatched_installations`.
    """
    coverage = gate_staleness.describe_watch_coverage(project_root)
    if coverage is None:
        return None

    def ref(r: gate_staleness.InstallationRef) -> dict:
        return {"target": r.target, "scope": r.scope, "skills_dir": str(r.skills_dir)}

    return {
        "targets_from_project_config": coverage.configured,
        "watched_installations": [ref(r) for r in coverage.watched],
        "unwatched_installations": [ref(r) for r in coverage.unwatched],
        "verification_scope": (
            "all_installations"
            if coverage.all_installations_verified
            else "configured_targets_only"
        ),
    }


def coverage_lines(payload: dict | None, indent: str = "  ") -> list[str]:
    """Human-readable coverage lines; empty when there is nothing to say."""
    if payload is None:
        return []
    origin = (
        "project/agent_skills.yaml"
        if payload["targets_from_project_config"]
        else "defaults (no project/agent_skills.yaml targets)"
    )
    watched = ", ".join(
        f"{r['target']} ({r['skills_dir']})" for r in payload["watched_installations"]
    )
    lines = [f"{indent}watched installations [{origin}]: {watched}"]
    if payload["unwatched_installations"]:
        unwatched = ", ".join(
            f"{r['target']} ({r['skills_dir']})"
            for r in payload["unwatched_installations"]
        )
        lines.append(
            f"{indent}NOT watched, but LRH skills are installed there: {unwatched}"
        )
        lines.append(
            f"{indent}A clean result covers only the watched installations, not "
            "all installations. To watch the others, list them under `targets:` "
            "in project/agent_skills.yaml (/lrh-config-skills)."
        )
    return lines


#: The package's own distribution name, and the pre-rename name it shipped
#: under. A leftover distribution under the old name can still be discovered
#: (its dist-info, or a stale `*.egg-info` on the editable source path) and
#: report a different version than the running CLI.
_LEGACY_DISTRIBUTION_NAMES = ("logical-robotics-harness",)


def legacy_distributions() -> list[dict]:
    """Other discoverable distributions that also claim to be this package.

    Reports each with its version and metadata path so a conflicting
    `importlib.metadata.version("logical-robotics-harness")` is explainable
    without guessing. Read-only: it never suggests deleting anything blindly
    (a legacy dist-info's RECORD can list the shared `bin/lrh` script).
    """
    found: list[dict] = []
    for dist in importlib.metadata.distributions():
        name = (dist.metadata["Name"] or "").lower().replace("_", "-")
        if name in _LEGACY_DISTRIBUTION_NAMES:
            found.append(
                {
                    "name": name,
                    "version": dist.version,
                    "path": str(getattr(dist, "_path", "")),
                }
            )
    return found


def cli_provenance() -> dict:
    """Which CLI is answering: version, import path, and `chain-defaults`
    capabilities, so a skill/CLI mismatch is diagnosable from one read."""
    return {
        "version": lrh_version.format_cli_version(),
        "module_path": str(pathlib.Path(lrh.__file__).resolve().parent),
        "chain_defaults_capabilities": list(CLI_CAPABILITIES),
        "legacy_distributions": legacy_distributions(),
    }


def capability_mismatch_hint() -> str:
    """Guidance appended to an unknown `chain-defaults` subcommand error."""
    info = cli_provenance()
    return (
        f"this CLI ({info['version']}, {info['module_path']}) provides "
        f"chain-defaults subcommands: {', '.join(CLI_CAPABILITIES)}. If an "
        "installed skill told you to run a subcommand not listed, the CLI is "
        "likely older than the installed skills (or a different `lrh` is first "
        "on PATH). Check `which -a lrh` and `lrh --version`, reinstall the CLI "
        "from the same checkout the skills were installed from, then retry. "
        "This does not mean any gate file changed."
    )


class ChainDefaultsStatusError(RuntimeError):
    """Raised when the status read itself cannot be completed."""


@dataclasses.dataclass(frozen=True)
class ConsentStatus:
    #: The hash currently recorded in local git config, or None if unset.
    stored_hash: str | None
    #: The `policy_hash` of the on-disk chain-defaults.yaml.
    current_hash: str
    #: True iff stored_hash is set and matches current_hash exactly.
    valid: bool
    #: True when the earlier blob-hash key is still set. It does not count as
    #: consent, and it is left alone once consent is granted under the new key.
    legacy_hash_present: bool = False


@dataclasses.dataclass(frozen=True)
class ChainDefaultsStatus:
    profile_exists: bool
    fields: dict[str, object]
    read_only_fields: dict[str, object]
    consent: ConsentStatus
    #: None when confirmed_commit is null/absent -- first-encounter case,
    #: no staleness check applies yet.
    staleness: gate_staleness.StalenessResult | None
    staleness_error: str | None
    #: Which installations the staleness check watches vs. leaves unwatched
    #: (see `coverage_payload`); None for the harness repo or unresolved targets.
    coverage: dict | None = None
    #: Whether the invoking agent's installation is watched; None when the
    #: caller did not ask, which is distinct from `invoker.watched is None`.
    invoker: gate_staleness.InvokerCheck | None = None


def _run_git(
    args: list[str], project_root: pathlib.Path, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            ["git", *args],
            cwd=project_root,
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )
    except OSError as err:
        raise ChainDefaultsStatusError(f"failed to invoke git: {err}") from err


def _run_local_config(
    args: list[str], project_root: pathlib.Path
) -> subprocess.CompletedProcess:
    """Run `git config --local` on the clone that contains `project_root`."""
    # An inherited GIT_DIR (set inside git hooks) would name another clone.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return _run_git(["config", "--local", *args], project_root, env=env)


def _read_local_config(project_root: pathlib.Path, key: str) -> str | None:
    result = _run_local_config(["--get", key], project_root)
    if result.returncode != 0:
        return None
    return result.stdout.strip() or None


def read_consent_hash(project_root: pathlib.Path) -> str | None:
    """Read the locally stored skip-consent hash, or None if unset.

    Deliberately `--local`, not `--worktree`: per this session's own
    empirical verification, `git config --local` is shared across every
    worktree of the *same* clone (the common `.git/config`) but never
    shared across independent clones -- see the module docstring and
    `chain-defaults.md`'s per-clone scope note.
    """
    return _read_local_config(project_root, CONSENT_HASH_CONFIG_KEY)


def _json_scalar(value: object) -> str:
    """Serialize the YAML date types `json` cannot; refuse anything else."""
    if isinstance(value, (datetime.datetime, datetime.date)):
        return value.isoformat()
    raise TypeError(f"unsupported value of type {type(value).__name__}")


def policy_hash(profile: dict) -> str:
    """Hash every field of the loaded profile except the confirmation stamp.

    Skip consent is bound to this, so a re-stamp, a comment or a reordering
    leaves consent valid, while a change to any other field -- including one
    this CLI does not know about -- invalidates it.
    """
    policy = {key: value for key, value in profile.items() if key not in STAMP_FIELDS}
    try:
        encoded = json.dumps(policy, sort_keys=True, default=_json_scalar)
    except (TypeError, ValueError) as err:
        raise ChainDefaultsStatusError(
            f"{CHAIN_DEFAULTS_PATH} cannot be hashed: {err}"
        ) from err
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def grant_consent(project_root: pathlib.Path) -> str:
    """Record skip consent for the profile under `project_root`.

    Writes the `policy_hash` to the local git config of the clone that
    contains `project_root`, and returns it. Raises, with nothing written,
    when the profile is missing or invalid. Run only after the human has
    separately and explicitly agreed to skip mode for these values.
    """
    profile = load_profile(project_root)
    if profile is None:
        raise ChainDefaultsStatusError(
            f"{CHAIN_DEFAULTS_PATH} does not exist under {project_root}; "
            "nothing was written"
        )
    granted = policy_hash(profile)
    result = _run_local_config(
        ["--replace-all", CONSENT_HASH_CONFIG_KEY, granted], project_root
    )
    if result.returncode != 0:
        raise ChainDefaultsStatusError(
            f"could not write {CONSENT_HASH_CONFIG_KEY} to the local git config: "
            f"{result.stderr.strip()}"
        )
    return granted


def format_grant_json(project_root: pathlib.Path, granted: str) -> str:
    return json.dumps(
        {
            "granted": True,
            "project_root": str(project_root),
            "config_key": CONSENT_HASH_CONFIG_KEY,
            "policy_hash": granted,
        },
        indent=2,
    )


def format_grant_text(project_root: pathlib.Path, granted: str) -> str:
    return "\n".join(
        [
            f"Skip consent granted for the clone that contains {project_root}:",
            f"  {CONSENT_HASH_CONFIG_KEY}: {granted}",
            "It covers the profile's current policy values. A re-stamp keeps it; "
            "changing any other field invalidates it.",
        ]
    )


def load_profile(project_root: pathlib.Path) -> dict | None:
    """Load and parse chain-defaults.yaml, or None if it does not exist."""
    path = project_root / CHAIN_DEFAULTS_PATH
    if not path.exists():
        return None
    try:
        data = yaml.safe_load(path.read_text())
    except (OSError, UnicodeDecodeError) as err:
        raise ChainDefaultsStatusError(
            f"{CHAIN_DEFAULTS_PATH} cannot be read: {err}"
        ) from err
    except yaml.YAMLError as err:
        raise ChainDefaultsStatusError(
            f"{CHAIN_DEFAULTS_PATH} is not valid YAML: {err}"
        ) from err
    if not isinstance(data, dict):
        raise ChainDefaultsStatusError(
            f"{CHAIN_DEFAULTS_PATH} did not parse to a mapping"
        )
    return data


def compute_status(
    project_root: pathlib.Path,
    head: str = "HEAD",
    invoker: str | None = None,
    invoker_scope: str = "user",
    invoker_skills_dir: pathlib.Path | None = None,
) -> ChainDefaultsStatus:
    """Compute the full status view in one read.

    With `invoker` (an agent target name), also report whether the
    installation that agent is running skills from is watched; see
    `gate_staleness.check_invoker`.

    Fails safe on every unknown-shape input -- a missing file, a missing
    field, or a missing `confirmed_commit` is reported as an absent/None
    value in the result, never raised, so a caller (e.g. the
    `/lrh-config-gates` skill) can present "not yet configured" state
    instead of crashing. Only a git invocation failure or malformed YAML
    raises `ChainDefaultsStatusError`.
    """
    profile = load_profile(project_root)
    profile_exists = profile is not None
    profile = profile or {}

    fields = {name: profile.get(name) for name in HUMAN_DECIDABLE_FIELDS}
    read_only_fields = {READ_ONLY_FIELD: profile.get(READ_ONLY_FIELD)}

    current_hash = policy_hash(profile) if profile_exists else ""
    stored_hash = read_consent_hash(project_root)
    consent = ConsentStatus(
        stored_hash=stored_hash,
        current_hash=current_hash,
        valid=bool(
            profile_exists and stored_hash is not None and stored_hash == current_hash
        ),
        legacy_hash_present=(
            _read_local_config(project_root, LEGACY_CONSENT_HASH_CONFIG_KEY) is not None
        ),
    )

    confirmed_commit = profile.get("confirmed_commit")
    staleness: gate_staleness.StalenessResult | None = None
    staleness_error: str | None = None
    if confirmed_commit:
        try:
            staleness = gate_staleness.check_gate_staleness(
                project_root=project_root,
                confirmed_commit=confirmed_commit,
                head=head,
                confirmed_at=profile.get("confirmed_at"),
            )
        except gate_staleness.GateStalenessError as err:
            staleness_error = str(err)
    else:
        staleness_error = (
            "confirmed_commit is null/absent -- no prior confirmation on record"
        )

    return ChainDefaultsStatus(
        profile_exists=profile_exists,
        fields=fields,
        read_only_fields=read_only_fields,
        consent=consent,
        staleness=staleness,
        staleness_error=staleness_error,
        coverage=coverage_payload(project_root),
        invoker=(
            gate_staleness.check_invoker(
                project_root,
                target=invoker,
                scope=invoker_scope,
                skills_dir=invoker_skills_dir,
            )
            if invoker is not None
            else None
        ),
    )


def invoker_payload(check: gate_staleness.InvokerCheck | None) -> dict:
    """The invoker keys for JSON output; empty when no invoker was given."""
    if check is None:
        return {}
    return {
        "invoker_watched": check.watched,
        "invoker": {
            "target": check.target,
            "scope": check.scope,
            "skills_dir": (
                str(check.skills_dir) if check.skills_dir is not None else None
            ),
            "reason": check.reason,
        },
    }


def invoker_lines(check: gate_staleness.InvokerCheck | None) -> list[str]:
    """Human-readable invoker lines; empty when no invoker was given."""
    if check is None:
        return []
    value = "null" if check.watched is None else str(check.watched).lower()
    return [
        f"Invoker ({check.target}):",
        f"  invoker_watched: {value} ({check.reason})",
    ]


def format_json(status: ChainDefaultsStatus) -> str:
    return json.dumps(
        {
            "profile_exists": status.profile_exists,
            "fields": status.fields,
            "read_only_fields": status.read_only_fields,
            "consent": {
                "stored_hash": status.consent.stored_hash,
                "current_hash": status.consent.current_hash,
                "valid": status.consent.valid,
                "legacy_hash_present": status.consent.legacy_hash_present,
            },
            "staleness": (
                {
                    "confirmed_commit": status.staleness.confirmed_commit,
                    "head": status.staleness.head,
                    "stale": status.staleness.stale,
                    "files": [
                        {
                            "path": f.path,
                            "stale": f.stale,
                            "reason": f.reason,
                            "category": f.category,
                        }
                        for f in status.staleness.files
                    ],
                }
                if status.staleness is not None
                else None
            ),
            "staleness_error": status.staleness_error,
            "coverage": status.coverage,
            **invoker_payload(status.invoker),
            "cli": cli_provenance(),
        },
        indent=2,
    )


def format_text(status: ChainDefaultsStatus) -> str:
    lines: list[str] = []
    if not status.profile_exists:
        lines.append(f"{CHAIN_DEFAULTS_PATH}: does not exist")
        lines.extend(invoker_lines(status.invoker))
        return "\n".join(lines)

    lines.append("Human-decidable fields:")
    for name in HUMAN_DECIDABLE_FIELDS:
        lines.append(f"  {name}: {status.fields[name]!r}")
    lines.append("Read-only fields (not a user-facing toggle):")
    lines.append(f"  {READ_ONLY_FIELD}: {status.read_only_fields[READ_ONLY_FIELD]!r}")

    lines.append("Consent (skip_if_opted_in, per-clone scope):")
    lines.append(f"  stored_hash: {status.consent.stored_hash}")
    lines.append(f"  current_hash: {status.consent.current_hash}")
    lines.append(f"  valid: {status.consent.valid}")
    if status.consent.legacy_hash_present and status.consent.stored_hash is None:
        lines.append(
            "  note: consent from an earlier version "
            f"({LEGACY_CONSENT_HASH_CONFIG_KEY}) is present and no longer "
            "counts; grant it once more with /lrh-config-gates to keep using skip mode"
        )

    lines.append("Staleness:")
    if status.staleness is not None:
        lines.append(f"  stale: {status.staleness.stale}")
        if status.staleness.stale:
            for stale_file in status.staleness.stale_files:
                lines.append(f"    - {stale_file.path}: {stale_file.reason}")
            for step in gate_staleness.distinct_next_steps(
                status.staleness.stale_files
            ):
                lines.append(f"  next step: {step}")
    else:
        lines.append(f"  unavailable: {status.staleness_error}")
    lines.extend(coverage_lines(status.coverage))
    lines.extend(invoker_lines(status.invoker))
    legacy = legacy_distributions()
    if legacy:
        found = ", ".join(f"{d['name']} {d['version']} ({d['path']})" for d in legacy)
        lines.append(
            f"Warning: legacy distribution metadata also found: {found}. It does "
            "not affect which code runs, but can report a conflicting version; "
            "see docs/how-to/keep-skills-up-to-date.md (Legacy distribution "
            "metadata)."
        )

    return "\n".join(lines)


@dataclasses.dataclass(frozen=True)
class RestampPlan:
    """Everything `lrh chain-defaults restamp` would write, computed up front.

    `--dry-run` prints this; the real run writes exactly this, so the
    preview and the write cannot diverge.
    """

    #: The profile's `confirmed_commit` before the re-stamp, or None.
    previous_confirmed_commit: str | None
    #: The staleness result being cleared (the stale-files payload the
    #: human must have been shown), or None with `staleness_error` set.
    staleness: gate_staleness.StalenessResult | None
    staleness_error: str | None
    fingerprint_plan: gate_staleness.FingerprintPlan
    #: Full SHA of HEAD, written to both the profile and the store.
    new_confirmed_commit: str
    #: Canonical `confirmed_at`, written to both the profile and the store.
    new_confirmed_at: str
    #: Watched vs. unwatched installations; informational, not part of `digest`.
    coverage: dict | None = None

    @property
    def digest(self) -> str:
        """A hash of everything the human is asked to approve.

        Covers the stale-files payload, every fingerprint entry (name,
        comparison, hash), and the previous and new `confirmed_commit`. It
        deliberately excludes `confirmed_at` -- the time of the real run
        always differs from the preview's. `restamp --expect-digest`
        refuses when the plan it is about to write no longer matches the
        previewed one.
        """
        payload = {
            "previous_confirmed_commit": self.previous_confirmed_commit,
            "new_confirmed_commit": self.new_confirmed_commit,
            "stale_files": (
                [[f.path, f.reason] for f in self.staleness.stale_files]
                if self.staleness is not None
                else None
            ),
            "staleness_error": self.staleness_error,
            "fingerprints": [
                [e.name, e.comparison, e.fingerprint]
                for e in self.fingerprint_plan.entries
            ],
        }
        encoded = json.dumps(payload, sort_keys=True).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()


def plan_restamp(
    project_root: pathlib.Path,
    head: str = "HEAD",
    now: datetime.datetime | None = None,
) -> RestampPlan:
    """Compute a re-stamp of `confirmed_commit`/`confirmed_at` plus the
    fingerprint store bound to that same stamp, without writing anything.

    Requires the profile file to exist -- the first-encounter "file absent"
    path writes the file first, then re-stamps. Raises
    `ChainDefaultsStatusError` when any watch target is unresolved or any
    installed target file is missing, so a refused re-stamp writes nothing.
    """
    profile = load_profile(project_root)
    if profile is None:
        raise ChainDefaultsStatusError(
            f"{CHAIN_DEFAULTS_PATH} does not exist -- write the profile first, "
            "then re-stamp"
        )
    previous = profile.get("confirmed_commit")
    previous_commit = str(previous) if previous else None

    staleness: gate_staleness.StalenessResult | None = None
    staleness_error: str | None = None
    if previous_commit and previous_commit != "null":
        # A re-stamp clears staleness, so the human must have been shown the
        # stale-files payload. If the check itself can't run there is no
        # payload to show: refuse rather than stamp over an unknown state.
        # Only the explicit first-encounter case below proceeds without one.
        try:
            staleness = gate_staleness.check_gate_staleness(
                project_root=project_root,
                confirmed_commit=previous_commit,
                head=head,
                confirmed_at=profile.get("confirmed_at"),
            )
        except gate_staleness.GateStalenessError as err:
            raise ChainDefaultsStatusError(
                f"refusing to re-stamp: the staleness check failed, so there "
                f"is no stale-files payload to confirm ({err})"
            ) from err
    else:
        staleness_error = (
            "confirmed_commit is null/absent -- no prior confirmation on record"
        )

    try:
        targets = gate_staleness.resolve_watch_targets(project_root)
        existing = gate_staleness.load_fingerprint_store(project_root)
        fingerprint_plan = gate_staleness.plan_fingerprints(
            targets, existing.fingerprints if existing else None
        )
    except gate_staleness.GateStalenessError as err:
        raise ChainDefaultsStatusError(f"refusing to re-stamp: {err}") from err

    result = _run_git(["rev-parse", "--verify", f"{head}^{{commit}}"], project_root)
    if result.returncode != 0:
        raise ChainDefaultsStatusError(
            f"could not resolve {head}: {result.stderr.strip()}"
        )
    moment = now or datetime.datetime.now(datetime.timezone.utc)
    try:
        new_at = gate_staleness.canonical_confirmed_at(moment.replace(microsecond=0))
    except gate_staleness.GateStalenessError as err:
        raise ChainDefaultsStatusError(str(err)) from err

    new_commit = result.stdout.strip()
    if new_commit == previous_commit and new_at == _profile_confirmed_at(profile):
        raise ChainDefaultsStatusError(
            "refusing to re-stamp: the new stamp is identical to the current "
            "one (same commit, same second), so it would neither record a new "
            "confirmation nor invalidate consent -- retry in a moment"
        )

    return RestampPlan(
        previous_confirmed_commit=previous_commit,
        staleness=staleness,
        staleness_error=staleness_error,
        fingerprint_plan=fingerprint_plan,
        new_confirmed_commit=new_commit,
        new_confirmed_at=new_at,
        coverage=coverage_payload(project_root),
    )


def _profile_confirmed_at(profile: dict) -> str | None:
    """The profile's `confirmed_at` in canonical form, or None if unusable."""
    try:
        return gate_staleness.canonical_confirmed_at(profile.get("confirmed_at"))
    except gate_staleness.GateStalenessError:
        return None


_CONFIRMED_COMMIT_LINE = re.compile(r"^confirmed_commit:.*$", re.MULTILINE)
_CONFIRMED_AT_LINE = re.compile(r"^confirmed_at:.*$", re.MULTILINE)


def _restamped_profile_text(text: str, commit: str, confirmed_at: str) -> str:
    """Rewrite only the two stamp lines, leaving every other byte unchanged."""
    for pattern, key in (
        (_CONFIRMED_COMMIT_LINE, "confirmed_commit"),
        (_CONFIRMED_AT_LINE, "confirmed_at"),
    ):
        count = len(pattern.findall(text))
        if count != 1:
            raise ChainDefaultsStatusError(
                f"{CHAIN_DEFAULTS_PATH} must have exactly one top-level "
                f"`{key}:` line to re-stamp (found {count})"
            )
    text = _CONFIRMED_COMMIT_LINE.sub(f"confirmed_commit: {commit}", text)
    return _CONFIRMED_AT_LINE.sub(f"confirmed_at: {confirmed_at}", text)


def apply_restamp(
    project_root: pathlib.Path,
    plan: RestampPlan,
    expect_digest: str | None = None,
) -> None:
    """Write the fingerprint store, then the profile's two stamp lines.

    `expect_digest`, when given, must equal `plan.digest` -- the digest the
    human approved from a `--dry-run` preview. A mismatch (an installed
    skill changed, or staleness moved, between preview and apply) refuses
    with nothing written.

    Store first, profile second, both bound to the same stamp. If the
    profile write fails (or the re-stamp is never committed), the store's
    stamp matches no profile and `check_gate_staleness` fails every
    fingerprint-kind target closed.
    """
    if expect_digest is not None and expect_digest != plan.digest:
        raise ChainDefaultsStatusError(
            "refusing to re-stamp: the plan changed since the approved preview "
            f"(expected digest {expect_digest}, now {plan.digest}); re-run "
            "--dry-run and confirm again"
        )
    path = project_root / CHAIN_DEFAULTS_PATH
    try:
        original = path.read_text()
    except OSError as err:
        raise ChainDefaultsStatusError(
            f"cannot read {CHAIN_DEFAULTS_PATH}: {err}"
        ) from err
    updated = _restamped_profile_text(
        original, plan.new_confirmed_commit, plan.new_confirmed_at
    )
    if not plan.fingerprint_plan.nothing_to_do:
        try:
            gate_staleness.write_fingerprint_store(
                project_root,
                gate_staleness.FingerprintStore(
                    confirmed_commit=plan.new_confirmed_commit,
                    confirmed_at=plan.new_confirmed_at,
                    fingerprints=plan.fingerprint_plan.fingerprints,
                ),
            )
        except (gate_staleness.GateStalenessError, OSError) as err:
            raise ChainDefaultsStatusError(
                f"failed to write the fingerprint store: {err}"
            ) from err
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    try:
        tmp_path.write_text(updated)
        os.replace(tmp_path, path)
    except OSError as err:
        raise ChainDefaultsStatusError(
            f"failed to write {CHAIN_DEFAULTS_PATH} after writing the "
            f"fingerprint store ({err}); the store's stamp matches no profile, "
            "so user-scope targets stay fail-closed until a re-stamp succeeds"
        ) from err


def _restamp_payload(plan: RestampPlan, dry_run: bool) -> dict:
    return {
        "dry_run": dry_run,
        "plan_digest": plan.digest,
        "previous_confirmed_commit": plan.previous_confirmed_commit,
        "new_confirmed_commit": plan.new_confirmed_commit,
        "new_confirmed_at": plan.new_confirmed_at,
        "staleness": (
            {
                "stale": plan.staleness.stale,
                "stale_files": [
                    {"path": f.path, "reason": f.reason, "category": f.category}
                    for f in plan.staleness.stale_files
                ],
            }
            if plan.staleness is not None
            else None
        ),
        "staleness_error": plan.staleness_error,
        "coverage": plan.coverage,
        "fingerprints": {
            "nothing_to_do": plan.fingerprint_plan.nothing_to_do,
            "entries": [
                {
                    "name": e.name,
                    "path": str(e.absolute_path) if e.absolute_path else None,
                    "fingerprint": e.fingerprint,
                    "comparison": e.comparison,
                }
                for e in plan.fingerprint_plan.entries
            ],
        },
    }


def format_restamp_json(plan: RestampPlan, dry_run: bool) -> str:
    return json.dumps(_restamp_payload(plan, dry_run), indent=2)


def format_restamp_text(plan: RestampPlan, dry_run: bool) -> str:
    lines = ["Re-stamp (dry run, nothing written):" if dry_run else "Re-stamped:"]
    lines.append(
        f"  confirmed_commit: {plan.previous_confirmed_commit} -> "
        f"{plan.new_confirmed_commit}"
    )
    lines.append(f"  confirmed_at: {plan.new_confirmed_at}")
    lines.append(f"  plan_digest: {plan.digest}")
    lines.append("Stale files being re-confirmed:")
    if plan.staleness is not None:
        if plan.staleness.stale:
            for stale_file in plan.staleness.stale_files:
                lines.append(f"  - {stale_file.path}: {stale_file.reason}")
            for step in gate_staleness.distinct_next_steps(plan.staleness.stale_files):
                lines.append(f"  next step: {step}")
        else:
            lines.append("  (none -- not stale)")
    else:
        lines.append(f"  unavailable: {plan.staleness_error}")
    lines.append("Installations covered by this re-confirmation:")
    lines.extend(coverage_lines(plan.coverage) or ["  (not applicable)"])
    lines.append("Fingerprints (user-scope installed targets):")
    if plan.fingerprint_plan.nothing_to_do:
        lines.append("  nothing to fingerprint")
    else:
        for entry in plan.fingerprint_plan.entries:
            where = f" ({entry.absolute_path})" if entry.absolute_path else ""
            lines.append(f"  - {entry.comparison}: {entry.name}{where}")
        lines.append(
            "  note: only hashes are stored, so a `changed` entry shows that "
            "the content differs, not what changed"
        )
    return "\n".join(lines)

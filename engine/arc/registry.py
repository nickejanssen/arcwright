"""Arc definition registry.

Maps arc ids to arc definition files. The engine itself has no knowledge of
any specific game: which arcs exist, and where their definition JSON lives,
is deployment configuration in ``config/arcs.json``, the same pattern as
``config/routing_table.json`` for model routing. Adding a new game is a
config change, never an engine code change.

Registry file format::

    {
      "arcs": [
        {"id_prefix": "nightcap", "path": "nightcap/arc.json"}
      ]
    }

``id_prefix`` matches any ``arc_id`` that starts with the prefix (arc ids
carry version suffixes, e.g. ``nightcap-v1``). ``path`` is relative to the
repository root. Entries are matched in order; the first match wins.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from engine.arc.models import ArcDefinition

_REPO_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_REGISTRY_PATH = _REPO_ROOT / "config" / "arcs.json"


class ArcRegistryError(Exception):
    """Raised when the arc registry config is missing or malformed."""


@lru_cache(maxsize=1)
def _registry_entries(
    registry_path: Path = DEFAULT_REGISTRY_PATH,
) -> tuple[tuple[str, Path, dict[str, Any]], ...]:
    """Load and validate the registry file into (id_prefix, absolute_path) pairs."""
    try:
        raw = json.loads(registry_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ArcRegistryError(f"Arc registry not found: {registry_path}") from exc
    except json.JSONDecodeError as exc:
        raise ArcRegistryError(
            f"Arc registry is not valid JSON: {registry_path}"
        ) from exc

    arcs = raw.get("arcs")
    if not isinstance(arcs, list) or not arcs:
        raise ArcRegistryError(
            f"Arc registry must contain a non-empty 'arcs' list: {registry_path}"
        )

    entries: list[tuple[str, Path, dict[str, Any]]] = []
    for entry in arcs:
        prefix = entry.get("id_prefix")
        rel_path = entry.get("path")
        if not prefix or not rel_path:
            raise ArcRegistryError(
                f"Each registry entry needs 'id_prefix' and 'path': {entry!r}"
            )
        comparisons = entry.get("mini_game_comparisons", {})
        if not isinstance(comparisons, dict):
            raise ArcRegistryError("mini_game_comparisons must be an object")
        entries.append((prefix, registry_path.parent.parent / rel_path, comparisons))
    return tuple(entries)


def resolve_arc_path(arc_id: str) -> Path | None:
    """Return the arc definition path for ``arc_id``, or None if unregistered."""
    for prefix, path, _ in _registry_entries():
        if arc_id.startswith(prefix):
            return path
    return None


@lru_cache(maxsize=8)
def _load_definition_from_path(arc_path: Path) -> "ArcDefinition":
    from engine.arc.models import ArcDefinition

    return ArcDefinition.model_validate_json(arc_path.read_text(encoding="utf-8"))


def load_arc_definition(arc_id: str) -> "ArcDefinition | None":
    """Load the arc definition registered for ``arc_id``.

    Returns None when no registry entry matches, so callers can decide
    whether an unknown arc is an error (session creation) or a no-op
    (advancing a session type the engine does not manage).
    """
    base_id, separator, comparison = arc_id.partition("+compare=")
    arc_path = resolve_arc_path(base_id)
    if arc_path is None:
        return None
    base = _load_definition_from_path(arc_path)
    if not separator:
        return base
    # Only explicitly registered comparisons can be selected. The session's
    # stored arc id carries the choice through restarts and reconnects.
    for prefix, _, comparisons in _registry_entries():
        if base_id.startswith(prefix):
            variant = comparisons.get(comparison)
            if not isinstance(variant, dict):
                return None
            return _with_comparison(base, variant)
    return None


def _with_comparison(base: "ArcDefinition", variant: dict[str, Any]) -> "ArcDefinition":
    from engine.arc.models import ArcDefinition

    data = base.model_dump(mode="json")
    matches = [
        binding
        for beat in data["beats"]
        for binding in beat.get("mini_games") or []
        if binding["binding_id"] == variant.get("binding_id")
    ]
    if len(matches) != 1:
        raise ArcRegistryError("comparison must select exactly one binding")
    matches[0].update(game_id=variant["game_id"], version=variant["version"])
    return ArcDefinition.model_validate(data)


def default_arc_path() -> Path:
    """Return the default arc definition path.

    Used as the default arc for tooling (e.g. the headless harness) when no
    arc is specified explicitly. Resolves the Imposter Variant arc
    (``nightcap``) explicitly rather than depending on registry order,
    the AW-281 Couch Race arc registration prepends a ``nightcap-couch-race``
    prefix entry, and the default should remain the Imposter Variant until
    an explicit founder decision retargets the harness default (see D-071
    and AW-286).
    """
    path = resolve_arc_path("nightcap")
    if path is None:
        raise ArcRegistryError(
            "default arc 'nightcap' is not registered in config/arcs.json"
        )
    return path

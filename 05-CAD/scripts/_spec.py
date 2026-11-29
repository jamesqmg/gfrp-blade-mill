"""Shared spec loader for every CAD script.

The project rule is that a script reads spec KEYS, never literal values, so
that a changed calculation costs a re-run rather than a remodel. This module is
what makes that cheap, and it enforces two things the rule implies:

  spec("vbelt.driven_sheave_od_mm")  raises if the key is missing or null
  spec(...)                          raises if the key is a status=pending stub

A KeyError here is the correct outcome, not a bug: it means a dimension is being
used that no calculation owns yet.
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
EXPORTS = ROOT / "05-CAD" / "exports" / "parts"
_P = json.loads((ROOT / "02-SPEC" / "params.json").read_text())


def spec(dotted: str, allow_assumed: bool = True) -> float | int | str:
    """Fetch a spec value by dotted path, failing loudly on anything provisional."""
    node = _P
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            raise KeyError(f"spec key '{dotted}' does not exist in params.json")
        node = node[part]
    if isinstance(node, dict):
        if "value" not in node:
            raise KeyError(f"spec key '{dotted}' is a block, not a value")
        status, value = node.get("status", "unknown"), node["value"]
        if value is None:
            raise KeyError(
                f"spec key '{dotted}' is null (status={status}). A calculation "
                f"owns it and has not been done. Do not invent a number.")
        if status == "pending":
            raise KeyError(f"spec key '{dotted}' is status=pending")
        if status == "assumed" and not allow_assumed:
            raise KeyError(f"spec key '{dotted}' is status=assumed, refused here")
        return value
    if node is None:
        raise KeyError(f"spec key '{dotted}' is null")
    return node


def spec_block(dotted: str) -> dict:
    """A whole spec block as a dict, for catalogue selections that publish many
    dimensions under one key (countershaft.torque_limiter). Refused if the
    block carries no citation_status, the same guard envelope() applies."""
    node = _P
    for part in dotted.split("."):
        node = node[part]
    if not isinstance(node, dict) or not node.get("citation_status"):
        raise KeyError(f"spec block '{dotted}' has no citation_status")
    return node


def envelope(key: str) -> dict:
    """A bearing envelope, refused unless it carries its OWN citation status.

    SPRINT-PLAN A0. The block-level NEEDS_CITATION note on bearings.envelopes
    used to cover every envelope, so a new one inherited that cover silently
    and read as sourced. An envelope has to say what its dimensions rest on.
    """
    envs = spec("bearings.envelopes")
    if key not in envs:
        raise KeyError(f"bearing envelope '{key}' does not exist. Do not invent one.")
    e = envs[key]
    if not str(e.get("citation_status", "")).strip():
        raise KeyError(
            f"bearing envelope '{key}' has no citation_status. State what its "
            f"bore, OD and width rest on, or that they are uncited, before use.")
    return e


def revision() -> int:
    return _P["meta"]["revision"]


def frozen() -> bool:
    return _P["meta"]["frozen"]


def banner(part_name: str) -> None:
    state = "FROZEN" if frozen() else "NOT FROZEN"
    print(f"  {part_name}: built against params.json revision {revision()} ({state})")

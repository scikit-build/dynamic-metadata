from __future__ import annotations

# pylint: disable=duplicate-code

assert __spec__.parent is not None

__lazy_modules__ = {
    "re",
    f"{__spec__.parent.rsplit('.', 1)[0]}.info",
    f"{__spec__.parent}",
}

import re
from typing import TYPE_CHECKING, Any

from ..info import SCALAR_FIELDS
from . import _process_dynamic_metadata, _require_field

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["dynamic_metadata"]


def __dir__() -> list[str]:
    return __all__


KEYS = {"field", "pattern", "replacement", "ignore-case", "format"}


def dynamic_metadata(
    settings: Mapping[str, Any],
    project: Mapping[str, Any],
) -> dict[str, Any]:
    field = _require_field(settings, KEYS)
    # Only scalar fields can be transformed in place: the loader *appends* a
    # produced extendable field, so re-emitting a whole transformed list/table
    # would duplicate it. Scalars are replaced, so the substitution sticks.
    if field not in SCALAR_FIELDS:
        msg = (
            f"Field {field!r} cannot be substituted; only scalar fields "
            f"{sorted(SCALAR_FIELDS)} can be transformed in place"
        )
        raise RuntimeError(msg)

    for key in ("pattern", "replacement"):
        if key not in settings:
            msg = f"Must contain the {key!r} setting"
            raise RuntimeError(msg)
        if not isinstance(settings[key], str):
            msg = f"Setting {key!r} must be a string"
            raise TypeError(msg)

    ignore_case = settings.get("ignore-case", False)
    if not isinstance(ignore_case, bool):
        msg = "Setting 'ignore-case' must be a boolean"
        raise TypeError(msg)

    do_format = settings.get("format", False)
    if not isinstance(do_format, bool):
        msg = "Setting 'format' must be a boolean"
        raise TypeError(msg)

    if field not in project:
        msg = f"Field {field!r} must be produced by an earlier entry to substitute"
        raise RuntimeError(msg)

    pattern = settings["pattern"]
    replacement = settings["replacement"]
    # Opt-in: resolve {project[...]} references against the snapshot, mirroring
    # the template plugin. Off by default so literal braces in a replacement
    # need no escaping.
    if do_format:
        replacement = replacement.format(project=project)
    flags = re.IGNORECASE if ignore_case else 0
    value = project[field]

    # A readme/license table: substitute in the text only, leaving the keys,
    # content-type, and file path alone.
    if isinstance(value, dict):
        if "text" not in value:
            msg = f"Field {field!r} is a table without 'text'; nothing to substitute"
            raise RuntimeError(msg)
        return {
            field: {
                **value,
                "text": re.sub(pattern, replacement, value["text"], flags=flags),
            }
        }

    return {
        field: _process_dynamic_metadata(
            field, lambda s: re.sub(pattern, replacement, s, flags=flags), value
        )
    }

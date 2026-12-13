"""Keep what a user added to a server's inventory file when the inventory role rewrites it.

Works on the text, not on parsed YAML, so comments, !vault values and Jinja expressions
come through exactly as written.
"""

import re

from ansible.errors import AnsibleFilterError

# A key of a server: six spaces, then "name:". List items and deeper lines continue a key.
KEY = re.compile(r"^ {6}([^\s#-][^:]*):(\s|$)")


def _indent(line):
    return len(line) - len(line.lstrip(" "))


def _is_filler(line):
    """A blank line or a comment that isn't part of a deeper block."""
    return not line.strip() or (line.lstrip().startswith("#") and _indent(line) <= 6)


def keep_own_settings(new, old, host, managed):
    """Return the newly generated file with everything the role doesn't manage from the old one."""
    if not old.strip():
        return new
    old_lines = old.splitlines()
    new_lines = new.splitlines()
    host_line = f"    {host}:"
    starts = [i for i, line in enumerate(old_lines) if line.rstrip() == host_line]
    if len(starts) != 1 or "all:" not in old_lines:
        raise AnsibleFilterError(
            f"Can't tell where '{host}' is defined in its inventory file, so it was left unchanged. "
            f"Keep the layout the inventory role writes ('{host}:' indented four spaces)."
        )
    start = starts[0]
    end = start + 1
    while end < len(old_lines) and (_is_filler(old_lines[end]) or _indent(old_lines[end]) >= 6):
        end += 1
    # Comments indented less than the server's keys belong to what follows.
    while end > start + 1 and _is_filler(old_lines[end - 1]) and _indent(old_lines[end - 1]) < 6:
        end -= 1

    own, filler, keeping = [], [], False
    for line in old_lines[start + 1 : end]:
        if _is_filler(line):
            filler.append(line)
            continue
        key = KEY.match(line)
        if key:
            keeping = key.group(1) not in managed
        elif _indent(line) < 6:
            raise AnsibleFilterError(f"A setting of '{host}' is indented less than six spaces; the file was left unchanged.")
        if keeping:
            # The generated file brings its own comments, so don't repeat them.
            own += [c for c in filler if c not in new_lines] + [line]
        filler = []
    own += [c for c in filler if c.strip() and c not in new_lines]

    new_start = new_lines.index(host_line)
    old_all = old_lines.index("all:")
    result = (
        new_lines[: new_lines.index("all:")]
        + [line for line in old_lines[:old_all] if line not in new_lines]
        + old_lines[old_all:start]
        + new_lines[new_start:]
        + own
        + old_lines[end:]
    )
    return "\n".join(result) + "\n"


class FilterModule:
    """keep_own_settings(new, old, host, managed)."""

    def filters(self):
        return {"keep_own_settings": keep_own_settings}

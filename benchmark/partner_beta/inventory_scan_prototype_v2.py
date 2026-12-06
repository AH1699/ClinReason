"""Unadopted read-only scanner prototype, not installed in any runner/guard.

Enumerates the same entire work tree and uses the original ledger-name rule.
No directory exclusions, caching, inventory manifest, or before/after shortcut.
The caller must still do both scans, exact membership, source hashes, identities,
atomic/cutover/no-resend and financial checks. This function replaces none of them.
"""
import os
from pathlib import Path

from . import owned_coordinator_v1 as original


def inventory(root):
    root = Path(root); work = root/'work'
    if not work.is_dir() or work.is_symlink(): raise ValueError('Missing or linked project work inventory')
    if os.scandir not in os.supports_fd: raise ValueError('Directory-descriptor scanning unsupported')
    pending = [work]; found = []
    while pending:
        folder = pending.pop()
        try:
            descriptor = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                with os.scandir(descriptor) as entries:
                    for entry in entries:
                        path = folder/entry.name
                        matches = original.atomic.liability.LEDGER_NAME.search(entry.name)
                        if entry.is_symlink():
                            # Preserve directory-link refusal. A ledger file
                            # link is also refused early (the original read-file
                            # guard would reject it after inventory).
                            if entry.is_dir(follow_symlinks=True) or matches:
                                raise ValueError('Linked inventory directory or ledger')
                            continue
                        if entry.is_dir(follow_symlinks=False): pending.append(path)
                        elif matches: found.append(str(path.relative_to(root)))
            finally:
                os.close(descriptor)
        except OSError as error:
            raise ValueError('Cannot enumerate project inventory') from error
    return tuple(sorted(found))

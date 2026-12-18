"""LRH test package.

Importing it removes inherited ``GIT_*`` variables. Git sets some of them for
hooks, and ``GIT_DIR`` overrides both a test's working directory and
``git -C``, so test commits and config changes would land in the caller's
repository. ``scripts/test``, ``scripts/smoke`` and ``scripts/coverage`` unset
them too, because ``unittest discover`` need not import this package.
"""

import os

for _name in [name for name in os.environ if name.startswith("GIT_")]:
    del os.environ[_name]

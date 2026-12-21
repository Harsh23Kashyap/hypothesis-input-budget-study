#!/bin/bash
# Builds environment/a3/.venv: Python 3.12, the artifact's pins, then the two forks at their submodule commits.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
# Release adapter: require an explicit cache location; historical execution used a workstation path.
: "${PBT_SOURCE_CACHE:?Set PBT_SOURCE_CACHE to the absolute directory holding the two pinned source checkouts}"
case "$PBT_SOURCE_CACHE" in
  /*) cache="$PBT_SOURCE_CACHE" ;;
  *) printf '%s\n' 'PBT_SOURCE_CACHE must be an absolute path' >&2; exit 2 ;;
esac
test "$(git -C "$cache/saviravi__hypothesis" rev-parse HEAD)" = "67bd0b83fb79dfd3bbf0a7958d8d966deced819c"
test "$(git -C "$cache/saviravi__mutmut" rev-parse HEAD)" = "8d48be9f5674fc786960ef43335ed67eef7ac024"
uv venv --python 3.12 "$here/.venv"
uv pip install --python "$here/.venv/bin/python" -r "$here/requirements.txt"
uv pip install --python "$here/.venv/bin/python" --no-deps "$cache/saviravi__hypothesis/hypothesis-python" "$cache/saviravi__mutmut"
uv pip freeze --python "$here/.venv/bin/python" > "$here/freeze.txt"
"$here/.venv/bin/python" -c "import hypothesis, pytest, mutmut, idna; print(hypothesis.__version__, pytest.__version__, idna.__version__)"

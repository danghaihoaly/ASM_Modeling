#!/usr/bin/env bash
# PostToolUse hook: after Claude edits a Python or TOML file, run lint and tests.
# Exit 2 sends the failure back to Claude and blocks it from carrying on as if
# nothing happened. No "|| true": a failing check must fail the hook.
set -u

ROOT="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel)}"
LOG="$ROOT/.claude/hooks/hook.log"
INPUT="$(cat)"

# Which file was touched? (tool_input.file_path for Edit/Write/MultiEdit)
FILE="$(printf '%s' "$INPUT" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("tool_input",{}).get("file_path",""))' 2>/dev/null)"
case "$FILE" in
  *.py|*.toml|*.json) ;;
  *) exit 0 ;;
esac

cd "$ROOT" || exit 2
STAMP="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

LINT_OUT="$(ruff check . 2>&1)"; LINT_RC=$?
TEST_OUT="$(python3 -m pytest -q -x 2>&1)"; TEST_RC=$?

printf '%s file=%s ruff=%s pytest=%s\n' "$STAMP" "${FILE#"$ROOT"/}" "$LINT_RC" "$TEST_RC" >> "$LOG"

if [ "$LINT_RC" -ne 0 ] || [ "$TEST_RC" -ne 0 ]; then
  {
    echo "Hook check failed after editing ${FILE#"$ROOT"/}."
    [ "$LINT_RC" -ne 0 ] && { echo "--- ruff ---"; printf '%s\n' "$LINT_OUT" | tail -20; }
    [ "$TEST_RC" -ne 0 ] && { echo "--- pytest ---"; printf '%s\n' "$TEST_OUT" | tail -30; }
    echo "Fix the cause. Do not edit tests/golden/*.json unless the model change is intended."
  } >&2
  exit 2
fi
exit 0

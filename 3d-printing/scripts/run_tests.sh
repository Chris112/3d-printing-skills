#!/usr/bin/env bash
# Run every behavioural and known-bad test for the skill's checkers. Run after changing any script:
# several checkers have shipped false passes (facets.py ignored 3MF transforms, check_mesh.py read
# placed parts at their stored coordinates), and each test here fails on the bug it guards.
# Usage: bash scripts/run_tests.sh
here="$(cd "$(dirname "$0")" && pwd)"
failed=0
for t in "$here"/test_*.py; do
  if out=$(bash "$here/run.sh" "$t" 2>&1); then
    echo "PASS  $(basename "$t"): $(tail -1 <<<"$out")"
  else
    echo "FAIL  $(basename "$t")"; echo "$out" | tail -15; failed=1
  fi
done
exit $failed

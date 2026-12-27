#!/usr/bin/env bash
# The weekly ADW analysis (docs/specs/2026-10-27-adw-self-improving-loop-design.md §5.5).
#
# Every step is deterministic shell except the critical pass, which runs `claude -p` with a fixed tool
# list, no Bash and no push: an unattended `claude -p` cannot answer a permission prompt, so anything
# that must happen is done here. Any failed step opens an issue in the reports repo naming the step.
#
# Usage: adw-analyze-weekly.sh [run | --dry-run | --install | --uninstall]
#   run         refresh the adw worktree, analyze, critical pass, leak scan, commit, push, post to Slack,
#               open the issue
#   --dry-run   the same without commit, push, post or issue (prints them); the dated folder stays to read
#               until the next run on that UTC date replaces it
#   --install   write the launchd agent (Mondays 07:00 local) and load it; --uninstall removes it
set -euo pipefail

ADW_ANALYSIS_DIR="${ADW_ANALYSIS_DIR:-$HOME/dev/Projects/adw-analysis}"
ADW_REPO="${ADW_REPO:-$HOME/dev/Projects/adw}"
ADW_WEEKLY_WORKTREE="${ADW_WEEKLY_WORKTREE:-$HOME/dev/Projects/adw-weekly}"
ADW_WEEKLY_PATH="${ADW_WEEKLY_PATH:-$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin}"
ADW_WEEKLY_REF="${ADW_WEEKLY_REF:-origin/main}"          # another ref dry-runs a branch before it merges
ADW_CRITICAL_TIMEOUT="${ADW_CRITICAL_TIMEOUT:-1800}"     # seconds; a hung pass must not block every later run
ADW_SLACK_WEBHOOK_FILE="${ADW_SLACK_WEBHOOK_FILE:-$HOME/.config/adw/slack-webhook}"   # holds the webhook URL, mode 600
export PATH="$ADW_WEEKLY_PATH" ADW_ANALYSIS_DIR ADW_REPO ADW_WEEKLY_WORKTREE ADW_WEEKLY_PATH ADW_WEEKLY_REF ADW_SLACK_WEBHOOK_FILE

LABEL=dev.adw.analyze-weekly
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
LOG="$HOME/Library/Logs/adw-analyze-weekly.log"
WT="$ADW_WEEKLY_WORKTREE"
R="$ADW_ANALYSIS_DIR"
MODE="${1:-run}"
DRY=0
D="$(date -u +%Y-%m-%d)"
STEP=start

slug() {
  [ -n "${ADW_ANALYSIS_SLUG:-}" ] && { echo "$ADW_ANALYSIS_SLUG"; return; }
  git -C "$R" remote get-url origin | sed -E 's#^.*github\.com[:/]##; s#\.git$##'
}

# An uncommitted dated folder (a failed run, a dry run) is never a record, and it would block the reader.
drop_uncommitted() {
  git -C "$R" ls-files --error-unmatch -- "$D/report.md" >/dev/null 2>&1 || rm -rf "${R:?}/$D"
}

# Post the file $1 as it is. The URL reaches curl on stdin, never in its arguments, and no failure here
# fails the run.
slack_post() {
  local body url
  if [ ! -s "$ADW_SLACK_WEBHOOK_FILE" ]; then
    echo "slack: no webhook file, nothing posted"
    return 0
  fi
  url="$(tr -d '[:space:]' < "$ADW_SLACK_WEBHOOK_FILE")" &&
    body="$(python3 -c 'import json, sys; print(json.dumps({"text": open(sys.argv[1], encoding="utf-8", newline="").read()}))' "$1")" &&
    printf 'url = "%s"\n' "$url" | curl --fail --silent --max-time 20 --config - \
      -H 'Content-Type: application/json' --data-binary "$body" >/dev/null 2>&1 ||
    echo "slack: post failed"
  return 0
}

on_exit() {
  local code=$?
  [ "$STEP" = done ] && return
  case "$STEP" in
    reader|"critical pass"|"leak scan"|commit) drop_uncommitted ;;
  esac
  local title="ADW analysis $D failed at $STEP"
  if [ "$DRY" = 1 ]; then
    echo "would open issue: $title"
  else
    local note
    if note="$(mktemp)"; then
      printf '%s' "$title" > "$note"
      slack_post "$note"
      rm -f "$note"
    fi
    gh issue create -R "$(slug)" --title "$title" --body "exit $code; the log is $LOG on the analysis machine." >/dev/null || true
  fi
  exit "$code"
}

# Replace the single line $2 in file $1 with the contents of file $3, or with the text $3 when it is not a file.
replace_line() {
  local f=$1 line=$2 with=$3
  if [ -f "$with" ]; then
    awk -v L="$line" -v W="$with" '$0 == L { while ((getline x < W) > 0) print x; next } { print }' "$f" > "$f.tmp"
  else
    awk -v L="$line" -v W="$with" '$0 == L { print W; next } { print }' "$f" > "$f.tmp"
  fi
  mv "$f.tmp" "$f"
}

worktree() {
  if [ ! -d "$WT" ]; then
    git -C "$ADW_REPO" fetch -q origin
    git -C "$ADW_REPO" worktree add -q --detach "$WT" "$ADW_WEEKLY_REF"
  fi
  git -C "$WT" fetch -q origin
  git -C "$WT" checkout -q --detach "$ADW_WEEKLY_REF"
}

# The critical pass: tools limited to reading and writing files, reads limited to the reports checkout
# and the app transcript dirs (the leak scan covers the same dirs), no MCP servers, a hard timeout.
# Read rules also scope Grep and Glob; `//` starts an absolute path in a rule. Exit 124 is the timeout.
critical_pass() {
  local prompt d dirs=() reads=("Read(./**)") hits="${1:-}"
  prompt="$(sed -e "s#{DATE}#$D#g" "$WT/.claude/skills/adw-analyze/critical-pass.md")"
  if [ -n "$hits" ]; then
    prompt="$prompt

Your last findings were held back: the leak scan matched these lines of $D/critical-pass.md against
the raw data (file:line kind):
$hits
Read those lines, then write the whole file again without any text copied from the raw data: cite
only metric ids, PR numbers and the first 8 characters of session ids."
  fi
  while IFS= read -r d; do
    [ -n "$d" ] && dirs+=(--add-dir "$d") && reads+=("Read(/$d/**)")
  done < <(python3 "$WT/scripts/adw-analyze.py" --reports "$R" --transcript-dirs)
  # perl runs claude in its own process group and kills the whole group when the time is up
  (cd "$R" && perl -e 'my $t = shift; my $pid = fork; if ($pid == 0) { setpgrp(0, 0); exec @ARGV or exit 127 }
     $SIG{ALRM} = sub { kill "TERM", -$pid; sleep 2; kill "KILL", -$pid; exit 124 }; alarm $t; waitpid($pid, 0); exit($? >> 8)' \
     "$ADW_CRITICAL_TIMEOUT" \
     claude -p "$prompt" --model sonnet --permission-mode dontAsk --strict-mcp-config \
     --tools Read Grep Glob Edit Write ${dirs[@]+"${dirs[@]}"} \
     --allowedTools "${reads[@]}" "Edit($D/critical-pass.md)" --disallowedTools Bash WebFetch WebSearch Agent) >&2
}

# Sets HITS to the leak scan's hits in the critical pass's own file, as `critical-pass.md:<line> <kind>`
# lines (never the text). Not run in a subshell: a scan that could not run fails the run at the leak
# scan step, as the final scan would.
HITS=""
pass_hits() {
  local out rc=0
  out="$(python3 "$WT/scripts/adw-analyze.py" --reports "$R" --scan --date "$D")" || rc=$?
  case "$rc" in 0|4) ;; *) STEP="leak scan"; exit 1 ;; esac
  HITS="$(printf '%s\n' "$out" | grep '^critical-pass\.md:' || true)"
}

# The pass's status from its exit code and its file: a pass cut off mid-write is not a finished pass.
pass_status() {
  if [ "$1" -eq 124 ]; then echo "timed out"; elif [ -s "$2" ]; then echo ok; else echo missing; fi
}

run() {
  trap on_exit EXIT
  STEP=worktree
  worktree
  if [ -z "${ADW_WEEKLY_REEXEC:-}" ]; then
    STEP=re-exec
    bash -n "$WT/scripts/adw-analyze-weekly.sh"
    export ADW_WEEKLY_REEXEC=1
    trap - EXIT
    exec bash "$WT/scripts/adw-analyze-weekly.sh" "$MODE"
  fi

  STEP="reports pull"
  git -C "$R" pull -q --ff-only origin "$(git -C "$R" rev-parse --abbrev-ref HEAD)"

  STEP=reader
  drop_uncommitted
  local out
  out="$(python3 "$WT/scripts/adw-analyze.py" --reports "$R" --adw "$WT")"
  D="$(basename "$out")"   # the folder the reader wrote: its UTC date can differ from ours across midnight

  # The reader's own output first: a hit there stops the run now, before a 30-minute pass, and it
  # means every later hit is the pass's (the scanner credits a shared span to the first file).
  STEP="leak scan"
  python3 "$WT/scripts/adw-analyze.py" --reports "$R" --scan --date "$D" >&2 || exit 1

  STEP="critical pass"
  local findings="$R/$D/critical-pass.md" status pass=0
  critical_pass || pass=$?
  status="$(pass_status "$pass" "$findings")"
  # Scan the pass's text on its own before it joins the report: a span it quoted would otherwise make
  # the final scan drop the whole report, the reader's metrics and verdicts with it. One rerun is told
  # which lines hit; a second hit drops the pass and keeps the rest.
  if [ "$status" = ok ]; then
    pass_hits
    if [ -n "$HITS" ]; then
      # The file stays for the rerun to read and overwrite; the second scan judges what it left.
      pass=0
      critical_pass "$HITS" || pass=$?
      status="$(pass_status "$pass" "$findings")"
      if [ "$status" = ok ]; then
        pass_hits
        [ -z "$HITS" ] || status="dropped — leak scan hit"
      fi
    fi
  fi
  if [ "$status" = ok ]; then
    replace_line "$R/$D/report.md" "critical pass: pending" "$findings"
  else
    replace_line "$R/$D/report.md" "critical pass: pending" "critical pass: $status"
  fi
  rm -f "$findings"
  replace_line "$R/$D/issue.md" "critical pass: pending" "critical pass: $status"

  STEP="leak scan"
  local rc=0
  python3 "$WT/scripts/adw-analyze.py" --reports "$R" --scan --date "$D" || rc=$?
  [ "$rc" -eq 0 ] || exit 1
  replace_line "$R/$D/issue.md" "leak scan: pending" "leak scan: clean"
  echo "report: $R/$D/report.md"

  if [ "$DRY" = 1 ]; then
    echo "dry run: $R/$D written, not committed (the next run on this UTC date replaces it)"
    echo "would commit and push $D"
    echo "would post $D/slack.txt to Slack"
    echo "would open issue: ADW analysis $D"
    STEP=done
    return
  fi
  STEP=commit
  git -C "$R" add -- "$D"
  git -C "$R" commit -q -m "report $D"
  STEP=push
  git -C "$R" push -q origin HEAD
  slack_post "$R/$D/slack.txt"
  # The baseline a run's cost estimate reads (adw-spend.py). It stays on this machine, and a failure never fails the report.
  python3 "$WT/scripts/adw-spend.py" base --reports "$R" || echo "spend base: failed, the last one stays"
  STEP=issue
  gh issue create -R "$(slug)" --title "ADW analysis $D" --body-file "$R/$D/issue.md"
  STEP=done
}

install() {
  mkdir -p "$(dirname "$PLIST")" "$(dirname "$LOG")"
  worktree
  cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>Label</key>
	<string>$LABEL</string>
	<key>ProgramArguments</key>
	<array>
		<string>/bin/bash</string>
		<string>$WT/scripts/adw-analyze-weekly.sh</string>
		<string>run</string>
	</array>
	<key>StartCalendarInterval</key>
	<dict>
		<key>Weekday</key>
		<integer>1</integer>
		<key>Hour</key>
		<integer>7</integer>
		<key>Minute</key>
		<integer>0</integer>
	</dict>
	<key>StandardOutPath</key>
	<string>$LOG</string>
	<key>StandardErrorPath</key>
	<string>$LOG</string>
	<key>EnvironmentVariables</key>
	<dict>
		<key>ADW_ANALYSIS_DIR</key>
		<string>$ADW_ANALYSIS_DIR</string>
		<key>ADW_REPO</key>
		<string>$ADW_REPO</string>
		<key>ADW_WEEKLY_WORKTREE</key>
		<string>$ADW_WEEKLY_WORKTREE</string>
		<key>ADW_WEEKLY_PATH</key>
		<string>$ADW_WEEKLY_PATH</string>
		<key>ADW_SLACK_WEBHOOK_FILE</key>
		<string>$ADW_SLACK_WEBHOOK_FILE</string>
	</dict>
</dict>
</plist>
EOF
  launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
  launchctl bootstrap "gui/$(id -u)" "$PLIST"
  echo "installed $PLIST; prove it with: launchctl kickstart -k gui/$(id -u)/$LABEL"
}

uninstall() {
  launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
  rm -f "$PLIST"
  echo "removed $PLIST"
}

case "$MODE" in
  run) run ;;
  --dry-run) DRY=1; run ;;
  --install) install ;;
  --uninstall) uninstall ;;
  *) echo "usage: adw-analyze-weekly.sh [run | --dry-run | --install | --uninstall]" >&2; exit 2 ;;
esac

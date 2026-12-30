#!/usr/bin/env bash
# Starts one of our three fixed commands on the server and waits for its answer. For the workflows in .github/workflows.
#   tools/run_on_server.sh demoparts-staging Commit=<full commit>
#   tools/run_on_server.sh demoparts-switch Copy=public Action=back
# It needs AWS_SERVER and AWS rights in the environment. Exit status: 0 when the command ended well.
set -euo pipefail
COMMAND="${1:?which command?}"; shift
PARAMETERS="$(jq -nc '[$ARGS.positional[] | capture("^(?<key>[A-Za-z]+)=(?<value>.*)$") | {(.key): [.value]}] | add' --args "$@")"

# A server that has just been made is unknown to SSM for some minutes: try again, but not after "you may not".
ID=""
for _ in $(seq 30); do
  if ID="$(aws ssm send-command --document-name "$COMMAND" --instance-ids "$AWS_SERVER" --parameters "$PARAMETERS" \
      --query Command.CommandId --output text 2>send.err)"; then break; fi
  ID=""
  grep -q InvalidInstanceId send.err || break
  sleep 10
done
# The full message of AWS names our role, and this log is public: print only the code of the error.
code() { grep -oE '\([A-Za-z]+\)' "$1" | head -n 1 || true; }
if [ -z "$ID" ]; then echo "AWS did not take the command: $(code send.err)" >&2; exit 1; fi

answer() { aws ssm get-command-invocation --command-id "$ID" --instance-id "$AWS_SERVER" --query "$1" --output text 2>answer.err; }
FAILED=0
while :; do
  sleep 2
  if STATUS="$(answer Status)"; then
    FAILED=0
    case "$STATUS" in Pending|InProgress|Delayed) ;; *) break ;; esac
  else
    # Just after the start AWS does not know the command yet. Ten failures in a row are something else.
    FAILED=$((FAILED + 1))
    if [ "$FAILED" -ge 10 ]; then
      echo "The command was sent, but we cannot read its answer: $(code answer.err)" >&2
      echo "Look with the action status before you start anything again: it may have worked." >&2
      exit 1
    fi
  fi
done
answer StandardOutputContent
answer StandardErrorContent >&2
echo "The command ended: $STATUS"
[ "$STATUS" = Success ]

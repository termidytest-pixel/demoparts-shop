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
if [ -z "$ID" ]; then cat send.err >&2; exit 1; fi

STATUS=Pending
while :; do
  sleep 2
  STATUS="$(aws ssm get-command-invocation --command-id "$ID" --instance-id "$AWS_SERVER" --query Status --output text 2>/dev/null || echo Pending)"
  case "$STATUS" in Pending|InProgress|Delayed) ;; *) break ;; esac
done
answer() { aws ssm get-command-invocation --command-id "$ID" --instance-id "$AWS_SERVER" --query "$1" --output text; }
answer StandardOutputContent
answer StandardErrorContent >&2
echo "The command ended: $STATUS"
[ "$STATUS" = Success ]

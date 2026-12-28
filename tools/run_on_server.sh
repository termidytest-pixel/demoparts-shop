#!/usr/bin/env bash
# Starts one of our three fixed commands on the server and waits for its answer. For the workflows in .github/workflows.
#   tools/run_on_server.sh demoparts-staging Commit=<full commit>
#   tools/run_on_server.sh demoparts-switch Copy=public Action=back
# It needs AWS_REGION, AWS_ROLE and AWS_SERVER in the environment, and "id-token: write" in the workflow.
# Exit status: 0 when the command ended well.
set -euo pipefail
COMMAND="${1:?which command?}"; shift
PARAMETERS="$(jq -nc '[$ARGS.positional[] | capture("^(?<key>[A-Za-z]+)=(?<value>.*)$") | {(.key): [.value]}] | add' --args "$@")"

# The messages of AWS name our role, and this log is public: print only the code of an error, for example
# (AccessDeniedException).
code() { grep -oE '\([A-Za-z]+\)' "$1" | head -n 1 || true; }

# GitHub signs a short paper that says which repository, branch and environment this is; AWS gives rights for an hour for it.
PAPER="$(curl -fsS -H "Authorization: bearer $ACTIONS_ID_TOKEN_REQUEST_TOKEN" \
  "$ACTIONS_ID_TOKEN_REQUEST_URL&audience=sts.amazonaws.com" | jq -r .value)"
if ! RIGHTS="$(aws sts assume-role-with-web-identity --role-arn "$AWS_ROLE" --role-session-name GitHubActions \
    --web-identity-token "$PAPER" --duration-seconds 3600 \
    --query 'Credentials.[AccessKeyId,SecretAccessKey,SessionToken]' --output text 2>login.err)"; then
  echo "AWS did not let us in: $(code login.err)" >&2; exit 1
fi
read -r AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN <<< "$RIGHTS"
export AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN

# A server that has just been made is unknown to SSM for some minutes: try again, but not after "you may not".
ID=""
for _ in $(seq 30); do
  if ID="$(aws ssm send-command --document-name "$COMMAND" --instance-ids "$AWS_SERVER" --parameters "$PARAMETERS" \
      --query Command.CommandId --output text 2>send.err)"; then break; fi
  ID=""
  grep -q InvalidInstanceId send.err || break
  sleep 10
done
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

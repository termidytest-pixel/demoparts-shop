"""The course's small MCP server: Claude Code reads and writes Jira tickets through it.

It has five tools and nothing else. There is no delete, so nobody can ask for it.
The address and the token come from the environment, never from this file.
"""
import base64
import json
import os
import re
import urllib.error
import urllib.request

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

RULE = re.compile(r"R-\d\d")
READ_ONLY = ToolAnnotations(read_only_hint=True)  # Claude Code allows these tools in plan mode
server = MCPServer("jira")


def call(method: str, path: str, body: dict | None = None) -> dict:
    """Send one request to Jira. An error comes back as a short, readable text."""
    login = f"{os.environ['JIRA_EMAIL']}:{os.environ['JIRA_TOKEN']}".encode()
    request = urllib.request.Request(
        os.environ["JIRA_SITE"].rstrip("/") + "/rest/api/3" + path,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={
            "Authorization": "Basic " + base64.b64encode(login).decode(),
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as answer:
            text = answer.read()
    except urllib.error.HTTPError as error:
        raise ToolError(f"Jira said {error.code}: {error.read().decode()[:300]}") from None
    except urllib.error.URLError:
        raise ToolError("Jira did not answer. Check JIRA_SITE.") from None
    return json.loads(text) if text else {}


def to_jira(text: str) -> dict:
    """Jira keeps long texts as a document: one paragraph per line."""
    lines = [line for line in text.splitlines() if line.strip()]
    return {"type": "doc", "version": 1, "content": [
        {"type": "paragraph", "content": [{"type": "text", "text": line}]} for line in lines]}


def from_jira(node: dict | None) -> str:
    if not node:
        return ""
    if node.get("type") == "text":
        return node["text"]
    if node.get("type") == "hardBreak":
        return "\n"
    end = "\n" if node.get("type") in ("paragraph", "heading") else ""
    return "".join(from_jira(child) for child in node.get("content", [])) + end


def short(issue: dict) -> dict:
    fields = issue["fields"]
    return {"key": issue["key"], "summary": fields["summary"],
            "status": fields["status"]["name"], "labels": fields["labels"]}


@server.tool(annotations=READ_ONLY)
def list_tickets(status: str = "") -> list[dict]:
    """List the tickets of the project, the oldest first. Status is optional, for example "To Do"."""
    jql = f'project = "{os.environ["JIRA_PROJECT"]}"'
    if status:
        jql += ' AND status = "' + status.replace("\\", "").replace('"', "") + '"'
    body = {"jql": jql + " ORDER BY created ASC", "maxResults": 100, "fields": ["summary", "status", "labels"]}
    found = []
    while True:
        page = call("POST", "/search/jql", body)
        found += [short(issue) for issue in page["issues"]]
        if not page.get("nextPageToken"):
            return found
        body["nextPageToken"] = page["nextPageToken"]


@server.tool(annotations=READ_ONLY)
def get_ticket(key: str) -> dict:
    """Read one ticket with its description and comments, for example SHOP-12."""
    issue = call("GET", f"/issue/{check_key(key)}?fields=summary,status,labels,description,comment")
    return short(issue) | {"description": from_jira(issue["fields"]["description"]).strip(),
                           "comments": [from_jira(comment["body"]).strip() for comment in issue["fields"]["comment"]["comments"]]}


@server.tool()
def create_ticket(summary: str, description: str, rule: str) -> dict:
    """Create a ticket. Rule is the number from the FSD (R-01), R-00 for work no rule asks for
    (the description must have a line "Reason: ..."), or "backlog" for an idea that has no rule yet."""
    if rule != "backlog" and not RULE.fullmatch(rule):
        raise ToolError('No ticket without a requirement: give a rule number like R-01, or "backlog".')
    if rule == "R-00" and "Reason:" not in description:
        raise ToolError('R-00 needs a line "Reason: ..." in the description.')
    made = call("POST", "/issue", {"fields": {
        "project": {"key": os.environ["JIRA_PROJECT"]}, "issuetype": {"name": "Task"},
        "summary": summary, "description": to_jira(description), "labels": [rule]}})
    return {"key": made["key"], "url": f"{os.environ['JIRA_SITE'].rstrip('/')}/browse/{made['key']}"}


@server.tool()
def move_ticket(key: str, status: str) -> str:
    """Move a ticket to another column of the board, for example "In Progress"."""
    path = f"/issue/{check_key(key)}/transitions"
    moves = {move["to"]["name"]: move["id"] for move in call("GET", path)["transitions"]}
    if status not in moves:
        raise ToolError(f"{key} can move to: {', '.join(moves)}")
    call("POST", path, {"transition": {"id": moves[status]}})
    return f"{key} is now in {status}"


@server.tool()
def add_comment(key: str, text: str) -> str:
    """Add a comment to a ticket, for example the minutes and the cost of its session."""
    call("POST", f"/issue/{check_key(key)}/comment", {"body": to_jira(text)})
    return f"Comment added to {key}"


def check_key(key: str) -> str:
    """Only tickets of our own project."""
    if not re.fullmatch(re.escape(os.environ["JIRA_PROJECT"]) + r"-\d+", key):
        raise ToolError(f"This server works only with project {os.environ['JIRA_PROJECT']}")
    return key


if __name__ == "__main__":
    server.run()

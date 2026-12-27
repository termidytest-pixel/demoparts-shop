---
name: next-ticket
description: Take the next Jira ticket from its rules in the FSD to a plan, a branch and a commit.
argument-hint: "[SHOP-5]"
disable-model-invocation: true
---

Ticket asked for: "$ARGUMENTS"

1. **Ticket.** If none is named above, list the "To Do" tickets and take the oldest one that has an FSD rule as its label (R-01 or higher) and whose "Waits for" tickets are all Done. Take an R-00 ticket only when I name it. Read it with its comments.
2. **Rules.** Read every rule the ticket names in `docs/fsd.md`, with its examples. If the ticket and the FSD disagree, say so in the plan. R-00 means that no FSD rule applies.
3. **Plan.** Show the plan in the form of `docs/plans/SHOP-4/plan.md`, then stop and wait for my yes. Until then, change no files, make no branch and do not move the ticket.
4. **Start.** After the yes, move the ticket to "In Progress" and branch from an up-to-date, clean `main`: `SHOP-4-R-02-memory-fits-board` (ticket, main rule from its label, a few words). If there are uncommitted changes, ask me first.
5. **Work.** Save the plan as `docs/plans/<ticket>/plan.md`, carry it out and run its verification.
6. **Commit.** Only when the tests pass, make one commit: `SHOP-4 R-02: <ticket summary>`. Do not merge or push. Tell me what you checked and what is left.
7. **Numbers.** Ask me for the minutes and the cost of the session (I see them in `/usage`), and whether the work came back to you for a correction. Wait for my answer and never guess the numbers. Then add one comment to the ticket, exactly three lines:

   ```
   Minutes: 2.6
   Session cost (USD): 1.1
   Came back: yes
   ```

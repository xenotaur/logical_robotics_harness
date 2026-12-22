# Using LRH skills in Claude Code

This tutorial teaches you how to use LRH's Claude Code skills: the `/lrh-*` commands that walk Claude through an LRH workflow. You will run one skill that only reports, then one that writes files, and stop it before it writes anything.

It is intentionally small. You will not create a work item, open a pull request, or change your repository.

## What you will learn

- How to run a skill.
- How to tell a report-only skill from one that writes files.
- How to read a confirm-before-write gate, and how to stop at it.

## Prerequisites

You need:

- Claude Code.
- Python and LRH installed so the `lrh` command is available.
- A Git repository that has an LRH `project/` directory and is hosted on GitHub.
- The GitHub CLI (`gh`), signed in. `/lrh-work-item` uses it to check open pull requests.

If you have not used a `project/` directory before, start with [Your first LRH project](first-lrh-project.md). The temporary directory from that tutorial is not enough for Step 3 here, because it is not hosted on GitHub.

Install the skills, then start Claude Code from your repository:

```bash
lrh skills install --target claude --scope user
```

```bash
claude
```

Claude Code may ask your permission before it runs a command such as `git` or `gh`. Those prompts are separate from the confirm gate you will meet in Step 4, which is about the work item itself.

Before you start, note which branch you are on:

```bash
git branch --show-current
```

## Step 1: Run a skill

A skill is a set of instructions that Claude follows for one kind of task. You can run one in two ways:

- Type its command, such as `/lrh-work-remains`.
- Ask in plain words, such as "what work is left in this session?"

Typing the command is the surest way to get the skill you mean, so this tutorial does that.

## Step 2: Run a report-only skill

At the Claude Code prompt, type:

```text
/lrh-work-remains
```

Claude checks your repository with commands such as `git status` and `gh pr`, then reports what the session accomplished and what is still unfinished. The report goes through a fixed checklist: uncommitted files, unpushed branches, open pull requests, and so on. A line that says nothing is outstanding means that item was checked.

The report may ask whether a branch or pull request belongs to your session, and suggest a next step. You do not need to answer or act on either for this tutorial.

This skill is report-only. It does not create or edit files, and it does not change your Git history. That makes it a safe first skill, and a useful one at the end of any session.

In a new session there is little to summarize, so expect a short first paragraph. The checklist still reflects your repository.

## Step 3: Start a skill that writes files

Next, try a skill that creates something. `/lrh-work-item` writes a work item: a small planning file under `project/work_items/` that describes one piece of work.

Type:

```text
/lrh-work-item
```

Claude asks a set of questions about the work: its title, the problem it solves, how you will know it is done, and more. Answer with a small, real idea from your repository, or with a made-up one, such as "add a short contributor note to the README". "None" is a fine answer to a question that does not apply, such as a related workstream or a dependency. If Claude finds that your idea already exists, pick a different one.

Claude then reads related parts of your project, checks that the work does not already exist, and drafts the complete work item for you to read.

## Step 4: Stop at the confirm gate

After the draft, Claude asks for your confirmation before it writes anything. This is a confirm-before-write gate. It offers three replies:

- **Write it** — create a branch, write and commit the file there, then open a pull request.
- **Revise** — change the draft and show it again.
- **Stop** — end here.

Read the draft. Check that the title says what you meant, that the acceptance criteria are things you could verify, and that nothing was assumed that you did not say.

Then choose **Stop**. If Claude shows you another draft, say that you want to stop and write nothing.

The gate exists because the next steps are harder to undo than a draft on screen: the skill writes a file, commits it, pushes a branch, and opens a pull request that other people can see. The gate is your chance to correct the plan while correcting it costs nothing.

To confirm that nothing was written, run these outside Claude Code, or ask Claude to run them:

```bash
git branch --show-current
```

```bash
ls project/work_items/proposed/
```

You should be on the same branch you noted before, and the list should have no file for your idea. `git status` alone is not enough here: if you had chosen **Write it**, the skill would have committed the file on a new branch, leaving `git status` clean.

## What success looks like

You have succeeded when:

- `/lrh-work-remains` gave you a report and changed no files.
- `/lrh-work-item` showed you a complete draft work item and asked before writing it.
- You chose **Stop**, you are still on the same branch, and there is no new work item file.

You have now seen the two habits that carry over to other LRH skills: check whether a skill reports or writes, and read what a gate shows you before you answer it.

## Where to go next

- [Use LRH with agent assistants](../how-to/use-lrh-with-agent-assistants.md) — install and configure skills, including for other agents.
- [Keep skills up to date](../how-to/keep-skills-up-to-date.md) — installed skills are a copy and do not update automatically when LRH is upgraded.
- [Export and session ID skills](../reference/export-and-session-id-skills.md) — reference for those two skill families.
- [LRH skills](../reference/skills.md) — every skill, when to use it, and what argument it takes.
- [From thin work item to prompt-ready item](work-item-readiness.md) — what to do with a work item after you create one.

A future tutorial will cover chain authorization: how skills such as `/lrh-land` and `/lrh-execute` run several steps in a row, and how you set the completion and stop-work conditions they run under. This tutorial does not cover it.

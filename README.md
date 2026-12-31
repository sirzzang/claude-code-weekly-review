# claude-code-weekly-review

최근 4주의 Claude Code 대화에서 되풀이한 말을 찾아, 몇 개의 대화에서 했는지 주마다 보여 주는 스킬입니다.
설치한 뒤 「주간 회고 해줘」라고 하면 됩니다. 한국어로 부르면 회고도 한국어로 나옵니다.

A Claude Code skill that finds what you keep telling Claude. It reads the conversations of the last four weeks, counts in how many of them you made the same request, week by week, and marks the requests that your instructions already contain.

It installs no hook, changes no file and keeps no log of its own. The conversation records that Claude Code already has are all it needs.

## Do you need it?

Recent models work well without carefully written prompts, so many people do not need this. It helps with one thing: finding what you have to tell Claude again in every new conversation.

| Worth trying | Not needed |
|---|---|
| You have many conversations across several projects and feel that you repeat yourself | You have only a few conversations a week |
| You added something to CLAUDE.md and want to see whether you still say it | Auto memory already remembers what you correct, and you do not feel that you repeat yourself |
| You would like to use `/insights`, but some projects must not be read | You want a quick look at your recent usage. The built-in `/insights` does that |

## Install

```bash
git clone https://github.com/sirzzang/claude-code-weekly-review.git
mkdir -p ~/.claude/skills
cp -R claude-code-weekly-review/weekly-prompt-review ~/.claude/skills/
```

You need Claude Code and Python 3.9 or later. It works on macOS, Linux and Windows. The Python that comes with the macOS command line tools is enough.

## Use

Say "weekly prompt review" in Claude Code, or type `/weekly-prompt-review`.

1. You see how many conversations each project has. None of your messages are shown yet.
2. You say which projects not to read.
3. You get the review, with up to five requests:

```
I read 350 of the 410 messages you sent in 32 conversations. The middle of long
conversations is not read, so the real numbers may be higher. Each number is the
number of conversations in which you made that request.

                                   12/3~  12/10~  12/17~  12/24~  Total
Conversations started that week        8       7       9       8     32
1. Show me before you commit           2       1       2       1      6
2. Keep the answer short               1       2       0       1      4

1. Latest: 12/28 blog, "don't commit, show me what changed first".
   Not in the instructions loaded now.
2. Latest: 12/26 shop, "too long, three lines please".
   In the instructions loaded now.
```

(The conversations and numbers are made up.)

Reply with a number to see every message that was counted for that request. In a later week, ask about something you saw before ("do I still say that?") to get its dates, even if it is no longer in the top five.

What to do with the result is up to you. The skill does not edit CLAUDE.md or tell you that you improved.

## How it counts

- **Conversation**: one record file in `~/.claude/projects` (or under `CLAUDE_CONFIG_DIR`) with a message of yours from the last four weeks. It belongs to the week in which it started, or, if it is older than four weeks, to the week of your first message within them. The numbers count conversations, not messages: saying something five times in one conversation counts once.
- **Week**: seven days, the last one ending today, in this computer's time zone.
- **Your messages**: only what a person typed. Notifications, summaries, subagents and scripted runs are not counted. Messages copied into a forked conversation count once. What you said to this review does not count either, except when you only asked for a number. Linux does not tell when a file was created, so there a conversation that you forked and then also continued can count twice.
- **Repeated**: the same request in two or more conversations, whatever the wording. Claude groups the messages by meaning, and the script does the counting.
- **Project**: the folder you were in. Folders inside a git repository count as that repository, and a worktree counts as its main repository. A worktree that you have deleted is listed under its own folder name.
- **How much is read**: the first 20 and the last 20 messages of each conversation, up to 100 characters each. If that is more than 500 messages, fewer from every conversation.

## Privacy and limits

- The messages it reads become part of the current Claude conversation. They are sent to Claude like anything you type, and Claude Code keeps that conversation in its records like any other.
- **Work and personal conversations can mix.** Records of every account you used with this Claude Code configuration folder are read. Leave out the projects that the current account should not see.
- A conversation is left out completely if you typed anything in it while you were in the folder of a project you left out. If you talked about that project from another folder, the skill cannot tell.
- API keys, tokens and passwords are replaced with `***` before anything is printed. They are recognised by their shape or by a word like "password" in front, so some can get through.
- The script has no network code and only reads.
- Grouping is done by Claude and can differ a little from one review to the next.
- The record format is not a public interface and can change with a Claude Code update. The script then says so instead of showing an empty review.
- Only Claude Code's records are read, not those of Codex or Cursor.

## If you used the old version with the hook

Earlier versions recorded every session with a Stop hook. The last of those versions is kept under the tag `v1-hook`. To remove it:

```bash
git clone --branch v1-hook https://github.com/sirzzang/claude-code-weekly-review.git old-weekly-review
bash old-weekly-review/uninstall.sh
```

It asks before it deletes your old logs. Afterwards, open `~/.claude/settings.json` and check that no entry with `log-session.py` is left. Without `jq` installed, the script cannot remove that entry for you.

## License

MIT

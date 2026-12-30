# claude-code-weekly-review

최근 4주의 Claude Code 대화에서 되풀이한 말을 찾아, 몇 개의 대화에서 했는지 주마다 보여 주는 스킬입니다.
설치한 뒤 「주간 회고 해줘」라고 하면 됩니다. 회고는 한국어로 나옵니다.

A Claude Code skill that finds what you keep telling Claude again and again. It reads the conversations of the last four weeks, counts in how many of them you made the same request, week by week, and marks the requests that your instructions already contain.

It installs no hook, changes no file and saves nothing. The conversation records that Claude Code already keeps are all it needs.

## Do you need it?

Recent models need less careful prompting, so many people will not. It helps with one thing: what you want is something Claude cannot know until you say it, and you may be saying it again in every new conversation.

| Worth trying | Not needed |
|---|---|
| You have many conversations across several projects and feel that you repeat yourself | You have only a few conversations a week |
| You added something to CLAUDE.md and want to see whether you still say it | Auto memory is enough for you, and you do not feel that you repeat yourself |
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
3. You get the review:

```
I read 350 of the 410 messages you sent in 32 conversations. The middle of long
conversations is not read, so the real numbers may be higher. Each number is the
number of conversations in which you said it.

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

Ask for a number to see every message in that group. In a later week, ask about something you saw before ("do I still say that?") to get its dates, even if it is no longer in the top five.

What to do with the result is up to you. The skill does not edit CLAUDE.md or tell you that you improved.

## How it counts

- **Conversation**: one record file in `~/.claude/projects` (or under `CLAUDE_CONFIG_DIR`) with a message of yours from the last four weeks. It belongs to the week in which it started.
- **Week**: seven days, the last one ending today, in this computer's time zone.
- **Your messages**: only what a person typed. Notifications, summaries, subagents and scripted runs are not counted. Messages copied into a forked conversation count once. The messages that asked for the review do not count.
- **Repeated**: the same request in two or more conversations, whatever the wording. Claude groups the messages by meaning, and the script does the counting.
- **Project**: the folder you were in. Folders inside a git repository count as that repository, and a worktree counts as its main repository.
- **How much is read**: the first 20 and the last 20 messages of each conversation, up to 100 characters each. If that is more than 500 messages, fewer from every conversation.

## Privacy and limits

- Your messages of the last four weeks are read into the current Claude conversation, except for the projects you leave out. A conversation that touched a project you left out is not read at all. Conversations you had under another account on this computer are included.
- API keys, tokens and passwords are replaced with `***` before anything is printed. They are recognised by their shape, so unusual ones can get through.
- The script has no network code and only reads.
- Grouping is done by Claude and can differ a little from one review to the next.
- The record format is not a public interface and can change with a Claude Code update. The script then says so instead of showing an empty review.
- Only Claude Code's records are read, not those of Codex or Cursor.

## If you used the old version with the hook

Earlier versions recorded every session with a Stop hook. The last one is kept under the tag `v1-hook`. To remove it:

```bash
git clone --branch v1-hook https://github.com/sirzzang/claude-code-weekly-review.git old-weekly-review
bash old-weekly-review/uninstall.sh
```

It asks before it deletes your old logs. Afterwards, open `~/.claude/settings.json` and check that no entry with `log-session.py` is left. Without `jq` installed, the script cannot remove that entry for you.

## License

MIT

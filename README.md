# Meeting Clerk

Two Claude skills for the hour after a meeting. `meeting-clerk` saves the full record of a Google
Meet meeting and files a set of notes you approved. `class-recap` does the same for one session of
a class or workshop you run, and drafts the recap for your group.

I built these for my own work meetings and for a weekly class I teach. Gemini's notes in Meet are a
good start, but the things worth keeping (a promise made in passing, a decision nobody wrote down,
the best question of the day) usually live only in the transcript. Reading a whole transcript by
hand takes about as long as the meeting did, so it stopped happening. These skills read every line,
show you what they understood, and write only what you approve.

## Who it is for

- People whose meetings run on **Google Meet with Gemini notes turned on**, who keep their notes as
  markdown files (a notes folder, an Obsidian vault, a work repo), and who want a saved record and
  short notes after each meeting without writing them by hand.
- For `class-recap`: anyone who runs a recurring class, workshop, training or cohort session and
  posts a recap to the group afterwards.

## What you need

- Claude Code with the claude.ai **Google Calendar** and **Google Drive** connectors switched on,
  signed in to the Google account that holds your meetings (often a work account). Other agents
  work if they have their own Calendar and Drive tools.
- **Gemini notes turned on in Google Meet** ("Take notes for me"), with the transcript on.
- **Python 3**, for the small script that splits the export. Nothing else to install.
- For `class-recap` to draft the recap in Slack: the claude.ai **Slack** connector. Without it, the
  recap is pasted in the chat for you to post wherever your group lives.

## Install

In Claude Code, as a plugin, in one step (Claude Code 2.1.275 or later):

```
/plugin install meeting-clerk --marketplace jainulabudeenm/meeting-clerk
```

Or in two steps:

```
/plugin marketplace add jainulabudeenm/meeting-clerk
/plugin install meeting-clerk
```

The plugin brings both skills and the `/meeting-clerk-init` command.

Or from npm, for Claude Code or Claude.ai:

```
npx meeting-clerk
```

Add `--project` to install into the current repo instead of your home folder. The npm route ships
the skills only; they run their own setup on first use, so you do not need the command.

## Use

```
> wrap the roadmap sync
> wrap today's meeting
> wrap session 4 of the class
```

## What the first run asks

Five short questions, one at a time. It looks at your folders first, so most answers are a yes to
its suggestion.

1. **Where meeting records go.** Default: the raw record in `meetings/raw/YYYY-MM-DD-<slug>/` and
   the notes in `meetings/YYYY-MM-DD-<slug>-notes.md`. Per-project folders work too. It also asks
   who can read that folder: only you, or your employer or team as well.
2. **Whether you keep a project index** to route meetings by, or a few keywords per project.
3. **Whether you keep a sources log** that should get a row for each meeting.
4. **What must stay out of the notes.** The defaults: pay or review talk, anyone's career plans
   (yours included), criticism of a named person, health or personal matters. Edit the list.
5. **Whether another skill should get the notes** afterwards, for example `vault-groom` from
   [Vault Keeper](https://github.com/jainulabudeenm/vault-keeper). Optional.

`class-recap` adds five more the first time you use it: the series name and calendar title, the
regulars who usually come, where the plan or decks live, the channel the recap goes to, and an
optional log file for the series.

Your answers go to `~/.claude/meeting-clerk/profile.md`, in your home folder rather than next to the
notes, so the profile can never be committed with them by accident. Run `/meeting-clerk-init` to
change it later. `profile.example.md` shows a filled one with invented details.

## How it works

1. **Find the meeting** in Google Calendar. The Gemini doc is usually attached to the event. If not,
   it searches Drive, then your Downloads folder. If the notes are not ready yet (Gemini can take a
   while after the meeting ends), it says so and stops.
2. **Freeze the record.** It downloads the doc as markdown and splits it into `quick-notes.md`,
   `full-notes.md`, `transcript.md` and an `images/` folder. That folder is never edited again.
3. **Check it is complete.** It compares where the transcript ends with how long the meeting was.
   A recording that stopped early is marked partial, with the exact cut-off.
4. **Read every line**, in chunks. Decisions, action items, open questions, numbers, promises you
   made, and quotes worth keeping, each with its timestamp.
5. **Show you what it understood**, in the chat, including what it left out and what it is unsure
   of. You add, remove or fix until it is right.
6. **File it** only after your yes: one notes file, a row in your sources log if you keep one, and a
   hand-off to your follow-up skill if you named one.

`class-recap` uses steps 1 to 4, then writes an honest `outcome.md` (what the room actually
learned, what was planned and skipped, homework, open commitments) and a recap your group can learn
from, and puts the recap in your Slack drafts or in the chat. You send it.

## What it promises

- **Nothing outside the raw folder is written until you say yes** to its summary.
- **The raw record is frozen.** The split script never overwrites a file. Corrections go in the
  notes, never in the record.
- **Invited is not attended.** The invite list is never written up as who came.
- **Unknown names are flagged, not guessed.** Gemini often labels a room microphone instead of a
  person, or mishears a name. A name that is not on the invite is treated as a mishearing until you
  confirm it.
- **A hedge stays a hedge.** "I'll look at it" never becomes a deadline in the notes or the recap.
- **Your keep-out list stays out** of the notes and the recap. The raw record keeps what was said.
- **`class-recap` never posts on its own.** It drafts, and you send. Your yes covers one message
  and never carries to the next. A rerun after a draft or a post stops instead of drafting again.
- **Files in Downloads are copied, never moved.**
- **It never commits and never pushes.** If your notes are in git, reviewing the diff is your gate.

## Limits

- **Only tested on Google Meet with Gemini notes**, with English-language exports. Zoom, Teams,
  Otter, Fireflies and other note-takers are not supported.
- **The split script relies on the shape of Drive's markdown export**: tabs that start with a date
  line like `Mar 3, 2026`, and a "Transcription ended after" line. If Google changes that shape,
  the script stops with a message rather than guessing, and the skill asks you to check the export
  by eye.
- **Speaker labels are often wrong.** The skill tells you what it is unsure of, but you are the one
  who knows who said what.
- **Recap drafts go to Slack only.** For any other channel, the recap is pasted in the chat.
- **No scheduler ships.** You run it by hand after the meeting. If you set up a scheduled run
  yourself, keep in mind it runs an agent with live access to your Drive and chat, with nobody
  watching.

## Tests

```
python3 -I tests/test_scripts.py
bash tests/test-check-leaks.sh
bash scripts/check-leaks.sh
```

The script tests run `split_export.py` against a made-up export in `tests/fixtures/`.

## License

MIT. See [`LICENSE`](LICENSE).

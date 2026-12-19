---
name: meeting-clerk
description: Wrap up a work meeting held on Google Meet with Gemini notes. Finds the meeting in Google Calendar, pulls the Gemini quick notes, full notes and transcript from Google Drive, freezes them into a raw folder, reads the whole transcript, shows the user what it understood, and files the version they approve as a notes file in the right place. Use when the user says "wrap the meeting", "wrap the <name> call", "the meeting is done", "save this meeting", "write up today's sync", or runs /meeting-clerk. The class-recap skill uses it for the fetch, freeze and read part. Writes nothing outside the raw folder until the user says yes. Never commits or pushes.
compatibility: Needs Google Calendar and Google Drive access, Gemini notes turned on in Google Meet, and python3 for the split script. In Claude Code these are the claude.ai Google Calendar and Google Drive connectors named in the steps. Other agents need their own connectors for these two services.
---

# Meeting Clerk

A meeting ends. Two things should happen while it is fresh: the full record gets saved, and the
right place in the user's notes learns what changed. This skill does both, and the user checks the
second one before it lands.

What it writes: a frozen raw folder with the quick notes, full notes, transcript and screenshots;
one distilled `-notes.md` file; and, if the user keeps one, a row in a sources log.

## The profile: read it first, every time

`~/.claude/meeting-clerk/profile.md` says where records go, how to route a meeting to a project,
which log gets a row, what stays out of the notes, and which skill (if any) gets the notes after.

**If it does not exist, run Onboarding (next section) first,** then carry on with the meeting the
user asked about.

## Onboarding

Run this when no profile exists, or when the user runs `/meeting-clerk-init`. In update mode, read
the existing profile first and ask only about what changed or is missing. Never overwrite a field
the user did not mention.

Look at their folders yourself before you ask, so you can propose answers instead of asking blind.
One topic per message. Five questions:

1. **Where meeting records go.** The root folder and the layout. The default:
   - raw record: `meetings/raw/YYYY-MM-DD-<slug>/`
   - notes: `meetings/YYYY-MM-DD-<slug>-notes.md`

   If they keep one folder per project, offer the per-project shape instead:
   `<project>/raw/meetings/YYYY-MM-DD-<slug>/`, with the notes in the project's `meetings/` folder
   or its root. Also ask who can read that folder: only them, or their employer or team too (a work
   laptop, a shared drive, a work repo).
2. **Routing.** Do they keep a project index (one file that lists projects with keywords)? Use it
   as the router. If not, take a short keyword list per project, or "everything goes to the
   meetings folder".
3. **A sources log.** Do they keep a file per project that lists every source (for example
   `sources.md`)? If so, each wrapped meeting adds a row there. If not, skip it.
4. **What stays out of the notes.** Propose the defaults and let them edit: pay or review talk,
   anyone's career plans (theirs included), criticism of a named person, health or personal
   matters. The raw copy keeps what was said. The notes do not.
5. **What happens after filing.** Optional: a skill that should get the new notes file. For
   example `vault-groom` from Vault Keeper, to update status files and indexes, or
   `case-study-scribe`, for tagged decisions and wins. Default: none.

Write the profile, show it to the user, then go on with the meeting:

```markdown
---
updated: YYYY-MM-DD
---
# Meeting Clerk profile

## Records
root: <folder>
raw: meetings/raw/YYYY-MM-DD-<slug>/
notes: meetings/YYYY-MM-DD-<slug>-notes.md
readable-by: me only | my employer or team too

## Routing
index: <file> | keywords | none
keywords:
- <project>: <keyword>, <keyword>

## Sources log
file: <project>/sources.md | none

## Keep out of the notes
- pay or review talk
- anyone's career plans, mine included
- criticism of a named person
- health or personal matters

## After filing
hand-off: <skill name> | none
```

The profile lives in the home folder, not next to the notes, so it can never be committed with
them by accident. The repo this skill comes from has a filled example, `profile.example.md`.

## Hard rules

- **The keep-out list stays out.** Transcripts are the riskiest input there is, because people
  speak off the cuff. Nothing on the profile's keep-out list goes into any file you write outside
  the raw folder. The raw copy keeps what was said. If the transcript holds the user's own pay,
  review or job-search talk and `readable-by` says others can read the folder, stop and tell the
  user before anything else. They decide whether the raw copy stays.
- **The user approves before you file.** Nothing outside the raw folder gets written until they
  say yes in Step 5.
- **The raw folder is frozen.** The split script never overwrites. Corrections go in the notes file.
- **Never commit, never push.** If the folder is in git, the user reviews the diff.

## Step 1: find the meeting

1. The user names the meeting, or says "today's" or "the last one". Search the calendar:
   `mcp__claude_ai_Google_Calendar__search_events` with the name. No name: list today's events that
   have ended (`mcp__claude_ai_Google_Calendar__list_events`) and ask which one.
2. From the event, keep: title, date, start and end time, organiser, attendees, and the
   `attachments` entry titled `Notes by Gemini`. Its `fileUrl` holds the doc ID (`/d/<id>/`).
3. **The attendee list is who was invited, not who came.** Never write it up as attendance.
4. No attachment: `mcp__claude_ai_Google_Drive__search_files` with
   `title contains '<title>' and title contains 'Gemini'`. Two hits for one doc is normal: one is
   often a shortcut. Use the Google Doc, or the shortcut's `shortcutDetails.targetFileId`.
5. Not in Drive: the user may have saved it by hand. Check `ls -lat ~/Downloads | head -12`. Copy
   from Downloads, never move.
6. Still nothing: Gemini can take tens of minutes after the meeting ends to write its notes. Say so
   and stop. This is not a failure.

Checked on real meetings: the calendar event carries the Gemini doc as an attachment. Both
connectors must be signed in to the Google account that holds the meeting, which is often a work
account rather than a personal one.

## Step 2: pick the home

1. If the profile has a router (an index file or keywords), match the meeting to a project. Tell
   the user your pick and the reason in one line. They confirm.
2. If that project has its own rules file (an `AGENTS.md`, a `CLAUDE.md`, a README with rules),
   read it before you write anything there.
3. Raw folder: the profile's pattern. The slug is 2 to 4 kebab-case words about what the meeting
   was for, not the calendar title (`2026-03-03-export-scope-call`).
4. No project fits: the profile's default meetings folder.
5. Called from `class-recap`: it sets the folder. Skip this step.
6. The raw folder already exists: this meeting is already frozen. Do not download again. Go to
   Step 4.

## Step 3: download and freeze

1. `mcp__claude_ai_Google_Drive__download_file_content` with `exportMimeType: text/markdown`. The
   tool saves the export to a local file and gives you the path.
2. Run the split script that sits next to this file:

   ```bash
   python3 -I <this skill's folder>/split_export.py "<downloaded file>" "<raw folder>"
   ```

   It writes `quick-notes.md`, `full-notes.md`, `transcript.md` and `images/`, and prints the
   transcript's end time. It never overwrites a file that is already there.

What the export looks like (checked on real meetings): one file holds all three tabs in order
(quick notes, full notes, transcript). The screenshots sit as base64 text at the very end, after
the transcript, but the full notes use them. The script cuts the tabs apart, decodes the
screenshots into `images/`, and puts each image link in the file that uses it.

Older meetings have a separate transcript doc. Download both and run the script on each, into the
same folder. If the script names fewer files than you expected, open the export and check by eye.

Do not keep the base64 and do not use the HTML export. Base64 makes the file unreadable and does not
diff. The HTML export needs a person to click Download.

## Step 4: read the whole transcript

**First, check the record is complete.** Compare the end time the script printed against the
event's length. Well short means the recording stopped early and the record is partial. Say so in
the notes header with the exact cut-off. Write only what is in the record. A plan or an agenda is
not evidence of what was said.

**Then read every line.** Chunks of about 300 lines. No skimming, no reading only the headings. The
things worth keeping are almost never in Gemini's summary.

**Gemini gets speakers wrong.** It often labels a meeting room's microphone (a name like `Room 4B`)
instead of the person, and sometimes invents labels like `SPEAKER_2`. Infer the speaker from what
they say, and say when you are not sure. A name that is not on the invite list is a mishearing
until the user confirms it.

Pull out as you read:
- **Decisions**, whoever made them. Tag `#decision`.
- **Action items**: who, what, and a date only if someone said it out loud.
- **Open questions** and anything left "not concluded".
- **Wins and numbers.** Tag `#win`, `#metric`. A number nobody sourced is "said in the room".
- **Promises the user made.** They vanish otherwise. The user is the attendee the invite marks as
  them.
- **What changes for the project**: scope, owners, dates, designs.
- **Direct quotes** where the exact wording matters, with the timestamp.

## Step 5: show the user what you understood

In chat. No file yet. Use this shape:

```
<Meeting title>, <date>, <length>
Project: <project>   Record: full | partial (stops at HH:MM:SS)

What it was about: <1 to 2 lines>
Decisions:        <each with timestamp>
Action items:     <owner: task (date only if said)>
Open questions:
What changes for <project>: <the status lines that would change>
Left out:         <what you kept out under the keep-out list, or "nothing">
Not sure:         <unclear speakers, misheard names, gaps>
```

Then ask: "Add, remove or fix anything?" Apply their changes and show the result again. Repeat
until they say yes. A hedge in the room stays a hedge: never turn "I'll look at it" into a deadline.

## Step 6: file the approved version

On the user's yes:

1. **Write the notes file** at the profile's notes path. Name: `YYYY-MM-DD-<slug>-notes.md`, the
   same slug as the raw folder. Frontmatter:

   ```yaml
   ---
   source: ai-assisted
   project: <project>
   type: note
   created: YYYY-MM-DD
   tags: [decision]        # the signal tags that appear in the body
   ---
   ```

   Header lines: date and time, who was invited (say "invited"), the raw folder path, and full or
   partial record. Body: the version the user approved.
2. **Add a row to the sources log**, if the profile names one: the meeting, a one-line gist, the raw
   path and the notes path, the date checked. Copy the shape of the rows already there.
3. **Hand off**, if the profile names a skill: give it the new notes file. Do not do its job as
   well. No hand-off: tell the user which lines in the project's status file this meeting changes,
   so they can update them.

## Step 7: report

Tell the user, in short lines: where the raw files are, where the notes file is, what the hand-off
changed, and anything still open (a partial record, unclear speakers, their own promises).

## Never

Never write the invite list up as attendance. Never turn a hedge into a deadline. Never edit the
raw folder. Never move a file out of Downloads. Never commit or push.

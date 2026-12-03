# getquin Wrapped

A Claude skill that turns your [getquin](https://www.getquin.com) portfolio into an animated,
Spotify-Wrapped-style story: vertical slides with your return, investing style, best trade,
costliest lesson, winners, composition and dividends.

It works with any getquin account, any portfolio and any currency. The slides are in English,
and Claude translates them if you talk to it in another language.

## What you need

- **Claude** with skills enabled (claude.ai, Claude Desktop or Claude Code).
- **A browser Claude can read**, such as the [Claude in Chrome](https://claude.ai/chrome)
  extension, with you **already logged in** to [app.getquin.com](https://app.getquin.com).
  Claude never types your password: if it sees the login page, it stops and asks you to log in.
- **Python 3** (standard library only) where Claude runs code, to build the HTML page.
- *Optional, only for the Instagram video:* Playwright (Chromium) and ffmpeg.

## Install

1. Download [`getquin-wrapped.zip`](https://github.com/giuschil/getquin-wrapped/releases/latest/download/getquin-wrapped.zip).
2. In Claude: **Customize → Skills → + → Upload a skill**, and pick the zip.
   In Claude Code you can instead unzip it into `~/.claude/skills/`.

## Use

Open getquin in Chrome, then ask Claude:

> Make a wrapped of my getquin portfolio

Three versions are available:

| Version | Shows | For |
|---|---|---|
| full (default) | every number | you |
| privacy | percentages and counts, no money amounts | the getquin feed |
| social | only the overall gain rounded to thousands ("+9k"), names half-masked | Instagram, also as a vertical video |

Ask for "the privacy version" or "the social version" when you want to share it.

## Your data

- The skill **only reads** the getquin dashboard. It never adds, imports or sells anything,
  and never enters credentials.
- The numbers are written to a local `data.json` and a local HTML page. Nothing is uploaded
  unless you ask Claude to publish or share it.
- This repository contains no personal data: `examples/example_data.json` is made up.

## Files

- `SKILL.md`: instructions Claude follows.
- `scripts/build_wrapped.py`: builds the HTML story from `data.json`.
- `references/schema.md`: the `data.json` format.
- `examples/example_data.json`: a made-up portfolio to try the script:
  `python3 scripts/build_wrapped.py examples/example_data.json wrapped.html`

Not financial advice. getquin is a trademark of its owner; this project is not affiliated with getquin.

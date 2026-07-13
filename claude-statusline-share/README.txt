How to set up this status line on another laptop
--------------------------------------------------

1. Copy statusline-command.sh to: ~/.claude/statusline-command.sh
   (create the ~/.claude directory first if it doesn't exist)

2. Open (or create) ~/.claude/settings.json on the new laptop.
   Add the "statusLine" key from settings-snippet.json into it.
   - If settings.json already has other keys, just merge this one in,
     don't overwrite the whole file.
   - If settings.json doesn't exist yet, you can just copy
     settings-snippet.json's contents in as the whole file.

3. Make sure `git` is installed and on PATH (needed for the branch segment).

4. Restart/open a new Claude Code session — the status line should show:
   directory | git branch | model | 5h usage + reset time | 7d usage
   (the 5h/7d usage segments only appear after the first message in a
   session, since that data isn't available on the very first render)

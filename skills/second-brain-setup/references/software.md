# Software

What to install, from where, and how to check it. Install only from the official source. Before running any installer, tell the user what it is and wait for yes. Check commands go in the terminal; each prints a version when the tool is installed.

## obsidian
Required. The app that shows and edits the vault.
- All systems: download from the official site and install like any app.
```
https://obsidian.md/download
```
- Check: open the app. First run: "Open folder as vault" and choose the vault folder.

## git
Required. Keeps every version and talks to GitHub.
- macOS: run this, then click "Install" in the window that appears (Apple's command line tools):
```
xcode-select --install
```
- Windows: install Git for Windows (it also brings Git Bash, which the sync job uses):
```
https://git-scm.com/download/win
```
- Linux (Debian/Ubuntu):
```
sudo apt install git
```
- Check:
```
git --version
```

## python
Required, 3.9 or newer. Runs the setup, the backup and the health check.
- macOS: comes with the command line tools above (`python3`). Or the official installer:
```
https://www.python.org/downloads/
```
- Windows: install from python.org and tick "Add python.exe to PATH". Then use `py` instead of `python3`.
- Linux: usually already there.
- Check:
```
python3 --version
```

## gh
Recommended when the GitHub copy is on. The GitHub command line: signs in through the browser and creates the private repo.
```
https://cli.github.com/
```
- Check, then sign in:
```
gh --version
```
```
gh auth login
```

## google-drive
Needed for the Drive backup (macOS, Windows). Install "Google Drive for desktop" and sign in; it shows your Drive as a folder.
```
https://www.google.com/drive/download/
```
- Linux has no official app: use a folder synced by another tool and set `backup.drive_root`, or turn the backup off.

## claude-code
Claude in the terminal and the Claude desktop app. Official install guide:
```
https://docs.claude.com/en/docs/claude-code/setup
```
- Check:
```
claude --version
```

## codex
OpenAI Codex CLI and app. Official guide:
```
https://developers.openai.com/codex
```
- Check:
```
codex --version
```

## antigravity
Google Antigravity (desktop app). Download from:
```
https://antigravity.google/
```
- Check: the app opens. Its settings folder is `~/.gemini/`.

## gemini-cli
Google Gemini CLI. Official guide:
```
https://github.com/google-gemini/gemini-cli
```
- Check:
```
gemini --version
```

## other LLM tools
Any tool that reads `AGENTS.md` or Agent Skills works the same way. Add its settings file to the user's notes with `01 LLM Rules/06 Adapter template.md`.

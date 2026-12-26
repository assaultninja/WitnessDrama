# Witness Drama: build guide

A script mod for The Sims 4. The source code is in `src\witness_drama`. Building
packs it into one file that the game can load.

## Quick version

Open PowerShell and run:

```powershell
cd D:\Development\WitnessDrama
.\python37\python.exe -I tests\test_logic.py
.\python37\python.exe -I build.py
```

Then exit the game and copy the new file into your `Mods` folder (see "Install").

## Commands

| Command | What it does | What you should see |
|---|---|---|
| `.\python37\python.exe -I tests\test_logic.py` | Checks the mod's rules without the game | `OK` on the last line |
| `.\python37\python.exe -I build.py` | Creates the mod file | `Built ...\WitnessDrama.ts4script` |

- Always use the Python in the `python37` folder. The game needs Python 3.7, and
  `build.py` stops if you use another version.
- Run both commands from the `WitnessDrama` folder.
- If the tests end with `FAILED`, fix that before you build.
- A `ResourceWarning` during the tests is harmless.
- The tests use a stand-in for the game. Passing them does not prove that
  animations or pop-ups work in the real game.

## Change something

1. Edit a file in `src\witness_drama`. Most numbers are in `drama_config.py`.
2. Optional: change the version in `src\witness_drama\__init__.py`, so you can tell
   in the game which build is running.
3. Run the tests, then build.

Files ending in `_lines.py` contain the dialogue, so they have spoilers.

## Install

1. Save, then exit the game completely.
2. Copy this file:
   `D:\Development\WitnessDrama\build\WitnessDrama\WitnessDrama.ts4script`
3. Paste it into your `Mods` folder and choose **Replace**:
   `Documents\Electronic Arts\The Sims 4\Mods`
4. Start the game and load your save.
5. Press Ctrl+Shift+C and type `drama.status`. It shows the version that is running.

Keep the `WitnessDrama_<number>.json` files in `Mods`. They hold the Sims' memories
for each save. Script mods must be turned on in the game options.

## If something goes wrong

| Problem | Try this |
|---|---|
| `Run this with Python 3.7` | Use `.\python37\python.exe`, not `python` |
| `drama.status` is not recognised | Check that script mods are on and that the file is in `Mods`, at most one folder deep |
| `drama.status` shows an old version | The file was not replaced. Exit the game and copy it again |
| Something odd happens in the game | Look in `WitnessDrama.log`, in the same folder as the mod file |

## Test commands in the game

Press Ctrl+Shift+C to open the cheat box.

| Command | What it does |
|---|---|
| `drama.status` | Shows the version and the number of memories |
| `drama.list` | Lists the latest memories |
| `drama.why` | Shows the mod's latest decisions |
| `drama.pairs` | Lists pairs whose kiss would count as an affair |
| `drama.confront` | Skips the wait before confrontations |
| `drama.again` | Lets past confrontations happen again |
| `drama.mood attracted` | Sets how witnesses feel, then replays. Also `supportive` or `hurt` |
| `drama.romance` | Plays the next romance step without waiting |
| `drama.kiss` | Goes straight to the kiss step |
| `drama.gossip` | Lets witnesses gossip without waiting |
| `drama.settings` | Shows the settings |
| `drama.set my_choices off` | Changes a setting. Also `npc_stories`, `npc_messages` and `try_messages` (which romantic actions failed, and why), `on` or `off` |
| `drama.clear` | **Deletes all memories** for this save |

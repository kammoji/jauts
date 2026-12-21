<p align="center"><img src="jauts-logo.png" alt="JAUTS!" width="560"></p>

# A single-player mode patch for AUTS the ultimate stress relief game

AUTS is a legendary Finnish cave-flying shooter for DOS from 1995: V-shaped ships, gravity, split screen
and an arsenal of wonderful weapons. The original game never had a single-player mode so a friend was always
required to play.

Not anymore. This patch adds computer-controlled ships. Up to 4 of them.

<p align="center">
<img src="screenshots/gameplay.png" alt="Split-screen match with a red, a green and a yellow ship" width="640"><br>
<sub>Three computer pilots in the same fight, one view for each ship. Game and graphics © 1995 Jaakko Lyytinen / The KUDOS.</sub>
</p>

**The game is not included.** You need your own copy of the original, version 1.20.

## Install in DOSBox

1. Install [DOSBox](https://www.dosbox.com) if you don't have it yet.
2. Download the original game, [`auts120.zip`, from the Internet Archive](https://archive.org/details/auts120),
   and unzip it to a folder.
3. Download [`JINSTALL.COM`](https://github.com/kammoji/jauts/raw/main/JINSTALL.COM) to the same folder.
4. Start DOSBox and type the lines below, with your own folder on the first line.

On Windows, if the game is in `C:\games\auts`:

    mount c C:\games\auts
    c:
    jinstall
    jauts

On Linux or macOS, if the game is in `~/auts`:

    mount c ~/auts
    c:
    jinstall
    jauts

That's it. The installer makes a new file, `JAUTS.EXE`. Your original `AUTS.EXE` is not changed. Next time,
skip the `jinstall` line.

Windows can't run DOS programs from the Command Prompt, so use DOSBox on Windows too.

If the game runs slowly, press Ctrl+F12 in DOSBox to speed it up.

## Play

The green ship is an Easy computer player from the start, so you can go straight to a match and fly the
red ship. These are the keys of player one, the red ship:

| Key | Player one, red ship |
|---|---|
| Numpad 8 or ↑ | Thrust |
| Numpad 4 and 6, or ← and → | Turn |
| Right Shift | Gun |
| Numpad 5 or ↓ | Special weapon |

To choose who flies each ship, open **Player Setup**, move to the ship and press **SPACE**:

- keyboard or joystick: human
- **E**: Easy
- **M**: Medium
- **J**: Jauts!

<p align="center">
<img src="screenshots/player-setup.png" alt="Player Setup menu with a keyboard icon and the letters E, M and J" width="640"><br>
<sub>Player Setup: a human in the red ship against Easy, Medium and Jauts! pilots. Game and graphics © 1995 Jaakko Lyytinen / The KUDOS.</sub>
</p>

All four ships can be computer players. As in the original, the match ends when the last ship flying lands
on a pad.

## Good to know

- Only version 1.20 can be patched (`AUTS.EXE`, 123,936 bytes). The installer checks this for you.
- The patched game needs about 25 KB more conventional memory than the original.
- Tested in DOSBox 0.74-3. Not tested on a real DOS computer.

## Source code

| File | What it is |
|---|---|
| [`src/bot.c`](src/bot.c) | The computer pilot |
| [`src/entry.asm`](src/entry.asm) | Entry point between the game and the pilot |
| [`src/build.py`](src/build.py) | Patches the game and builds the installer |
| [`src/install.asm`](src/install.asm) | `JINSTALL.COM` |
| [`src/patcher_template.py`](src/patcher_template.py) | Python version of the installer |
| [`src/logo.py`](src/logo.py) | Draws the logo |
| [`test/`](test/) | Runs matches in a headless DOSBox and reads the game's memory (Linux) |

The pilot plays by the same rules as you: every frame it sets the same five controls (thrust, left, right,
gun and special weapon) that the keyboard does. It finds a route through the level, tries manoeuvres in a
copy of the game's flight physics, and aims ahead of its target.

The patch changes 198 bytes of `AUTS.EXE` and adds the pilot as a new code segment after the game's stack.
It also turns the floating "1.20" on the title screen into "1.20 JAUTS!", drawn with the game's own font,
and adds JAUTS! after the version number in the credits.

To build, you need Python 3, `nasm`, GNU binutils and a clang that can target 16-bit x86:

    python3 src/build.py path/to/AUTS.EXE build clang

This writes `build/JAUTS.EXE` and the installers in `dist/`.

## Kudos

All the glory belongs to the people who made AUTS:

- **Jaakko Lyytinen (A-MORE / The KUDOS)**: design, code and art
- **Olli Lyytinen (MIPS)**: sound effects, level design and beta testing
- **Karim Krikorian (Booli)**, **Kalevi Pesari & Co (IRON.IA & Co)**, **Erik Larismaa (Aegis)**,
  **Juha Larismaa** and **Jouni Jussila**: testing, ideas and support, as credited in the game's manual

Thank you for the stress relief!

AUTS is copyright 1995 Jaakko Lyytinen. Jauts! is an unofficial fan-made patch, not made or endorsed by the
original authors, and it contains no game files. The screenshots show the original game's graphics, which belong
to their authors. They are here only to show what the patch does.

## License

Jauts! is free software under the [GNU General Public License v3.0 or later](LICENSE). The license covers
this repository only, except for the game graphics seen in the screenshots. AUTS itself, and therefore the patched `JAUTS.EXE` too, stays copyright of its
original author, so do not share the game or the patched game.

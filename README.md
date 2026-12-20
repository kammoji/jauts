<p align="center"><img src="jauts-logo.png" alt="JAUTS!" width="560"></p>

# A single-player mode patch for AUTS the ultimate stress relief game

AUTS is a legendary Finnish cave-flying shooter for DOS from 1995: V-shaped ships, gravity, split screen
and an arsenal of wonderful weapons. It always needed a friend on the same keyboard.

Not anymore. This patch adds computer-controlled ships.

**The game is not included.** You need your own copy of the original, version 1.20.

## Install in DOSBox

1. Download the original game, [`auts120.zip`, from the Internet Archive](https://archive.org/details/auts120),
   and unzip it to a folder, for example `C:\GAMES\AUTS` or `~/auts`.
2. Download [`JINSTALL.COM`](https://github.com/kammoji/jauts/raw/main/JINSTALL.COM) to the same folder.
3. Start DOSBox and type (with your own folder on the first line):

       mount c ~/auts
       c:
       jinstall
       jauts

That's it. The installer makes a new file, `JAUTS.EXE`. Your original `AUTS.EXE` is not changed, and from
now on you only need to type `jauts`.

If the game runs slowly, press Ctrl+F12 in DOSBox to speed it up.

## Play

The green ship is an Easy computer player from the start, so you can go straight to a match and fly the
red one:

| Key | Red ship |
|---|---|
| Numpad 8 | Thrust |
| Numpad 4 and 6 | Turn |
| Right Shift | Gun |
| Numpad 5 | Special weapon |

To choose who flies each ship, open **Player Setup**, move to the ship and press **SPACE**:

- keyboard or joystick: human
- **E**: Easy
- **M**: Medium
- **J**: Jauts!

All four ships can be computer players. As in the original, the match ends when the last ship flying lands
on a pad.

## Good to know

- Only version 1.20 can be patched (`AUTS.EXE`, 123,936 bytes). The installer checks this for you.
- The patched game needs about 25 KB more conventional memory than the original.
- Tested in DOSBox 0.74-3. Not tested on a real DOS computer.

## Kudos

All the glory belongs to the people who made AUTS:

- **Jaakko Lyytinen (A-MORE / The KUDOS)**: design, code and art
- **Olli Lyytinen (MIPS)**: sound effects, level design and beta testing
- **Karim Krikorian (Booli)**, **Kalevi Pesari & Co (IRON.IA & Co)**, **Erik Larismaa (Aegis)**,
  **Juha Larismaa** and **Jouni Jussila**: testing, ideas and support, as credited in the game's manual

Thank you for the stress relief!

AUTS is copyright 1995 Jaakko Lyytinen. jauts is an unofficial fan-made patch, not made or endorsed by the
original authors, and it contains no game files.

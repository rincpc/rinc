# Setup

Puts Rinc onto a Fruit Jam board from this computer, with nothing else installed: its firmware, then
its SD card's files (the system apps, the library and the docs). Only the desktop Rinc has it. It does
what `rinc -setup-board` does, its steps on the screen.

Pick what to put on: the firmware and the files (a new board, or a new Rinc), the firmware only, or the
files only. The files can go over USB, to a board already running Rinc, or into a card in a reader on
this computer. Then Start.

The first time, the board isn't running Rinc yet, so it can't be restarted from here: Setup asks you to
put it in its bootloader by hand. Hold its BOOT button, tap RESET, then let go of BOOT. It shows up as a
drive named RP2350, and Setup goes on by itself. After that, a board running Rinc is restarted for you.

| key | |
|---|---|
| Tab | the next choice or button |
| Left, Right | change a choice |
| Enter | press the button |
| Esc | stop setting up (while it goes); else leave |

Stop works anywhere but while the firmware's being written: a board with half its firmware wouldn't
start. Only Rinc's own files on the card are replaced; your projects and saves stay.

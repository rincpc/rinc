# Log

What an app logged lately, and what Rinc said about it: a runtime error, say, or a picture that needed
more room. The system key with O opens it at the log of the app you were in, and Esc goes back there.

| key | |
|---|---|
| Left, Right | another app with a log (on App, at the top) |
| Tab | between the app and its log |
| Up, Down, Page Up, Page Down | move through it (the wheel too) |
| Home, End | its start, its end (where it opens: the newest) |
| Esc | back to the app |

Each app's log is the newest 4 KB of it, kept in the app's cache space (`/cache/<app>/log`), with a
`-- started` line each time the app starts (shown dim). Lines that say "error" are in the error color, and
long lines wrap.

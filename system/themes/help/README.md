# Themes

Themes (`system/themes/themes.rio`, a system app) picks the colors the system apps share: home, the
console, the editor, help, files and Themes itself. A theme gives a color to each **role** (the
background, text, the row picked, code's keywords and strings, and so on), so the apps look alike, and
code is colored the same everywhere. A new theme shows in each app as it starts.

## Picking one

The list has every theme, each with a few of its colors and its title, and the one picked shown at
the right: a little of home, of code and of help's text. The one in use has a mark at its left. The
buttons below do the rest; each has its letter, which works alone (or with Alt).

| key | |
|---|---|
| Up and down | pick a theme |
| Enter (or a click on the one picked), U | use it |
| E | edit it |
| N | a new theme, from this one: type its name, then Enter |
| A | rename one of yours (a copy gets a name of its own) |
| D | delete one of yours (not the one in use), once you've said yes; deleting a copy leaves the original |
| Tab | from the list to the buttons, and back |

## Editing one

Each role, with its color and its number, and the theme at the right as it changes:

| key | |
|---|---|
| Up and down | pick a role |
| Enter (or a click on the role picked), C | Colors, to pick its color |
| Left and right | the color before or after |
| Esc, B | back to the list |

Each change is saved as it's made. Rinc's own themes, and any installed app's, are locked: editing one
changes your copy of it instead, made the first time, and shown with a `+` after its title (Slate+)
until you rename it. Deleting the copy leaves the original as it was.

## Where themes are

A theme is a file, `<name>.theme.rio`, in a `themes` folder. Rinc's own are in
`/apps/rinc/themes/`, named `rinc/slate` and so on, and the ones you make in
`/save/rinc/themes/`, named `rinc/<name>`. Your copy of a locked one is the same file name in the
save space, named with a `+`: `rinc/slate+`. An app or a project can bring themes of its own, in its
`themes` folder: `chord/sunset`, or `chord+/sunset` for a project. The `theme` setting holds the name of
the one in use (none: Rinc's own colors, `rinc/steel`; Rinc's first, dark blue, is `rinc/blue`).

The file is Rio constants, and Rinc reads only those, never running it. Its first line is its title:

```rio fragment
# Slate: warm slate gray, with yellow and blue
bg*      :: 5    # dark gray
text*    :: 7    # white
accent*  :: 10   # yellow
```

A role a theme leaves out has Rinc's own color. The roles, as `pc.Role` lists them: `bg`, `bar`, `text`,
`soft`, `dim`, `faint`, `accent`, `heading`, `pick`, `select`, `link`, `error`, `ok`, `codeBg`, and for
code `code`, `punct`, `keyword`, `type`, `call`, `number`, `string` and `comment`. An app of your own can
use them too: `pc.theme(pc.Role.text)` is the text's color in the theme in use.

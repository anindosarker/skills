# Writing an item

For the lead: read this file before the first item of a session. It shows the best practices of [discuss.md](discuss.md), Item format, with made-up lines on the product of the example release: an app with a sidebar and settings pages. Each "Not this" line has a few words that say what is wrong with it. These are best practices, not rules.

## Contents
- Title
- Details
- Options
- Sentences
- An item that records a design
- A whole item

## Title

- Not this: `The sidebar is narrow again after each reload` (only the fault, not what the item changes).
- Not this: `Should the sidebar width go into local storage?` (how it is built, not why).
- Not this: `The settings pages have no search field` (what is today, not what changes).
- Not this: `The settings pages get a search field at the top of the sidebar that finds a page by its name or by the label of one of its fields` (26 words).
- This: `The sidebar keeps the width the user gave it, so that a reload does not reset it`
- This: `The settings pages get a search field, so that a user finds a page by its name`

## Details

- Not this: `The editor, the mail app and the file browser all keep the width.` (other apps as the reason).
- Not this: `sidebarState.width is not persisted.` (a name from the code, and no verb a reader can use).
- This: `Today the sidebar forgets its width at each reload. A user who works with a wide sidebar must drag it again every time.`
- Not this: a table that lists all 9 settings pages, while only 2 pages are wrong.
- This: `2 of the 9 settings pages open in a new tab. There the sidebar is not shown:` and one line for each of the 2 pages.
- This, the worst case as a small story: `A user changes the team name on a page that opened in a new tab. The user closes the tab before saving. The change is lost, and no message tells the user.`
- Not this: `Layout picker: 3 menus.` (no verb; the reader cannot tell what it means).
- Not this: `The sidebar is the bar on the left side of the app.` (the owner knows the sidebar already).

## Options

- Not this: `The 2 pages keep their new tab.`
- This: `The 2 pages keep their new tab. A user who closes that tab still loses a change that is not saved.` (it says what stays wrong).
- This, with the exact text of the screen: `The button on a closed sidebar shows "Open sidebar (Cmd+B)".`

## Sentences

- Not this: `Width unset: 240 px default.`
- This: `When the user never dragged the sidebar, its width is 240 px.`
- Not this: `The width is hydrated on mount.`
- This: `The app reads the saved width when the page opens.`
- Not this: `Saved per user, also on a new device.`
- This: `The app saves the width for each user. A user who opens the app on a new device gets the same width.`

## An item that records a design

Some items keep a design that the lead and the owner worked out in the talk: the pages, the fields, the steps and the choices of the lead. Such an item loses nothing: its facts, its code blocks and the choices of the lead all stay, also when the item is long. The lead changes the words only. It gives each line a verb, and it puts a plain word in place of a word of the code. It removes no line.

## A whole item

[Q42 of the example release](../example/v1.0.x/owner/queue/Q42-the-sidebar-has-no-shortcut-to-open-and-close-it.md) is one whole item written by these practices: the title says what changes and why, the details hold two facts, and the other option says what stays wrong.

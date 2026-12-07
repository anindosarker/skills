---
status: done
decision: D58
option: 1
decider: you
---
# Q42. A keyboard shortcut opens and closes the sidebar, as it does in the editor

## Notes

## Details

- Today the sidebar opens and closes only with a click on its button. No key does it.
- In a text field, `Cmd+B` already makes the selected text bold.

## Options:

1. Recommended: `Cmd+B` on macOS and `Ctrl+B` on every other system, as in the editor
   - The shortcut opens and closes the sidebar.
   - The open or closed state is kept across reloads.
   - While the cursor is in a text field, the shortcut does nothing. So `Cmd+B` still makes text bold there.
2. Change nothing
   - The sidebar has no keyboard shortcut. A user must still click its button to open or close it.

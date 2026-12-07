---
status: done
decision: D62
option: 1
decider: you
---
# Q49. A sidebar menu keeps its blur while it scrolls, so that its text stays easy to read

## Notes

- `styles/menu.css:1447`: the blur is inside the scroll container.

## Details

- Open the layout menu in the sidebar and scroll down in it. After a short scroll, the menu loses its blur, and the page behind it shows through its text.
- The likely cause is in the app's own styles: the blur is set on the part of the menu that scrolls, not on the menu itself.

## Options:

1. Recommended: fix the blur in the app's own styles
   - A translucent menu opened from the sidebar keeps its blur while its content scrolls.
   - `components/ui/` stays unchanged.
2. Fix the blur in `components/ui/`
   - The change is in `components/ui/`, not in the app's own styles. Every menu built on `components/ui/` changes too, also the menus that have no fault.

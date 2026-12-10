# 27: Sidebar menus keep their blur, tracker

Branch `v1.0/sidebar-menus-keep-their-blur`, worktree 07
Checks:
- Check: reproduced on the unchanged code, headless browser run of the layout menu: fail (the blur is lost after a scroll of 40 pixels)
- Check: the same run after the fix: pass
- Check: every sidebar menu, light and dark, headless browser run: pass
- Check: `git diff --stat origin/review -- apps/web/src/components/ui`: pass (no change)

## Attention

- Task 06 waits for the owner's look: the blur strength of a sidebar menu against the page, in light and dark. The branch is built and not merged; the layout menu in the sidebar shows it.

## Notes

- The cause was the one the task named: the blur was inside the scroll container. It is now on the menu surface.

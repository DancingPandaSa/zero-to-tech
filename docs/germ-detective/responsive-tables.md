# Responsive data tables (Virus Tracker)

The "Daily new cases" table (`frontend/components/BIDashboard.jsx`) and the "Daily testing data" table (`frontend/components/InfectionTrends.jsx`) have five numeric columns. On a phone they need more width than the screen offers.

## Options considered

| Option | Good | Bad | Chosen |
|---|---|---|---|
| Scroll the table inside its own box, date column sticky | Keeps every number and the table semantics (screen readers read rows and columns); no data hidden; one CSS change | Readers must scroll sideways on the smallest phones | **Yes** |
| Turn each row into a card on small screens | No sideways scroll | Long page (one card per day); compare-by-column is lost; duplicate markup or heavy CSS | No |
| Hide less important columns on phones | Fits | Hides data; which column is "less important" is a judgement the page should not make | No |
| Shrink the font until it fits | Simple | Below 14 px at 320 px; hard to read | No |

## What was done

- `frontend/css/bi.css`: `.daily-table-container` scrolls sideways with a scroll-shadow on the side that has more content; the date column (`th:first-child`) is `position: sticky; left: 0` so each row stays identifiable; at ≤640 px cells use `10px 8px` padding, 14 px text, and header labels wrap; `:focus-visible` outline on the container.
- The scroll box is keyboard-reachable and named: `role="region" tabIndex={0}` with `aria-labelledby="daily-cases-caption"` (BIDashboard) or `aria-label="Daily testing data"` (InfectionTrends).
- `<summary>` controls (table view toggles) are at least 44 px tall.

## Measurements (headless Chrome, static build, 2026-12-06)

Widths tested: 320, 375, 390, 430, 768, 1024, 1440 px, on all four pages.

| Check | Result |
|---|---|
| Page-level horizontal overflow | 0 px at every width, every page |
| Table at 320–430 px | Table is 388 px wide and scrolls inside its box; nothing clipped |
| Sticky date column | After scrolling the box 142 px, the date cell is still 2 px from the box's left edge |
| Smallest text | 14 px |
| Row height · summary height | 44 px · 44 px |
| CJK text on screen | None |

Known small item: the label-wrapped checkboxes are 20 px, but the clickable label around each is 44 px, so the target is large enough. The navigation's active link sits 3 px lower (its "pressed" style), still inside the viewport; not an overflow.

# Design

For someone at a sunny Austin bus stop with a phone: light, high contrast, quick to read.

- **Layout:** map and one side panel (24rem). On phones the map sits on top at 45% of the screen height.
- **The one loud thing:** late buses. They are the only large, filled markers, and they show the minutes late. Everything else stays quiet.
- **Colors:** ink `#17212b`, soft ink `#4d5a67`, lines `#d9dfe5`, late `#c2320e`, on time `#5d6b7a`, ahead `#2f6fc4`, focus `#1c5fb8`. The colors live at the top of `web/src/styles.css`.
- **Not color alone:** late buses also differ by size and a number.
- **Type:** the device's own font, 14px minimum, with even-width numbers.
- **Touch:** everything tappable is at least 44px tall.
- **Ideas borrowed from:** Refero web apps (a quiet frame) and the shadcn/ui dashboard (one panel, compact rows).

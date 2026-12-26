# Design

For someone at a sunny Austin bus stop with a phone: light, high contrast, quick to read.

- **Layout:** map and one side panel (25rem) with a soft shadow over the map. On phones the map sits on top at 45% of the screen height.
- **The one loud thing:** late buses. They are the only large, filled markers, and they show the minutes late. Every late bus keeps its number at any zoom. The number is part of the circle, so where buses overlap, the latest one covers the others. Everything else stays quiet.
- **Route numbers:** a small gray badge, like a sign on the front of a bus. It turns blue for the chosen route, and the map zooms to that route's buses.
- **Colors:** ink `#17212b`, soft ink `#4d5a67`, lines `#d9dfe5`, late `#c2320e`, on time `#23854a`, ahead `#2f6fc4`, focus `#1c5fb8`. The colors live at the top of `web/src/styles.css`.
- **Not color alone:** late buses also differ by size and a number.
- **Words:** "late" only means more than 5 minutes behind. Smaller delays are "behind". A route's delay is its typical (middle) bus, and says so.
- **Without the map:** choosing a route lists its buses and next stops in words, so the map is never the only way to see them.
- **Old data:** a warning sits right under the headline, never only at the bottom.
- **Type:** the device's own font, 14px minimum, with even-width numbers.
- **Touch:** everything tappable is at least 44px tall.
- **Ideas borrowed from:** Refero web apps (a quiet frame) and shadcn/ui (one panel, compact rows, a number badge beside a title and description). Details checked against Vercel's Web Interface Guidelines.

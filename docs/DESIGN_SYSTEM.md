# Workspace design system

Inter Variable is bundled locally. styles.css supplies base typography and temporary assessment styles. workspace.css owns the workspace layout, ink, indigo action color, muted text, line color, gap, radius, shadow, focus and transition variables. The persistent rail becomes a native modal navigation drawer below 961 px. Below 741 px forms stack, long values use full-width rows, and actions wrap. Reduced motion disables transitions.

Use the shared primary, outline, chip, card, stack, pair, row, inline, alert and badge classes. Give controls visible labels. Use native details, dialog, audio and file controls with keyboard focus. Errors use alert and running states use status. Avoid using color as the only way to communicate status. The home screen should never show a patient's share before opening the case.

Amounts are formatted as INR using en-IN. Flow paths are sized by the plotted amount divided by submitted expenses. Every ribbon traverses the expense, member, eligibility and payer columns once. Inter-column gaps have no monetary value. A zero has no ribbon. Amounts smaller than one pixel remain in the legend and accessible table. Use width checks plus visual review and one-line number assertions. See [browser checks](BROWSER_TESTING.md).

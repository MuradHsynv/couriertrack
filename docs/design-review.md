# Design review · 18 December 2026

The previous order screen used roughly the first 320 pixels for hierarchy,
actions and four metrics. Other statuses required a dropdown. At 1280 × 850
the eighth order was cut off. The login form had no password visibility control.
The first changes target these observed issues. The following are design
references, not claims of user research or conversion improvements.

| Task | Reference | Decision for CourierTrack |
| --- | --- | --- |
| Dispatch | [Onfleet map and sidebar](https://support.onfleet.com/hc/en-us/articles/360023669612-Map-Sidebar) | Keep map selection, stop editing and assignments together. |
| Planning | [OptimoRoute route editing](https://help.optimoroute.com/hc/en-us/articles/27746852898068-Plan-routes-with-drag-and-drop) | Retain dispatcher choice of start and stop sequence. |
| Map clarity | [Apple Maps guidance](https://developer.apple.com/design/human-interface-guidelines/maps) | Prioritize labels and controls. Keep a list available without tiles. |
| Table actions | [Carbon](https://www.carbondesignsystem.com/building-blocks/core/components/data-table/guidelines) and [Primer](https://primer.style/product/components/data-table/guidelines) | Put export and creation by the heading, density and filtering by the data. |
| Filters | [Linear](https://linear.app/docs/filters) and [Polaris](https://polaris-react.shopify.com/components/navigation/tabs) | Make common status slices visible with counts. Preserve the other filters. |
| Narrow screens | [USWDS tables](https://designsystem.digital.gov/components/tables/) and [Material desktop](https://m3.material.io/foundations/desktop/components) | Use labelled fields at phone width and an optional collapsed rail at desktop width. |
| Access | [GOV.UK password input](https://design-system.service.gov.uk/components/password-input/) | Allow password inspection while preserving password manager support. |
| Keyboard | [WAI modal dialogs](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/) and [Radix menus](https://www.radix-ui.com/primitives/docs/components/dropdown-menu) | Use native modal dialogs and an accessible menu for density. Test Escape and focus. |
| Touch | [WCAG target size](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum) | Keep touch controls comfortably spaced. Verify at 390px. |
| Status | [Carbon chart palettes](https://charts.carbondesignsystem.com/palettes) | Give every colour an accompanying label or number. |
| Empty states | [Atlassian](https://atlassian.design/content/writing-guidelines/empty-state/) | Give a way to recover from empty filtered results. |
| Typography | [Fontsource IBM Plex Sans](https://fontsource.org/fonts/ibm-plex-sans/use) | Self-host the family. Reserve monospace for codes and time. |
| Tracking | [USPS tracking guidance](https://faq.usps.com/articles/FAQ/Where-is-my-package) | Explain what the delivery state means without exposing staff data. |

Use the browser tests and real local records to verify the layouts. No paid
fonts, design kits, analytics scripts or remote font requests are needed.

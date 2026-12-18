# CourierTrack web

The Orders screen requires the order workspace API from PR #32 and the web
gateway from #30. Merge and retest those dependencies before release.
The original semester demo is still available at /demo. The React workspace
uses hash routes. Share a public link with /#/track?ref=CT-… so the code is
not sent in the page URL to Nginx. It is sent only to the tracking API.

From frontend, run npm ci, npm run check, npm test and npm run build.
For live development use npm run dev with the Compose gateway on port 8000.
The image builds with Node 24 and runs only Nginx. npm ci uses the committed lock.
Use npm run e2e with CT_TEST_URL set to a local isolated gateway and
CT_DISPOSABLE_DB=yes. The tests create couriers and orders. Install Chromium
with npx playwright install chromium or set CT_CHANNEL to chrome.
Never use a live company database for these tests.

The presentation layer uses React, TypeScript, Vite, Tailwind utilities,
Inter, Lucide, React Router, TanStack Query, React Hook Form and Zod.
Native dialog, select and form controls provide keyboard behavior. Scripts
and fonts are served locally. The dashboard uses actual server counts.
The current internal interface requires staff authentication before release.

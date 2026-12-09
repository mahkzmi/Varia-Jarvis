# VariaJarvis web preview

A responsive, bilingual (Persian RTL / English LTR) product UI preview for the VariaJarvis irrigation decision-support application.

## Important scope notice

- The default screen is a **demo experience**. Its farm, weather, soil, history and irrigation values are illustrative synthetic data.
- The demo does not issue operational irrigation recommendations or control equipment.
- Observation and profile form entries are held in browser session storage only in demo mode.
- Live API connection requires a deployed API, an allowlisted CORS origin, and a valid short-lived bearer token issued by a configured identity provider.
- The API currently requires a real owner resolver; this preview does not create user accounts or replace identity-provider authentication.

## Preview locally

Open `index.html` in a browser, or serve this directory with any static file server.

## API connection

Use the settings control to provide the API base URL and a short-lived access token. The app attempts to load the authenticated user's farms from `GET /v1/farms`. It never falls back to demo data silently after an API authentication or network error.

## UX and accessibility

- Responsive navigation and forms for mobile and desktop.
- Keyboard-operable controls, visible focus states, skip link and live status messages.
- Semantic landmarks, labelled form controls, RTL/LTR switching and reduced-motion support.
- Explicit source/provenance and synthetic-data notices.

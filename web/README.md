# VariaJarvis web application preview

A responsive, bilingual (Persian RTL / English LTR) web interface for the VariaJarvis irrigation decision-support application.

## Important scope notice

- The overview dashboard still contains clearly labelled synthetic reference values.
- Synthetic data does not represent farm measurements and must not be used as an operational irrigation recommendation.
- New profile and observation records are saved to the backend only after successful authentication and explicit user submission.
- The web application uses Supabase Auth email/password sign-up and sign-in; users do not paste access tokens manually.
- Access and refresh tokens are held in browser session storage. The app attempts refresh after an API 401 response and supports sign-out.
- The active Vercel preview origin must be present in Supabase Auth Redirect URLs and the backend CORS allowlist.

## Preview locally

Open `index.html` in a browser, or serve this directory with any static file server. For local API development, configure a local SQLite database and a Supabase project URL.

## Authentication and API connection

The browser uses the Supabase publishable key only. It signs users in through Supabase Auth, then sends the returned access token to the FastAPI backend. The backend verifies the token and scopes records to the authenticated user UUID.

The default API base is the hosted VariaJarvis API. The application loads the signed-in user's farms from `GET /v1/farms` after authentication. It does not accept a client-supplied owner ID as an authorization input.

Live sign-up, email confirmation, sign-in, refresh, sign-out and authenticated PostgreSQL CRUD still require end-to-end verification before a public launch.

## UX and accessibility

- Responsive navigation and forms for mobile and desktop.
- Keyboard-operable controls, visible focus states, skip link and live status messages.
- Semantic landmarks, labelled form controls, RTL/LTR switching and reduced-motion support.
- Explicit source/provenance and synthetic-data notices.

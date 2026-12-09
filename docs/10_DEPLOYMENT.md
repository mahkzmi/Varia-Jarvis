# VariaJarvis — deployment

## Customer-facing v1

- Vercel project: `variajarvis-preview`
- Repository: `mahkzmi/Varia-Jarvis`
- Root directory: `web`
- Build: static HTML/CSS/JavaScript
- No build command or runtime API dependency.
- Persian-first responsive interface with English switch.
- All calculator arithmetic runs locally in the browser; no user input is sent to a server or persisted.

## API foundation (not used by v1 web calculator)

The repository retains the FastAPI / Render / Supabase engineering foundation for future iterations. The v1 customer-facing calculator does not authenticate users or call that API. The API and database are not required for the calculator to operate.

## Security and privacy posture

The web app has no sign-up form, passwords, API keys, analytics, tracking scripts or server-side form submission. The Vercel static deployment applies security headers through `web/vercel.json`. Calculator inputs are held only in page memory.

## Product boundary

The current release calculates runtime for a pre-determined net water target. It does not prescribe that target, determine irrigation timing or control equipment. The calculation assumes representative measured emitter discharge and simultaneous operation of all emitters in the selected zone.

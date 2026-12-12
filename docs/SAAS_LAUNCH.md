# AgriCost cloud launch checklist

## Implemented in this release
- Email/password account creation and sign-in via Supabase Auth.
- Password reset request and recovery password update UI.
- One cloud workspace per account, stored in `public.agricost_workspaces`.
- Row Level Security enabled; authenticated users can access only the row whose `owner_id` equals `auth.uid()`.
- Local-first working copy remains available; changes are debounced and uploaded after sign-in.
- First sign-in handles an existing cloud/local data conflict with an explicit choice.
- Browser client uses a publishable key only. No service-role key is present in the static app.

## Required before public launch
1. In Supabase Authentication URL Configuration, set the Site URL to `https://agricost-varia.vercel.app` and add that exact origin to Redirect URLs. Also add the preview origin only if preview authentication is needed.
2. Confirm email delivery works, then test sign-up, confirmation, sign-in, password reset and password update in a real browser.
3. Test with two separate accounts. Confirm account A cannot read, update or delete account B's workspace. The database RLS policy is the security boundary; do not replace it with client-side filtering.
4. Test cloud/local conflict behavior, network loss, refresh, sign-out, and a second device. Current sync is a personal single-writer workspace with last-write-wins semantics; it is not collaborative real-time editing.
5. Enable leaked-password protection in Supabase Auth. Review Auth rate limits, email deliverability, backup/restore and database backup retention.
6. Publish reviewed Terms of Service, Privacy Policy, retention/deletion policy, support contact and incident process.
7. Add subscription state and entitlements on the server, not in browser JavaScript. Integrate a payment provider only after confirming merchant eligibility and obtaining the merchant account credentials and webhook signing secret.
8. Add automated browser E2E tests, monitoring/alerts, and a support process before taking paid customers.

## Commercial model to validate (not yet activated)
- Free: one farm, one active season, core profitability calculations and local storage.
- Grow: multiple farms/seasons, cloud backup/sync, exports and longer history.
- Team: shared access, roles, approvals and multi-user activity history.

These are proposed packaging boundaries, not live technical restrictions or paid plans yet. Do not advertise a subscription price or accept payment until server-verified entitlements, payment webhooks, refunds/cancellation, invoices/tax treatment and merchant eligibility are implemented and tested.

## Iran and international launch
Keep the product's calculation engine currency-neutral and keep each season in a single currency. For Iran, support toman/rial display and Persian number entry, but do not claim live FX conversion. Use a properly registered domestic merchant account for local payments. International payments require a merchant entity and provider account eligible under the provider's rules and applicable law; do not use intermediaries to bypass sanctions or restrictions. Obtain jurisdiction-specific legal and tax review before accepting money.

## Known technical limitations
- One private workspace per individual account; no shared farm/team workspace yet.
- Cloud sync is debounced and last-write-wins. Concurrent editing on multiple devices can overwrite newer data.
- No active subscription billing, server-side plan enforcement, invoices, team roles, or usage metering.
- Email confirmation and password reset depend on Supabase Auth URL and email-provider configuration.

# AgriCost by Varia Studio

**Farm economics, made clear.** AgriCost is an international-first, bilingual (English/Persian) crop-cost and profitability workspace. It supports multiple farms, crop seasons, currencies, area units and harvest units. Iran is explicitly supported through Iranian rial (IRR) and toman (IRT), Persian-language UI, Persian number entry in the interface, and local-first data handling.

## Product scope

- Farm and crop-season records.
- Variable and fixed/overhead expense ledger.
- Category-level cost breakdown.
- Revenue, gross margin, net profit and profit margin.
- Unit production cost and break-even selling price.
- Profit per harvested unit and return on costs.
- Cost-per-hectare analysis.
- Cross-season comparison (currencies remain separate).
- CSV expense export, print/PDF via browser, JSON backup and restore.
- English and Persian UI; responsive mobile layout.

## Financial definitions

For a season:
- **Revenue** = harvested quantity in kg × entered sale price per kg.
- **Total cost** = sum of all recorded season costs.
- **Gross margin** = revenue − costs explicitly classified as variable.
- **Net profit** = revenue − all recorded costs (variable + fixed/overhead).
- **Unit cost / break-even price** = total cost ÷ harvested kg.
- **Profit per kg** = net profit ÷ harvested kg.
- **Net profit margin** = net profit ÷ revenue × 100.
- **Return on costs (ROI)** = net profit ÷ total cost × 100.
- **Cost per hectare** = total cost ÷ area in hectares.

Area inputs support hectares, acres and square metres. Harvest inputs support kilograms, metric tonnes, quintals (100 kg) and pounds. Currency is selected per season from a broad list of ISO 4217 three-letter codes, including USD, EUR, GBP, CHF, JPY, CNY, AED, SAR, IRR and Iranian toman (IRT). The UI accepts Persian/Arabic digits and common decimal/grouping conventions. The product does not convert currencies or silently combine seasons with different currencies. Prices and expense amounts must use the selected season currency and sale price must be entered per kilogram of normalized harvest.

## Important boundaries

AgriCost is a recordkeeping and arithmetic tool, not accounting, tax, investment or agronomic advice. It does not infer missing costs, yield, market price, exchange rates, taxes, financing, depreciation schedules or labor valuations. Users decide which expenses are variable or fixed and should record family labor, land opportunity cost and depreciation when relevant. Gross margin is only as complete as the variable costs entered. Profit is before any taxes or financing costs not explicitly recorded.

## Privacy and storage

The app supports local-first use and an optional authenticated cloud workspace. Signed-in users can sync one private workspace across devices; Supabase Auth manages identity and Postgres Row Level Security restricts each workspace row to its owner. The browser still keeps a local working copy. Download JSON backups regularly. If you sign in on a device with different local records and an existing cloud workspace, the app asks which copy to keep. Never use shared/public devices for confidential business records.\n\nThe public client contains only a Supabase publishable key. No service-role key or payment secret is shipped to the browser. Cloud sync is not an end-to-end encrypted vault: the service provider stores workspace data in the database, protected by TLS, platform controls and RLS.

## Run locally

Open `web/index.html` in a modern browser, or serve the `web` directory with any static file server. No build step or runtime dependency is required.

## Tests

Requires Node.js:
```bash
node --check web/app.js
node --check web/calculator.js
node tests/test_agricost.cjs
```

## Deployment

Deploy the `web` directory as the static site root on a static hosting provider (for example, Vercel with the project root set to `web`). The repository still contains the historical VariaJarvis API as a separate legacy engineering artifact; it is not used by AgriCost v1. Do not deploy the legacy API as part of the AgriCost customer-facing product.

## Roadmap beyond v1

The cloud foundation now includes email/password authentication and a private, database-backed workspace per account. Before public paid launch, complete: (1) configure Supabase Auth Site URL and redirect allowlist for the production domain; (2) verify email confirmation and password recovery end-to-end; (3) run browser-level tests for sign-up, sign-in, sync, conflict handling and account isolation; (4) add a server-verified subscription provider and webhook-driven entitlements; (5) publish privacy, terms, retention and deletion policies; (6) configure monitoring, backups and support. Billing is deliberately not represented as active until merchant eligibility, payment-provider credentials and webhook verification are configured. For Iran, use a compliant domestic merchant account and a separate, legally eligible international merchant arrangement where available; do not route payments through a third party to bypass sanctions or provider restrictions.\n\nCurrency conversion, inventory, invoices, taxes, accounting integrations and agronomic recommendations remain outside the lean core product.

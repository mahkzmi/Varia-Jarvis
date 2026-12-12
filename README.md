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

Version 1 runs entirely in the browser. Farm records are stored in that browser's local storage and are not uploaded to a server. Clearing browser data or switching devices can remove access; use Download backup and keep the JSON file safely. Restoring a backup replaces the current local dataset. Do not use shared/public devices for confidential business records.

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

A multi-user cloud edition should add authentication, tenant isolation, database-backed records, audit history, encrypted backups and role-based access only after customer validation. Currency conversion, inventory, invoices, taxes, accounting integrations and agronomic recommendations are intentionally outside this lean first release.

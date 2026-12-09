# VariaJarvis — v1 product scope and release status

## Customer problem

VariaJarvis v1 is a single-purpose drip-irrigation runtime calculator. It converts a grower- or agronomist-defined net water target per palm into:
- Gross water volume per palm and for the selected irrigation zone.
- Total zone flow from measured emitter discharge.
- Theoretical zone runtime, rounded up to the next whole minute.

## Customer workflow

1. Enter the net target water volume per palm from an existing irrigation plan or qualified agronomist.
2. Enter emitter count per palm and measured emitter discharge.
3. Enter the application efficiency established for the system.
4. Enter the number of palms operated simultaneously in that irrigation zone.
5. Review, copy or print the result.

The Persian-first responsive page includes English, validates inputs, accepts Persian/Arabic numerals, and calculates entirely in the browser.

## Explicit non-goals

The v1 tool does not determine:
- When the orchard should be irrigated.
- The crop's net water requirement or irrigation interval.
- ETc, Kc, root-zone depletion, soil water status or rainfall.
- Pump/valve commands or automated irrigation control.

It assumes that all emitters in the selected zone run simultaneously and that the entered emitter flow is representative. Different zones or materially different emitter configurations must be calculated separately.

## Release status

The focused calculator is deployed as a public Vercel preview and has automated arithmetic, input-boundary, markup-contract and existing Python regression tests. It does not require user accounts, API credentials, a database, analytics or a server-side data transfer.

It is suitable for a **customer demonstration of the runtime-calculation tool** after the deployed preview and its primary mobile/desktop layouts are reviewed. It is not a validated agronomic irrigation-advisory system and must not be marketed as one. Before charging for the service, complete browser-based acceptance checks on representative devices and review the calculation workflow with at least one irrigation professional.

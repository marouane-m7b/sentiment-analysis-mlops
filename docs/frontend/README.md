# Frontend development

From `frontend/`, run `npm ci`, then `npm run dev`. Open the URL printed by
Vite. Use **Connect API** to load live model metadata from the backend.
The initial workspace is labeled demo data. Analyze text to request a real
prediction from the API.

Run `npm test` for API and data helper tests, and `npm run build` for TypeScript
validation and the production bundle. Node 22.15 or newer is required for the
TypeScript test runner. Set `VITE_API_URL` in `.env.local` if needed.

The interface uses React, TypeScript, Vite and CSS. Charts use inline SVG and CSS.
See [the API contract](../api-contract.md) for integration details.

# Frontend development

From `frontend/`, run `npm ci`, then `npm run dev`. Open the URL printed by
Vite. Live mode checks health and model availability on startup. Refresh models
after deployment. View demo opens a separate preview with analysis disabled.

Copy frontend/.env.example to frontend/.env.local to override VITE_API_URL.
Restart Vite after changes. This URL is public client configuration. Keep secrets out.
Run npm test for the client and storage tests. npm run build checks TypeScript
and builds the production bundle.

The models endpoint may provide accuracy, precision, recall and f1 as fractions
from 0 to 1. Missing or invalid values are omitted. Availability is independent
of metrics and version.

Up to 200 successful predictions including text are kept in this browser's
localStorage on this origin. Avoid sensitive input on shared devices. Clear
history from Prediction history and confirm deletion. If storage is blocked,
new predictions remain in memory until reload.

# Legacy web starter

These files remain only as reference material from the original hosted starter:

- `worker/index.ts`: Cloudflare Worker entry point.
- `db/`, `drizzle.config.ts`, `examples/d1/`: D1/SQLite examples, not the planned PostgreSQL backend.
- `.openai/hosting.json`: old hosting configuration.
- `app/chatgpt-auth.ts`, `app/_sites-preview/`: unused hosting helpers and preview components.

The active Vite configuration uses vinext Node standalone. It does not load
the Cloudflare or Sites plugins. The current dashboard does not import these
helpers; do not use them as Linux deployment or authentication instructions.
Their old dependencies are no longer direct dependencies in package.json.
They are retained for reference, not guaranteed to typecheck or run independently.
The active `tsconfig.json` explicitly excludes these paths and generated `dist`;
`npm run typecheck` checks the current Node dashboard in strict mode and runs in CI.

Use `docs/LINUX.md`, `Dockerfile.web` and `infra/compose.web.yaml` for the active
deployment path. Future application data belongs to the FastAPI/PostgreSQL
backend described in `docs/ARCHITECTURE.md`.

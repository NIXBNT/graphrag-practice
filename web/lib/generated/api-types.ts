/**
 * Reviewable TypeScript wire types for the checked FastAPI v1 contract.
 * Regenerate from `/openapi.json` with `npm run generate:client` when the
 * deployed contract changes. Domain view models remain in lib/types.ts.
 */
export interface components {
  schemas: {
    ApiMeta: { as_of?: string; correlation_id?: string; classification?: string };
    CursorPage: { items: unknown[]; next_cursor?: string | null };
    ErrorEnvelope: { error: { code: string; message: string; details?: unknown }; correlation_id?: string };
    BootstrapResponse: {
      identity?: Record<string, unknown>;
      capabilities?: string[];
      homepage?: Record<string, unknown>;
      as_of?: string;
      correlation_id?: string;
    };
  };
}

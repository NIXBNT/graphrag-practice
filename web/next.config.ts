import type { NextConfig } from "next";

const apiOrigin = process.env.API_ORIGIN ?? (process.env.NODE_ENV === "development" ? "http://127.0.0.1:8000" : undefined);

const config: NextConfig = {
  output: "standalone",
  outputFileTracingRoot: process.cwd(),
  poweredByHeader: false,
  async rewrites() {
    return apiOrigin
      ? [{ source: "/api/v1/:path*", destination: `${apiOrigin}/api/v1/:path*` }]
      : [];
  },
};

export default config;

import { betterAuth } from "better-auth";
import { nextCookies } from "better-auth/next-js";
import { Pool } from "pg";

// Better Auth owns the `auth` schema, connected as the boli_web role (NOBYPASSRLS, no access to tenant tables).
export const auth = betterAuth({
  database: new Pool({ connectionString: process.env.AUTH_DATABASE_URL, options: "-c search_path=auth" }),
  baseURL: process.env.BETTER_AUTH_URL,
  secret: process.env.BETTER_AUTH_SECRET,
  emailAndPassword: {
    enabled: true,
    minPasswordLength: 10,
    // TODO(open-question): F-001 requires email verification; needs a transactional email provider (packages/email).
    requireEmailVerification: false,
  },
  session: { expiresIn: 60 * 60 * 24 * 14, updateAge: 60 * 60 * 24 },
  rateLimit: { enabled: true, window: 60, max: 20 },
  plugins: [nextCookies()],
});

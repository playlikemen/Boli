// Create or update Better Auth tables in the `auth` schema on server start.
export async function register() {
  if (process.env.NEXT_RUNTIME !== "nodejs" || !process.env.AUTH_DATABASE_URL) return;
  const { auth } = await import("./lib/auth");
  const { getMigrations } = await import("better-auth/db/migration");
  const { runMigrations } = await getMigrations(auth.options);
  await runMigrations();
}

import { describeIssues, EnvSchema } from "./schema.js";

// Load .env into process.env (Node 24 built-in). Missing file is OK.
try {
  process.loadEnvFile();
} catch (err) {
  if ((err as NodeJS.ErrnoException).code !== "ENOENT") throw err;
}

const result = EnvSchema.safeParse(process.env);

if (!result.success) {
  console.error("Invalid configuration:");
  for (const line of describeIssues(result.error)) {
    console.error(`  - ${line}`);
  }
  process.exit(1);
}

// WARNING: contains secrets (wallet words, keys). Never log this object.
export const config = result.data;
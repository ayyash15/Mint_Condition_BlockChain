import { z } from "zod";

// Rules for every setting the service needs.
// Error messages describe the problem only. They never include the value.
export const EnvSchema = z.object({
  PORT: z.coerce.number().int().min(1).max(65535).default(4000),

  // Safety lock: only Preprod is allowed. Mainnet = real money.
  CARDANO_NETWORK: z.literal("preprod"),

  // Demeter (Blockfrost-compatible) endpoint: https, no trailing slash.
  CARDANO_PROVIDER_URL: z
    .string()
    .refine((v) => v.startsWith("https://"), { message: "must start with https://" })
    .refine((v) => !v.endsWith("/"), { message: "must not end with /" }),
  CARDANO_PROVIDER_KEY: z.string().min(1, "must not be empty"),

  // Testnet wallet: exactly 24 space-separated words.
  WALLET_MNEMONIC: z.string().refine((v) => v.trim().split(/\s+/).length === 24, {
    message: "must be exactly 24 space-separated words",
  }),

  // Shared secret the backend sends in the X-Service-Key header.
  SERVICE_KEY: z.string().min(32, "must be at least 32 characters"),

  CONFIRMATION_DEPTH: z.coerce.number().int().min(1).max(100).default(5),
  METADATA_LABEL: z.coerce.number().int().min(0).max(Number.MAX_SAFE_INTEGER).default(7410),
});

export type Config = z.infer<typeof EnvSchema>;

// Readable problems: variable NAME + reason, never the value.
export function describeIssues(error: z.ZodError): string[] {
  return error.issues.map((i) => `${i.path.join(".")}: ${i.message}`);
}
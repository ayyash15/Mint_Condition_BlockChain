import { describe, expect, it } from "vitest";
import { EnvSchema } from "../../src/config/schema.js";

const valid = {
  PORT: "4000",
  CARDANO_NETWORK: "preprod",
  CARDANO_PROVIDER_URL: "https://example.invalid",
  CARDANO_PROVIDER_KEY: "fake-provider-key",
  WALLET_MNEMONIC: Array.from({ length: 24 }, (_, i) => `word${i + 1}`).join(" "),
  SERVICE_KEY: "a".repeat(64),
  CONFIRMATION_DEPTH: "5",
  METADATA_LABEL: "7410",
};

function parse(overrides: Record<string, string | undefined> = {}) {
  return EnvSchema.safeParse({ ...valid, ...overrides });
}

function failedNames(overrides: Record<string, string | undefined>): string[] {
  const r = parse(overrides);
  return r.success ? [] : r.error.issues.map((i) => i.path.join("."));
}

describe("env validation", () => {
  it("accepts a valid config and converts numbers", () => {
    const r = parse();
    expect(r.success).toBe(true);
    if (r.success) {
      expect(r.data.PORT).toBe(4000);
      expect(r.data.CONFIRMATION_DEPTH).toBe(5);
      expect(r.data.METADATA_LABEL).toBe(7410);
    }
  });

  it("uses defaults for depth and label when omitted", () => {
    const r = parse({ CONFIRMATION_DEPTH: undefined, METADATA_LABEL: undefined });
    expect(r.success).toBe(true);
    if (r.success) {
      expect(r.data.CONFIRMATION_DEPTH).toBe(5);
      expect(r.data.METADATA_LABEL).toBe(7410);
    }
  });

  it("refuses mainnet", () => {
    expect(failedNames({ CARDANO_NETWORK: "mainnet" })).toContain("CARDANO_NETWORK");
  });

  it("rejects a provider URL that is not https", () => {
    expect(failedNames({ CARDANO_PROVIDER_URL: "http://example.invalid" })).toContain("CARDANO_PROVIDER_URL");
  });

  it("rejects a provider URL with a trailing slash", () => {
    expect(failedNames({ CARDANO_PROVIDER_URL: "https://example.invalid/" })).toContain("CARDANO_PROVIDER_URL");
  });

  it("rejects a missing provider key", () => {
    expect(failedNames({ CARDANO_PROVIDER_KEY: undefined })).toContain("CARDANO_PROVIDER_KEY");
  });

  it("rejects a wallet with 23 words", () => {
    const words23 = Array.from({ length: 23 }, (_, i) => `word${i + 1}`).join(" ");
    expect(failedNames({ WALLET_MNEMONIC: words23 })).toContain("WALLET_MNEMONIC");
  });

  it("rejects a short service key", () => {
    expect(failedNames({ SERVICE_KEY: "too-short" })).toContain("SERVICE_KEY");
  });

  it("never puts secret values in error messages", () => {
    const secret = "super-secret-short-value";
    const r = parse({ SERVICE_KEY: secret });
    expect(r.success).toBe(false);
    if (!r.success) {
      expect(JSON.stringify(r.error.issues.map((i) => i.message))).not.toContain(secret);
    }
  });
});
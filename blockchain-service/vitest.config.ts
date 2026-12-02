import { defineConfig } from "vitest/config";

// Fake values so tests never need (or touch) the real .env.
export default defineConfig({
  test: {
    env: {
      PORT: "4000",
      CARDANO_NETWORK: "preprod",
      CARDANO_PROVIDER_URL: "https://example.invalid",
      CARDANO_PROVIDER_KEY: "fake-provider-key",
      WALLET_MNEMONIC: Array.from({ length: 24 }, (_, i) => `word${i + 1}`).join(" "),
      SERVICE_KEY: "a".repeat(64),
      CONFIRMATION_DEPTH: "5",
      METADATA_LABEL: "7410",
    },
  },
});
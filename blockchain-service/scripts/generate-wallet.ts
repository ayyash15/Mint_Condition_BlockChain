import { MeshWallet } from "@meshsdk/core";
import { appendFileSync, existsSync, readFileSync } from "node:fs";

const ENV_PATH = ".env";

if (!existsSync(ENV_PATH)) {
  console.error("No .env found. Run this from the blockchain-service folder.");
  process.exit(1);
}

const current = readFileSync(ENV_PATH, "utf8");

// Safety: never overwrite an existing wallet (it may hold funds).
if (/^WALLET_MNEMONIC=/m.test(current)) {
  console.error("WALLET_MNEMONIC already exists in .env. Refusing to overwrite.");
  process.exit(1);
}

// Default brew() = 24 random words.
const words = MeshWallet.brew();
if (!Array.isArray(words) || words.length !== 24) {
  console.error("Expected 24 words from MeshWallet.brew(). Nothing was written.");
  process.exit(1);
}

// networkId 0 = testnet (Preprod). 1 would be mainnet.
const wallet = new MeshWallet({
  networkId: 0,
  key: { type: "mnemonic", words },
});
await wallet.init();

const address = await wallet.getChangeAddress();
if (!address.startsWith("addr_test1")) {
  console.error("Address is not a testnet address. Nothing was written.");
  process.exit(1);
}

// Write the secret words to .env only. They are never printed.
const prefix = current.endsWith("\n") ? "" : "\n";
appendFileSync(ENV_PATH, `${prefix}WALLET_MNEMONIC=${words.join(" ")}\n`);

console.log("Testnet wallet created. Secret words saved to .env (not shown).");
console.log("Your public Preprod address:");
console.log(address);
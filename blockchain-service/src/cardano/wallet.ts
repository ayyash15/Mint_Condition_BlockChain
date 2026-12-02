import { MeshWallet } from "@meshsdk/core";
import { config } from "../config/env.js";

// networkId 0 = testnet. The env schema already refuses anything but preprod.
export async function loadWallet(): Promise<MeshWallet> {
  const wallet = new MeshWallet({
    networkId: 0,
    key: { type: "mnemonic", words: config.WALLET_MNEMONIC.trim().split(/\s+/) },
  });
  await wallet.init();
  return wallet;
}
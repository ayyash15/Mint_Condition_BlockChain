import { getAddressUtxos, getLatestBlock } from "../src/cardano/provider.js";
import { loadWallet } from "../src/cardano/wallet.js";

const wallet = await loadWallet();
const address = await wallet.getChangeAddress();
const block = await getLatestBlock();
const utxos = await getAddressUtxos(address);

let lovelace = BigInt(0);
for (const u of utxos) {
  for (const a of u.amount) {
    if (a.unit === "lovelace") lovelace += BigInt(a.quantity);
  }
}

console.log(`Network tip: block ${block.height} (epoch ${block.epoch})`);
console.log(`Address:     ${address}`);
console.log(`UTxOs:       ${utxos.length}`);
console.log(`Balance:     ${Number(lovelace) / 1_000_000} tADA`);
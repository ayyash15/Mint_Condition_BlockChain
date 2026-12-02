import { config } from "../config/env.js";

export interface Utxo {
  tx_hash: string;
  output_index: number;
  amount: { unit: string; quantity: string }[];
}

export interface LatestBlock {
  hash: string;
  height: number;
  epoch: number;
  time: number;
}

// Carries the HTTP status. The message never includes the key.
export class ProviderError extends Error {
  readonly status: number;
  constructor(status: number, message: string) {
    super(message);
    this.name = "ProviderError";
    this.status = status;
  }
}

async function get<T>(path: string): Promise<T> {
  const res = await fetch(config.CARDANO_PROVIDER_URL + path, {
    headers: { "dmtr-api-key": config.CARDANO_PROVIDER_KEY },
    signal: AbortSignal.timeout(15_000),
  });
  if (!res.ok) {
    throw new ProviderError(res.status, `Provider returned HTTP ${res.status} for ${path.split("?")[0]}`);
  }
  return (await res.json()) as T;
}

export function getLatestBlock(): Promise<LatestBlock> {
  return get<LatestBlock>("/blocks/latest");
}

// A never-used address returns 404 from the provider: that means "no coins", not an error.
export async function getAddressUtxos(address: string): Promise<Utxo[]> {
  const all: Utxo[] = [];
  for (let page = 1; page <= 10; page++) {
    try {
      const batch = await get<Utxo[]>(`/addresses/${address}/utxos?count=100&page=${page}`);
      all.push(...batch);
      if (batch.length < 100) break;
    } catch (err) {
      if (err instanceof ProviderError && err.status === 404) break;
      throw err;
    }
  }
  return all;
}
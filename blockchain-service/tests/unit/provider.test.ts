import { afterEach, describe, expect, it, vi } from "vitest";
import { getAddressUtxos, getLatestBlock, ProviderError } from "../../src/cardano/provider.js";

afterEach(() => vi.unstubAllGlobals());

function mockFetch(status: number, body: unknown) {
  const fn = vi.fn(
    async () =>
      new Response(JSON.stringify(body), {
        status,
        headers: { "content-type": "application/json" },
      }),
  );
  vi.stubGlobal("fetch", fn);
  return fn;
}

describe("provider client", () => {
  it("calls the right URL and sends the key as a header", async () => {
    const fn = mockFetch(200, { hash: "h", height: 1, epoch: 2, time: 3 });
    await getLatestBlock();
    const [url, init] = fn.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe("https://example.invalid/blocks/latest");
    expect((init.headers as Record<string, string>)["dmtr-api-key"]).toBe("fake-provider-key");
  });

  it("treats 404 for an address as no UTxOs", async () => {
    mockFetch(404, { message: "not found" });
    await expect(getAddressUtxos("addr_test1xyz")).resolves.toEqual([]);
  });

  it("throws ProviderError on server errors without leaking the key", async () => {
    mockFetch(500, {});
    const err = await getLatestBlock().catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ProviderError);
    expect((err as ProviderError).status).toBe(500);
    expect((err as ProviderError).message).not.toContain("fake-provider-key");
  });
});

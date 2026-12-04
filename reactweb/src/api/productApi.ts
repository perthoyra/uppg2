/** A product in the catalog, as returned by pyapi's GET /api/products. */
export interface Product {
  id: string
  name: string
  price: number
}

/** Price for a product × quantity, as returned by pyapi's POST /api/calculate-total-price. */
export interface TotalPrice {
  priceExclVat: number
  vat: number
  totalPrice: number
}

/**
 * Base URL of pyapi, including its /api route prefix. Defaults to the Vite dev
 * proxy (/api → http://127.0.0.1:7071/api).
 */
export const API_BASE_URL = import.meta.env.VITE_API_URL ?? '/api'

/**
 * Builds an Error for a non-2xx response: pyapi's message from its
 * {"error": "..."} body if there is one, otherwise `<request> failed with status <code>`.
 */
export async function responseError(response: Response, request: string): Promise<Error> {
  const body = (await response.json().catch(() => null)) as { error?: string } | null
  return new Error(body?.error ?? `${request} failed with status ${response.status}`)
}

/** Fetches all products from GET /api/products. Throws if the response is not 2xx. */
export async function fetchProducts(signal?: AbortSignal): Promise<Product[]> {
  const response = await fetch(`${API_BASE_URL}/products`, { signal })
  if (!response.ok) {
    throw new Error(`GET /api/products failed with status ${response.status}`)
  }
  return (await response.json()) as Product[]
}

/**
 * Calculates the price of quantity × product, with VAT, via POST /api/calculate-total-price.
 * Throws with pyapi's error message ({"error": "..."}) if the response is not 2xx.
 */
export async function fetchTotalPrice(
  productId: string,
  quantity: number,
  signal?: AbortSignal,
): Promise<TotalPrice> {
  const response = await fetch(`${API_BASE_URL}/calculate-total-price`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ productId, quantity }),
    signal,
  })
  if (!response.ok) throw await responseError(response, 'POST /api/calculate-total-price')
  return (await response.json()) as TotalPrice
}

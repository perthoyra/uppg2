import { API_BASE_URL, responseError } from './productApi'

/** The customer's name and delivery address, as pyapi's POST /api/orders expects them. */
export interface Customer {
  firstName: string
  lastName: string
  streetAddress: string
  postalCode: string
  city: string
}

/** One product of an order. */
export interface OrderProduct {
  productId: string
  quantity: number
}

/** Body of POST /api/orders: the customer and at least one product. */
export interface Order extends Customer {
  products: OrderProduct[]
}

/** Response of POST /api/orders: the saved order file's name and the order totals. */
export interface CreatedOrder {
  orderFile: string
  priceExclVat: number
  vat: number
  totalPrice: number
}

/**
 * Sends the order to POST /api/orders, which saves it as a file in pyapi.
 * Throws with pyapi's error message ({"error": "..."}) if the response is not 2xx.
 */
export async function createOrder(order: Order, signal?: AbortSignal): Promise<CreatedOrder> {
  const response = await fetch(`${API_BASE_URL}/orders`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(order),
    signal,
  })
  if (!response.ok) throw await responseError(response, 'POST /api/orders')
  return (await response.json()) as CreatedOrder
}

import { useState, type FormEvent } from 'react'
import { fetchTotalPrice, type Product } from '../api/productApi'
import { createOrder, type Customer } from '../api/orderApi'
import CustomerForm from './CustomerForm'

const priceFormatter = new Intl.NumberFormat('sv-SE', {
  style: 'currency',
  currency: 'SEK',
})

/** One saved row: a product, how many of it, and its price incl. VAT from pyapi. */
interface OrderRow {
  productId: string
  quantity: number
  /** Price incl. VAT; null while it is being calculated or if the calculation failed. */
  totalPrice: number | null
  /** Error message if the price could not be calculated. */
  priceError: string | null
}

interface OrderListProps {
  products: Product[]
}

/** Sums amounts in whole cents, so floating-point errors do not add up. */
function sumAmounts(amounts: number[]): number {
  return amounts.reduce((cents, amount) => cents + Math.round(amount * 100), 0) / 100
}

/**
 * Editable list of selected products. "Add" opens a form to pick a product
 * and a quantity; "Save" adds the row (or adds to the quantity of an existing
 * row for the same product) and asks pyapi for its price incl. VAT; each row
 * has a "Remove" button. A total of all rows is shown below the list.
 * "Beställ" opens CustomerForm below the list; submitting it sends the order
 * to pyapi (POST /api/orders), then confirms it and empties the list.
 */
function OrderList({ products }: OrderListProps) {
  const [rows, setRows] = useState<OrderRow[]>([])
  const [isAdding, setIsAdding] = useState(false)
  const [selectedProductId, setSelectedProductId] = useState('')
  const [quantity, setQuantity] = useState('1')
  const [isOrdering, setIsOrdering] = useState(false)
  const [confirmation, setConfirmation] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [orderError, setOrderError] = useState<string | null>(null)

  const parsedQuantity = Number(quantity)
  const isQuantityValid = Number.isInteger(parsedQuantity) && parsedQuantity > 0
  const canSave = selectedProductId !== '' && isQuantityValid

  const isTotalPending = rows.some((row) => row.totalPrice === null && row.priceError === null)
  const hasPriceError = rows.some((row) => row.priceError !== null)
  const total = sumAmounts(rows.map((row) => row.totalPrice ?? 0))

  function startAdding() {
    setConfirmation(null)
    setSelectedProductId('')
    setQuantity('1')
    setIsAdding(true)
  }

  /** Stores the price result on the row, unless the row has changed since the request was sent. */
  function updateRowPrice(
    productId: string,
    quantity: number,
    update: Pick<OrderRow, 'totalPrice' | 'priceError'>,
  ) {
    setRows((current) =>
      current.map((row) =>
        row.productId === productId && row.quantity === quantity ? { ...row, ...update } : row,
      ),
    )
  }

  function saveRow(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!canSave) return

    const productId = selectedProductId
    const existing = rows.find((row) => row.productId === productId)
    const newQuantity = (existing?.quantity ?? 0) + parsedQuantity
    const newRow: OrderRow = {
      productId,
      quantity: newQuantity,
      totalPrice: null,
      priceError: null,
    }

    setRows((current) =>
      existing
        ? current.map((row) => (row.productId === productId ? newRow : row))
        : [...current, newRow],
    )
    setIsAdding(false)

    fetchTotalPrice(productId, newQuantity)
      .then((price) =>
        updateRowPrice(productId, newQuantity, { totalPrice: price.totalPrice, priceError: null }),
      )
      .catch((err: unknown) =>
        updateRowPrice(productId, newQuantity, {
          totalPrice: null,
          priceError: err instanceof Error ? err.message : String(err),
        }),
      )
  }

  function startOrdering() {
    setConfirmation(null)
    setOrderError(null)
    setIsOrdering(true)
  }

  function cancelOrdering() {
    setOrderError(null)
    setIsOrdering(false)
  }

  /**
   * Sends the customer and the current rows to POST /api/orders. On success the
   * list is emptied and a confirmation is shown; on failure the form stays
   * open with its values so the customer can try again.
   */
  async function placeOrder(customer: Customer) {
    setIsSubmitting(true)
    setOrderError(null)
    try {
      await createOrder({
        ...customer,
        products: rows.map((row) => ({ productId: row.productId, quantity: row.quantity })),
      })
      setRows([])
      setIsOrdering(false)
      setIsAdding(false)
      setConfirmation(`Tack för din beställning, ${customer.firstName}!`)
    } catch (err: unknown) {
      setOrderError(err instanceof Error ? err.message : String(err))
    } finally {
      setIsSubmitting(false)
    }
  }

  function removeRow(productId: string) {
    setRows((current) => current.filter((row) => row.productId !== productId))
  }

  function productName(productId: string): string {
    return products.find((product) => product.id === productId)?.name ?? productId
  }

  function rowPrice(row: OrderRow): string {
    if (row.priceError !== null) return 'Saknas...'
    if (row.totalPrice === null) return 'calculating…'
    return priceFormatter.format(row.totalPrice)
  }

  function totalText(): string {
    if (hasPriceError) return 'Saknas...'
    if (isTotalPending) return 'calculating…'
    return priceFormatter.format(total)
  }

  return (
    <div className="order-list">
      <h2>Beställning</h2>

      {isAdding ? (
        <form onSubmit={saveRow}>
          <label>
            Produkt{' '}
            <select
              value={selectedProductId}
              onChange={(event) => setSelectedProductId(event.target.value)}
              required
            >
              <option value="" disabled>
                Välj en...
              </option>
              {products.map((product) => (
                <option key={product.id} value={product.id}>
                  {product.name}
                </option>
              ))}
            </select>
          </label>{' '}
          <label>
            Antal{' '}
            <input
              type="number"
              min={1}
              step={1}
              value={quantity}
              onChange={(event) => setQuantity(event.target.value)}
              required
            />
          </label>{' '}
          <button type="submit" disabled={!canSave}>
            Spara
          </button>{' '}
          <button type="button" onClick={() => setIsAdding(false)}>
            Avbryt
          </button>
        </form>
      ) : (
        <button
          type="button"
          onClick={startAdding}
          disabled={products.length === 0 || isSubmitting}
        >
          Lägg till
        </button>
      )}

      {rows.length === 0 ? (
        <p>inga produkter valda.</p>
      ) : (
        <table className="data-table order-table">
          <thead>
            <tr>
              <th scope="col">Produkt</th>
              <th scope="col" className="amount">
                Antal
              </th>
              <th scope="col" className="amount">
                Pris ink. moms
              </th>
              <th scope="col">
                <span className="visually-hidden">Actions</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.productId}>
                <td>{productName(row.productId)}</td>
                <td className="amount">{row.quantity}</td>
                <td className="amount" title={row.priceError ?? undefined}>
                  {rowPrice(row)}
                </td>
                <td>
                  <button
                    type="button"
                    onClick={() => removeRow(row.productId)}
                    disabled={isSubmitting}
                  >
                    Remove
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr>
              <th scope="row" colSpan={2}>
                Total
              </th>
              <td className="amount" title={hasPriceError ? 'A row price could not be calculated' : undefined}>
                <strong>{totalText()}</strong>
              </td>
              <td />
            </tr>
          </tfoot>
        </table>
      )}

      {confirmation && (
        <p role="status" className="order-confirmation">
          {confirmation}
        </p>
      )}

      {isOrdering && rows.length > 0 ? (
        <CustomerForm
          onSubmit={placeOrder}
          onCancel={cancelOrdering}
          isSubmitting={isSubmitting}
          submitError={orderError}
        />
      ) : (
        <button
          type="button"
          className="order-button"
          onClick={startOrdering}
          disabled={rows.length === 0}
        >
          Beställ
        </button>
      )}
    </div>
  )
}

export default OrderList

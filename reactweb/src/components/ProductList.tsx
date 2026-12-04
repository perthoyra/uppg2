import type { Product } from '../api/productApi'

const priceFormatter = new Intl.NumberFormat('sv-SE', {
  style: 'currency',
  currency: 'SEK',
})

/**
 * Unit price incl. VAT per product id. A missing id means the price is still
 * being calculated; null means the calculation failed.
 */
export type PricesInclVat = Record<string, number | null>

interface ProductListProps {
  products: Product[]
  pricesInclVat: PricesInclVat
  isLoading: boolean
  error: string | null
}

function priceInclVatText(productId: string, pricesInclVat: PricesInclVat): string {
  if (!(productId in pricesInclVat)) return 'beräknar…'
  const price = pricesInclVat[productId]
  return price === null ? 'Saknas...' : priceFormatter.format(price)
}

/** Read-only table of all products with their unit price excl. and incl. VAT. */
function ProductList({ products, pricesInclVat, isLoading, error }: ProductListProps) {
  if (isLoading) return <p>Hämtar produkter…</p>
  if (error) return <p role="alert">Kunde inte hämta produkter: {error}</p>
  if (products.length === 0) return <p>Inga produkter hittades…</p>

  return (
    <table className="data-table">
      <thead>
        <tr>
          <th scope="col">Produkt</th>
          <th scope="col" className="amount">
            Pris ex. moms
          </th>
          <th scope="col" className="amount">
            Pris ink. moms
          </th>
        </tr>
      </thead>
      <tbody>
        {products.map((product) => (
          <tr key={product.id}>
            <td>{product.name}</td>
            <td className="amount">{priceFormatter.format(product.price)}</td>
            <td className="amount">{priceInclVatText(product.id, pricesInclVat)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

export default ProductList

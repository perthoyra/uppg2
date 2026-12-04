import { useEffect, useState } from 'react'
import { fetchProducts, fetchTotalPrice, type Product } from './api/productApi'
import OrderList from './components/OrderList'
import ProductList, { type PricesInclVat } from './components/ProductList'

function App() {
  const [products, setProducts] = useState<Product[]>([])
  const [pricesInclVat, setPricesInclVat] = useState<PricesInclVat>({})
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // Load the products once; both sections use the same list.
  // Then ask pyapi for each product's unit price incl. VAT.
  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller

    fetchProducts(signal)
      .then((loaded) => {
        setProducts(loaded)
        for (const product of loaded) {
          fetchTotalPrice(product.id, 1, signal)
            .then((price) => setPricesInclVat((current) => ({ ...current, [product.id]: price.totalPrice })))
            .catch(() => {
              if (!signal.aborted) setPricesInclVat((current) => ({ ...current, [product.id]: null }))
            })
        }
      })
      .catch((err: unknown) => {
        if (signal.aborted) return
        setError(err instanceof Error ? err.message : String(err))
      })
      .finally(() => {
        if (!signal.aborted) setIsLoading(false)
      })

    return () => controller.abort()
  }, [])

  return (
    <main>
      <section className="top-section">
        <ProductList
          products={products}
          pricesInclVat={pricesInclVat}
          isLoading={isLoading}
          error={error}
        />
      </section>
      <section className="bottom-section">
        <OrderList products={products} />
      </section>
    </main>
  )
}

export default App

# reactweb

A minimal React + TypeScript website built with [Vite](https://vite.dev/). The page is split into two sections stacked vertically, each taking up half the height of the browser window. The top section shows the products from the `pyapi` project as a table with each unit price excl. and incl. VAT; the bottom section holds an editable order list: click **Lägg till**, pick a product and a quantity, click **Spara** to add the row, and click **Ta bort** on a row to delete it. The rows are shown as a table with a price incl. VAT per row, and the total of all rows sits in the table footer, aligned under the row prices. Prices and VAT are calculated by `pyapi`. **Beställ** opens a customer form (name and address) below the list; submitting it sends the order to `pyapi` (`POST /api/orders`, which saves it as a text file), then shows a thank-you message and empties the order. Both sections are centered horizontally, with a line between them. The products table is also centered vertically in the top half; the order list starts at the top of the bottom half, just below the line.

## Prerequisites

- [Node.js](https://nodejs.org/) 20.19+ or 22.12+ (includes npm)

- The `pyapi` project (`../pyapi`), running on http://127.0.0.1:9000, for the products, prices and orders. It is an Azure Functions app and needs Python 3.12 and [Azure Functions Core Tools](https://github.com/Azure/azure-functions-core-tools) v4 (`func`); see its README.

Check your versions:

```bash
node -v
npm -v
python3.12 --version
func --version
```

## Build and run

All commands are run from the `reactweb/` folder.

### 1. Install dependencies

```bash
npm install
```

Installs the packages listed in `package.json` into `node_modules/`. Run this once after cloning, and again whenever `package.json` changes.

`node_modules/` only works on the operating system it was installed on: Vite, oxlint and TypeScript use native binaries, and npm installs only the ones for the current platform (for example `win32-x64` on Windows, `linux-x64-gnu` on Linux). If the folder is copied or shared between Windows, Linux and macOS, delete `node_modules/` and run `npm ci` on the new system. `npm ci` installs exactly the versions in `package-lock.json`, which lists the binaries for every platform, so the lock file works everywhere.

### 2. Start the API

In a separate terminal, from the `pyapi/` folder (the first time, create `.venv` and run `pip install -r requirements.txt` as described in pyapi's README):

```bash
source .venv/bin/activate   # Windows: .venv\Scripts\activate
func start
```

Starts `pyapi` on http://127.0.0.1:9000; all its routes start with `/api`. The website reads the products from its `GET /api/products` endpoint. If the API is not running, the top section shows an error message instead of the list.

### 3. Run in development mode

```bash
npm run dev
```

Starts the Vite dev server at http://localhost:5173 with hot module replacement, so changes in `src/` show up in the browser right away. Requests to `/api/*` are forwarded to http://127.0.0.1:9000 (see [Calling the API](#calling-the-api)). Stop it with `Ctrl+C`.

### 4. Build for production

```bash
npm run build
```

Type-checks the code with TypeScript (`tsc -b`), then bundles and minifies the site into `dist/`. The contents of `dist/` are static files that any web server can host.

The dev proxy does not exist in the production build. Set `VITE_API_URL` to the address of the deployed API, including its `/api` route prefix, when building, for example:

```bash
VITE_API_URL=https://<function-app-name>.azurewebsites.net/api npm run build
```

The value is baked into the bundle at build time. The API must then either be served from the same origin as the website or allow the website's origin with CORS (set on the Function App in Azure; `pyapi` itself sends no CORS headers). On Azure, `pyapi`'s functions also require a function key (`AuthLevel.FUNCTION`), which this website does not send; a key built into the bundle would be public anyway, so the deployed API needs anonymous auth level or a gateway in front of it.

### 5. Preview the production build

```bash
npm run preview
```

Serves the `dist/` folder locally at http://localhost:4173, so you can check the build before deploying it. Run `npm run build` first.

### 6. Lint

```bash
npm run lint
```

Checks the code with [oxlint](https://oxc.rs/) using the rules in `.oxlintrc.json`.

## Code structure

```
reactweb/
├── index.html            # HTML entry point; contains <div id="root"> and loads src/main.tsx
├── package.json          # project metadata, npm scripts and dependencies
├── package-lock.json     # exact installed dependency versions
├── vite.config.ts        # Vite configuration: React plugin and the /api dev proxy to pyapi
├── tsconfig.json         # root TypeScript config; references the two below
├── tsconfig.app.json     # TypeScript settings for the browser code in src/
├── tsconfig.node.json    # TypeScript settings for vite.config.ts (runs in Node)
├── .oxlintrc.json        # lint rules
├── .gitignore            # files git ignores (node_modules, dist, ...)
├── public/
│   └── favicon.svg       # static files, copied as-is to the build output
└── src/
    ├── main.tsx          # bootstraps React and renders <App /> into #root
    ├── api/
    │   ├── productApi.ts # calls to pyapi: Product/TotalPrice types, fetchProducts(), fetchTotalPrice(); shared API_BASE_URL, responseError()
    │   └── orderApi.ts   # calls to pyapi: Customer/Order/CreatedOrder types, createOrder()
    ├── components/
    │   ├── ProductList.tsx  # read-only table of products, price excl./incl. VAT (top section)
    │   ├── CustomerForm.tsx # customer name and address form, opened by "Beställ"
    │   └── OrderList.tsx    # editable list with prices incl. VAT, a total and "Beställ" (bottom section)
    ├── App.tsx           # root component: loads the products and lays out the two sections
    └── index.css         # global styles: two equal-height sections, centering, tables
```

Generated folders (not committed):

- `node_modules/` – installed packages, created by `npm install`
- `dist/` – production build output, created by `npm run build`

## Architecture

The browser loads `index.html`, which loads `src/main.tsx`. `main.tsx` imports the global styles and mounts the `App` component into the `#root` element using React. `App` renders a `<main>` element containing two `<section>` elements, one above the other: the top one (class `top-section`) holds `ProductList`, the bottom one (class `bottom-section`) holds `OrderList`. `index.css` makes `<main>` a vertical flex container exactly as tall as the browser window (`100dvh`), and gives each section an equal share (`flex: 1 1 0`), so each takes 50% of the height. If a section's content grows beyond its half, it scrolls inside the section instead of pushing the other one. `.top-section` and `.bottom-section` are also flex containers that center their content both ways (`justify-content: center`, `align-items: safe center`); `safe` keeps the start of the list visible and scrollable if it is taller than its half. `.bottom-section` has a 1px top border (`currentColor`, i.e. the text colour), which draws the line between the two halves. It overrides the vertical centering with `align-items: flex-start` and `padding-top: 1rem`, so the order list sits right below the line, near the middle of the page, and grows downwards as rows are added. Vite serves these files during development and bundles them for production.

All calls to `pyapi` live in `src/api/`; components import from there and never call `fetch` themselves. `App` loads the products once and passes them down as props, so both sections share one request and the same data. The components in `src/components/` only display data and handle user input.

| File | Name | Kind | Responsibility |
| --- | --- | --- | --- |
| `api/productApi.ts` | `Product` | interface (exported) | Shape of one product from `GET /api/products`: `id`, `name`, `price`. |
| `api/productApi.ts` | `TotalPrice` | interface (exported) | Response of `POST /api/calculate-total-price`: `priceExclVat`, `vat`, `totalPrice`. |
| `api/productApi.ts` | `API_BASE_URL` | constant (exported) | Base URL of `pyapi`, including its `/api` route prefix: `VITE_API_URL` if set, otherwise `/api` (the dev proxy). Also used by `orderApi.ts`. |
| `api/productApi.ts` | `responseError` | function (exported) | Turns a non-2xx response into an `Error` with `pyapi`'s `{"error": "..."}` message, or `<request> failed with status <code>` if the body has none. Used by `fetchTotalPrice` and `createOrder`. |
| `api/productApi.ts` | `fetchProducts` | function (exported) | Calls `GET {API_BASE_URL}/products`, throws on a non-2xx status, returns `Product[]`. Takes an optional `AbortSignal`. |
| `api/productApi.ts` | `fetchTotalPrice` | function (exported) | Sends `POST {API_BASE_URL}/calculate-total-price` with `{ productId, quantity }` and returns a `TotalPrice`. On a non-2xx status it throws with pyapi's `error` message. |
| `App.tsx` | `App` | component (default export) | Fetches the products once on mount and keeps `products`, `isLoading` and `error` in state. Once the products have loaded, it calls `fetchTotalPrice(id, 1)` for each product and stores the unit price incl. VAT in `pricesInclVat`, one product at a time as the responses arrive. Cancels all requests with an `AbortController` if it unmounts. Renders the two half-height sections and passes the data to `ProductList` and `OrderList`. |
| `components/ProductList.tsx` | `priceFormatter` | constant | Formats prices as Swedish kronor (`sv-SE`, `SEK`). |
| `components/ProductList.tsx` | `PricesInclVat` | type (exported) | Unit price incl. VAT per product id: a number, `null` if the calculation failed, or no entry while it is pending. |
| `components/ProductList.tsx` | `ProductList` | component (default export) | Props `products`, `pricesInclVat`, `isLoading`, `error`. Shows "Hämtar produkter…", "Kunde inte hämta produkter: …", "Inga produkter hittades…" or a table (`data-table`) with the columns **Produkt**, **Pris ex. moms** (the `price` from `GET /api/products`, which is excl. VAT) and **Pris ink. moms** (from `pricesInclVat`; "beräknar…" or "Saknas..." when there is no number). |
| `components/OrderList.tsx` | `priceFormatter` | constant | Formats prices as Swedish kronor (`sv-SE`, `SEK`); same as in `ProductList.tsx`. |
| `components/OrderList.tsx` | `OrderRow` | interface | One saved row: `productId`, `quantity`, `totalPrice` (incl. VAT, `null` while calculating or on error), `priceError`. |
| `components/OrderList.tsx` | `sumAmounts` | function | Adds amounts in whole cents, so floating-point errors do not add up in the total. |
| `components/OrderList.tsx` | `OrderList` | component (default export) | Prop `products`. Editable list, see below. |
| `api/orderApi.ts` | `Customer` | interface (exported) | `firstName`, `lastName`, `streetAddress`, `postalCode`, `city`; the same names `POST /api/orders` expects. Used by `CustomerForm` and `OrderList`. |
| `api/orderApi.ts` | `OrderProduct`, `Order` | interfaces (exported) | Body of `POST /api/orders`: a `Customer` plus `products: { productId, quantity }[]`. |
| `api/orderApi.ts` | `CreatedOrder` | interface (exported) | Response of `POST /api/orders` (201): `orderFile`, `priceExclVat`, `vat`, `totalPrice`. |
| `api/orderApi.ts` | `createOrder` | function (exported) | Sends `POST {API_BASE_URL}/orders` with an `Order` and returns the `CreatedOrder`. On a non-2xx status it throws with `pyapi`'s `error` message. |
| `components/CustomerForm.tsx` | `MAX_LENGTH` | constant | 100, the longest value `pyapi` accepts per field. |
| `components/CustomerForm.tsx` | `FIELDS` | constant | The five fields in display order, each with its Swedish label and `autoComplete` hint, so the form is rendered from one list. |
| `components/CustomerForm.tsx` | `POSTAL_CODE_PATTERN` | constant | Swedish postal code: five digits, optionally `123 45`. |
| `components/CustomerForm.tsx` | `trimCustomer`, `validateCustomer` | functions | Trim all values; return a Swedish error message per invalid field (empty object = valid). |
| `components/CustomerForm.tsx` | `CustomerForm` | component (default export) | Props `onSubmit(customer)`, `onCancel()`, `isSubmitting`, `submitError`. Customer details form, see below. |

### Order list (bottom section)

`OrderList` keeps its state locally (`rows`, `isAdding`, `selectedProductId`, `quantity`, `isOrdering`, `isSubmitting`, `orderError`, `confirmation`). An unsent list is not stored anywhere and is lost on page reload; a sent order is saved by `pyapi`.

From top to bottom it shows the heading **Beställning** (`<h2>`), the **Lägg till** button (or, while adding, the product/quantity form), then the table of selected products (or "inga produkter valda." when it is empty), and last the **Beställ** button.

1. **Lägg till** opens a form with a **Produkt** dropdown ("Välj en...") and an **Antal** field (default 1). The button is disabled until the products have loaded.
2. **Spara** is enabled once a product is selected and the quantity is a whole number of 1 or more. Pressing Enter in the form also saves. If the product is already in the list, the quantity is added to that row; otherwise a new row is appended. The form then closes, and `fetchTotalPrice` asks `pyapi` for the price of the row's full quantity incl. VAT (25 %, rounded by `pyapi`).
3. **Avbryt** closes the form without saving.
4. **Ta bort** on a row deletes it.
5. **Beställ** (class `order-button`) sits on its own line below the table, with 1.5rem of space above it. It is disabled while the list is empty. Clicking it replaces the button with `CustomerForm`; the order table stays visible above it.
6. In `CustomerForm`, **Skicka beställning** validates the fields. If they are valid, `OrderList.placeOrder` calls `createOrder` with the customer and every row's `productId` and `quantity`. While the request runs, the button reads "Skickar…", and **Skicka beställning**, **Avbryt**, **Lägg till** and every **Ta bort** are disabled, so the order cannot change mid-request.
   - **Success (201):** `OrderList` empties the list, closes the form and shows "Tack för din beställning, <Förnamn>!" (`role="status"`, class `order-confirmation`). The total and file name in `pyapi`'s response are not shown. The message disappears when **Lägg till** or **Beställ** is clicked again.
   - **Failure** (error status or `pyapi` not reachable): the form stays open with everything the customer typed, and "Beställningen kunde inte skickas: <pyapi's message>" is shown above the buttons (`role="alert"`), so the customer can correct or retry.
7. **Avbryt** in the customer form closes it, clears any send error and brings back the **Beställ** button. If every row is removed while the form is open, the form closes too.

### Customer form

`CustomerForm` keeps its own state (`customer`, `errors`) and only reports back through `onSubmit` and `onCancel`, so it does not know about the order or the API. `OrderList` sends the order and passes `isSubmitting` and `submitError` back down to it. It shows a `<fieldset>` titled **Kunduppgifter** with one field per line (label above input):

| Field | Label | `autoComplete` | Rule |
| --- | --- | --- | --- |
| `firstName` | Förnamn | `given-name` | required |
| `lastName` | Efternamn | `family-name` | required |
| `streetAddress` | Gatuadress | `street-address` | required |
| `postalCode` | Postnummer | `postal-code` | required, five digits, optionally with a space (`12345` or `123 45`); numeric keyboard on mobile |
| `city` | Ort | `address-level2` | required |

Values are trimmed before validation. Each field is limited to 100 characters (`maxLength` on the input and a check in `validateCustomer`), matching `pyapi`'s own limit. The form uses `noValidate` and validates in code on submit, so the error messages are in Swedish (e.g. "Förnamn måste fyllas i.") instead of the browser's language. Each message is shown under its field (class `field-error`) and linked with `aria-describedby`, and the field gets `aria-invalid`. `autoComplete` lets browsers fill in saved name and address details.

The rows are a `<table class="data-table order-table">` with the columns **Produkt** (name looked up from `products` by `productId`), **Antal**, **Pris ink. moms** and a column for the **Ta bort** button, e.g. `Vetebröd | 2 | 12,48 kr | Ta bort`. While the request is running the price reads "beräknar…"; if it fails it reads "Saknas...", and hovering over it shows `pyapi`'s error message. A response is only stored if the row still has the quantity the request was sent for, so a slow, outdated response cannot overwrite a newer one.

The **Totalt** row is in the table's `<tfoot>`, in the same column as the row prices, so the amounts line up. Both tables share the `data-table` style in `index.css`: a line under the header row, amount columns (class `amount`) right-aligned with tabular digits (`font-variant-numeric: tabular-nums`) so the digits line up, and in the order table a line above the footer that separates the total from the rows. `order-table` only adds the space above the order table. The total is the sum of all row prices incl. VAT. It reads "beräknar…" while any row price is pending, and "Saknas..." if any row price failed. The total is added up in the browser (in whole cents) from the prices `pyapi` returned; the VAT rate is only defined in `pyapi`.

### Calling the API

`pyapi` sends no CORS headers, so the browser would block a page on http://localhost:5173 from calling http://127.0.0.1:9000 directly. During development the Vite dev server proxies instead: the browser requests `/api/products` from Vite (same origin), and Vite forwards it unchanged to http://127.0.0.1:9000/api/products (`pyapi`'s routes start with `/api` too). The proxy target is `127.0.0.1`, not `localhost`, because `func start` only listens on IPv4 and Node may resolve `localhost` to the IPv6 address `::1`.

```mermaid
sequenceDiagram
    participant B as Browser (App, OrderList)
    participant V as Vite dev server :5173
    participant G as pyapi :9000
    B->>V: GET /api/products
    V->>G: GET /api/products
    G-->>V: 200 [{ id, name, price }, ...]
    V-->>B: 200 [{ id, name, price }, ...]
    Note over B: App, once per product (quantity 1)
    B->>V: POST /api/calculate-total-price { productId, quantity: 1 }
    V->>G: POST /api/calculate-total-price
    G-->>V: 200 { priceExclVat, vat, totalPrice }
    V-->>B: 200 { priceExclVat, vat, totalPrice }
    Note over B: OrderList, after each Save
    B->>V: POST /api/calculate-total-price { productId, quantity }
    V->>G: POST /api/calculate-total-price
    G-->>V: 200 { priceExclVat, vat, totalPrice }
    V-->>B: 200 { priceExclVat, vat, totalPrice }
    Note over B: OrderList, on "Skicka beställning"
    B->>V: POST /api/orders { firstName, ..., city, products: [{ productId, quantity }] }
    V->>G: POST /api/orders
    Note over G: saves order/firstname_lastname_yyyyMMdd.txt
    G-->>V: 201 { orderFile, priceExclVat, vat, totalPrice }
    V-->>B: 201 { orderFile, priceExclVat, vat, totalPrice }
```

In a production build there is no proxy; see `VITE_API_URL` under [Build for production](#4-build-for-production).

### Dependency diagram

```mermaid
graph TD
    index.html --> main.tsx
    main.tsx --> react
    main.tsx --> react-dom/client
    main.tsx --> index.css
    main.tsx --> App.tsx
    App.tsx --> react
    App.tsx --> api/productApi.ts
    App.tsx --> components/ProductList.tsx
    App.tsx --> components/OrderList.tsx
    components/ProductList.tsx -. "type only" .-> api/productApi.ts
    components/OrderList.tsx --> react
    components/OrderList.tsx --> api/productApi.ts
    components/OrderList.tsx --> api/orderApi.ts
    components/OrderList.tsx --> components/CustomerForm.tsx
    components/CustomerForm.tsx --> react
    components/CustomerForm.tsx -. "type only" .-> api/orderApi.ts
    api/orderApi.ts --> api/productApi.ts
    api/productApi.ts -. "HTTP GET /api/products, POST /api/calculate-total-price" .-> pyapi
    api/orderApi.ts -. "HTTP POST /api/orders" .-> pyapi
    vite.config.ts --> vite
    vite.config.ts --> @vitejs/plugin-react
```

Solid arrows are imports. Dotted arrows are either a type-only import (`import type`, erased at build time) or a runtime HTTP call. All dependencies are open source (MIT): `react`, `react-dom`, `vite`, `@vitejs/plugin-react`, `typescript`, `oxlint`.

## Naming conventions

- **Components**: PascalCase, one component per file in `src/components/`, file named after the component (`ProductList.tsx`, `OrderList.tsx`), default export. `App.tsx` stays in `src/`.
- **Event handlers inside components**: verb first, describing the action (`startAdding`, `saveRow`, `removeRow`).
- **Boolean state**: `is`/`can` prefix (`isLoading`, `isAdding`, `canSave`).
- **Non-component modules / hooks**: camelCase (`useSomething.ts`, `formatDate.ts`).
- **API modules**: one file per API resource in `src/api/`, named `<resource>Api.ts` (`productApi.ts`, `orderApi.ts`). Functions that read data are named `fetch<Resource>` (`fetchProducts`, `fetchTotalPrice`), functions that create data `create<Resource>` (`createOrder`). Request and response types are named after what they hold (`Product`, `TotalPrice`, `Order`, `CreatedOrder`). Types shared by components and the API (`Customer`) live in `src/api/`, so components depend on the API module and never the other way round.
- **Variables and functions**: camelCase, functions start with a verb (`fetchProducts`); **module-level config constants**: UPPER_SNAKE_CASE (`API_BASE_URL`).
- **Domain names follow the API in code**: `Product`, `products`, `productId`, `fetchProducts`, so the code in both projects uses the same words (`pyapi` renamed "article" to "product"). **Text shown to users is mostly Swedish and says "produkt"** ("Produkt", "Pris ex. moms", "Pris ink. moms", "Beställning", "Lägg till", "Antal", "Välj en...", "Spara", "Avbryt", "inga produkter valda.", "Ta bort", "Totalt", "beräknar…", "Hämtar produkter…", "Kunde inte hämta produkter: …", "Inga produkter hittades…", "Beställ", and the customer form: "Kunduppgifter", "Förnamn", "Efternamn", "Gatuadress", "Postnummer", "Ort", "Skicka beställning", its error messages and the thank-you message). The only text still in English is the screen-reader-only "Actions" column header.
- **Environment variables**: `VITE_` prefix (required by Vite to expose them to the browser), UPPER_SNAKE_CASE (`VITE_API_URL`).
- **Types and interfaces**: PascalCase, props types as `<Component>Props`. Customer fields use English camelCase names in code (`firstName`, `postalCode`) and Swedish labels on screen.
- **Callback props**: `on<Event>` (`onSubmit`, `onCancel`).
- **CSS class names**: kebab-case, named after what the element is (`top-section`, `bottom-section`, `order-list`, `order-table`, `order-button`, `order-confirmation`, `customer-form`, `customer-field`, `field-error`), or after what they do for reusable styles (`data-table`, `amount`, `visually-hidden`).
- **CSS files**: match the module they style (`App.css` for `App.tsx`); global styles in `index.css`.
- **Folders**: lowercase / kebab-case (`src/components`, `src/hooks`).

## Run with Docker

The `Dockerfile` builds the app with Node 24 and serves `dist/` with nginx on port 80. nginx forwards `/api/*` to pyapi, like the Vite dev proxy does, so the browser still sees one origin.

```bash
docker build -t reactweb .
docker run --rm -p 8080:80 --add-host=host.docker.internal:host-gateway reactweb
```

Then open http://localhost:8080. By default `/api` goes to `http://host.docker.internal:9000`, which is a pyapi (`func start`) running on the host. `--add-host` is needed on Linux; Docker Desktop provides that name on its own. To use another pyapi address, set `API_URL`:

```bash
docker run --rm -p 8080:80 -e API_URL=http://pyapi:9000 reactweb
```

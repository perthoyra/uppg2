# Products API (Python, Azure Functions)

A small HTTP API that lists products, calculates the total price for a selected product and quantity, and receives orders that it saves as text files. It is an [Azure Functions](https://learn.microsoft.com/azure/azure-functions/) app in Python (v2 programming model). Apart from the Azure Functions library and `tzdata`, it uses only the Python standard library.

The API was first written in Go; this is a conversion with the same rules and, as far as possible, the same error messages. Since the conversion, "articles" are called "products": `GET /api/articles` is now `GET /api/products`, the request field `articleId` is now `productId`, and error messages say `product` instead of `article`. Clients of the old names have to be updated.

## Getting started

Requires:

- **Python 3.12.** Azure Functions supports only some Python versions, and the Function App should run the same one. Newer local versions (such as 3.14) may not work with `func start`.
- **[Azure Functions Core Tools](https://github.com/Azure/azure-functions-core-tools) v4** (`func`, free, MIT licence). Update it if it is old: new Python versions need a recent version.

Run from the repository root (where `function_app.py` is):

```sh
py -3.12 -m venv .venv                 # Windows (Linux/macOS: python3.12 -m venv .venv)
.venv\Scripts\activate                 # Windows (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt        # azure-functions and tzdata, pinned versions
func start                             # start the API on http://127.0.0.1:9000/api/...
```

Activate `.venv` in every new terminal before `func start`. Otherwise `func` uses the first `python3` on the PATH, which on many Linux systems is a newer version (such as 3.14) without the packages installed. `python --version` should print 3.12 inside the activated environment.

`func start` reads `local.settings.json`, which sets `FUNCTIONS_WORKER_RUNTIME` to `python` and the local port to 9000 (`Host.LocalHttpPort`; the Core Tools default is 7071). That file is ignored by git, because it is where local connection strings and secrets go. If it is missing (for example after a fresh clone), create it in the repository root:

```json
{
  "IsEncrypted": false,
  "Values": {
    "FUNCTIONS_WORKER_RUNTIME": "python",
    "AzureWebJobsStorage": ""
  },
  "Host": {
    "LocalHttpPort": 9000
  }
}
```

`AzureWebJobsStorage` can stay empty locally because the API only has HTTP triggers.

In VS Code, the default build task (`func start`, Ctrl+Shift+B) first runs `pip install -r requirements.txt` with the selected Python interpreter, then starts the app. Select the `.venv` interpreter first (Python: Select Interpreter). The recommended extensions are Python, Azure Functions and REST Client.

Order files are written to `order/` in the repository root (see [`POST /api/orders`](#post-apiorders)).

[rest.http](rest.http) has ready-made working requests for every endpoint, each with its expected response. It has no error cases; the errors each endpoint returns are listed under [Endpoints](#endpoints). Run them with the free [REST Client](https://marketplace.visualstudio.com/items?itemName=humao.rest-client) extension for VS Code or the built-in HTTP Client in JetBrains IDEs. `baseUrl` and `functionKey` come from REST Client environments in `.vscode/settings.json`, which is ignored by git, so a real function key is never committed. With no environment selected, the `$shared` values are used: `http://127.0.0.1:9000/api` and an empty key, for `func start`. Select the `azure` environment ("Rest Client: Switch Environment" or the status bar) to call the deployed app with its URL and function key. Every request sends the key as `x-functions-key`; only Azure checks it. Use `127.0.0.1`, not `localhost`: `func start` only listens on IPv4, and REST Client may try the IPv6 address `::1` for `localhost` and get no connection. If `.vscode/settings.json` is missing (for example after a fresh clone), create it as shown at the top of `rest.http`. Don't use `{{$dotenv ...}}` in `rest.http`: REST Client 0.25.1 then hangs without a response when the project is on another drive than VS Code and there is no `.env` file. JetBrains IDEs don't read these settings; there, put the same variables in `http-client.env.json` / `http-client.private.env.json` (don't commit the private one).

## Deploying to Azure

- Create a Function App on **Linux** with runtime **Python 3.12**. Python runs on Flex Consumption, Premium and Dedicated plans.
- The Function App needs `FUNCTIONS_WORKER_RUNTIME=python` and `AzureWebJobsStorage` set to a storage account (the host keeps its function keys there). Creating the app with the Python runtime sets these. `local.settings.json` is never uploaded.
- `func azure functionapp publish <function-app-name>` uploads the repository root, minus everything listed in `.funcignore` (`.venv/`, caches, `order/`, `*.exe`, `local.settings.json`, `.env`, the git, GitHub and VS Code folders, `README.md` and `rest.http`), and Azure installs `requirements.txt` itself. An Azure DevOps pipeline that deploys a zip does not read `.funcignore`: it has to leave those files out itself.
- Every function has auth level `FUNCTION`, so on Azure each request needs a function key, in the `x-functions-key` header or the `code` query parameter. Azure Functions Core Tools doesn't check keys when you run locally.

**`POST /api/orders` does not work on Azure yet.** Orders are saved in the app's own folder, which is read-only on Azure when the app runs from a package (the default); the endpoint then returns `500`. See [Known gaps](#known-gaps).

## Endpoints

All routes start with `/api` (`routePrefix` in `host.json`).

### `GET /api/products`

Returns the available products, each with an `id`, `name` and `price` (excl. VAT). Response `200 OK`:

```json
[
  { "id": "1", "name": "Vetebröd", "price": 4.99 },
  { "id": "2", "name": "Lantbröd", "price": 6.5 },
  { "id": "3", "name": "Rågbröd", "price": 5.75 },
  { "id": "4", "name": "Fullkonsbröd", "price": 7.75 },
  { "id": "5", "name": "Surdegsbröd", "price": 6.25 }
]
```

### `POST /api/calculate-total-price`

Calculates the price for a single selected product and quantity, with 25% VAT added.

- `priceExclVat` = product price × quantity
- `vat` = `priceExclVat` × 25%, rounded to whole cents (half up)
- `totalPrice` = `priceExclVat` + `vat`

Request:

```json
{ "productId": "1", "quantity": 2 }
```

Response `200 OK`:

```json
{ "priceExclVat": 9.98, "vat": 2.5, "totalPrice": 12.48 }
```

These requests return `400 Bad Request` with `{ "error": "..." }`:

- the body is empty
- the body is not valid JSON, contains more than one JSON value, or is not a JSON object
- the body has unknown fields or a field of the wrong type (e.g. `"quantity": "2"`, `"quantity": 2.5`, `"quantity": true` or `"productId": null`)
- `quantity` is outside the 64-bit integer range
- `productId` is missing or empty
- `quantity` is 0 or negative
- the product does not exist
- the total would be too large (net amount above 2⁶³−1 / 125 cents, the same limit as the Go version)

A body larger than 1 MB returns `413 Request Entity Too Large`.

The catalog is held in memory and contains sample products.

### `POST /api/orders`

Receives an order and writes it to a text file in the `order/` folder next to `function_app.py`. The folder is created when the first order is saved and is ignored by git, because the files hold customer data.

Request:

```json
{
  "firstName": "Anna Maria",
  "lastName": "Svensson",
  "streetAddress": "Storgatan 1",
  "postalCode": "111 22",
  "city": "Stockholm",
  "products": [
    { "productId": "1", "quantity": 2 },
    { "productId": "3", "quantity": 1 }
  ]
}
```

Response `201 Created`:

```json
{ "orderFile": "anna-maria_svensson_20261204.txt", "priceExclVat": 15.73, "vat": 3.93, "totalPrice": 19.66 }
```

The file is named `firstname_lastname_yyyyMMdd.txt` with the date in Swedish time (`Europe/Stockholm`), whatever time zone the server runs in. The names are written in lower case; spaces and hyphens become `-`, and characters other than letters and digits are dropped, so a name cannot point outside the folder. If the customer already has an order file for that date, a counter is added: `_2`, `_3` and so on, up to 1000 orders per customer and day. An existing file is never overwritten.

The totals use the same rules as `POST /api/calculate-total-price`: each line is unit price × quantity, the lines are summed, and 25% VAT is calculated on the sum (rounded half up to whole cents).

The file is UTF-8 text with Swedish labels:

```text
Beställningsdatum: 2026-12-04 17:33:19

Kundnamn:          Anna Maria Svensson
Gatuadress:        Storgatan 1
Postnummer:        111 22
Postort:           Stockholm

Produkter:
  Vetebröd (id 1): 2 x 4.99 = 9.98
  Rågbröd (id 3): 1 x 5.75 = 5.75

Pris ex. moms: 15.73
Moms (25%):    3.93
Totalt:        19.66
```

| Label | Field |
| --- | --- |
| Beställningsdatum | Date and time in Swedish time (`Europe/Stockholm`) when the order was saved |
| Kundnamn | `firstName` + `lastName` |
| Gatuadress | `streetAddress` |
| Postnummer | `postalCode` |
| Postort | `city` |
| Produkter | One line per product: name (id): quantity x unit price = line total excl. VAT |
| Pris ex. moms | `priceExclVat` |
| Moms (25%) | `vat` (the percentage comes from `VAT_PERCENT`) |
| Totalt | `totalPrice` |

These requests return `400 Bad Request` with `{ "error": "..." }`:

- the body is empty, not valid JSON, not a JSON object, or has unknown fields or fields of the wrong type (also inside `products`; the message names the field, e.g. `products[0].quantity`)
- `firstName`, `lastName`, `streetAddress`, `postalCode` or `city` is missing or blank, longer than 100 characters, or contains control characters such as line breaks
- `firstName` or `lastName` has no letter or digit, so no file name can be made from it
- `products` is missing or empty
- a product has an empty `productId`, a `quantity` of 0 or less, or a product that does not exist (the message starts with `products[<index>]`)
- the order total would be too large

A body larger than 1 MB returns `413 Request Entity Too Large`. If the file cannot be written, the API returns `500 Internal Server Error` with `{ "error": "could not save order" }` and logs the cause.

### Routing errors

An unknown path, or a known path with the wrong method (such as `POST /api/products`), is answered by the Azure Functions host with `404 Not Found` and an empty body. The Python code never sees these requests.

## Architecture

The code is one Azure Functions entry point and two Python packages:

- `function_app.py` is the entry point. It creates the `FunctionApp`, registers one HTTP-triggered function per endpoint and passes each request to `RequestHandler`.
- `handlers` holds the endpoint logic and its helpers, one module per responsibility. Only `RequestHandler` is exported.
- `storage` holds all file handling: it writes orders as text files. It has no HTTP code and does not import `handlers`.

### Project layout

```text
pyapi/
├── function_app.py          entry point: FunctionApp and the three HTTP-triggered functions
├── handlers/                package handlers
│   ├── __init__.py          exports RequestHandler
│   ├── request_handler.py   RequestHandler: catalog, the three endpoints, reading requests
│   ├── order_handler.py     build_order: turns an order request into a priced storage.Order
│   ├── models.py            Product, ProductRequest, OrderRequest (with their JSON fields)
│   ├── pricing.py           cents-based price calculation and VAT
│   ├── validator.py         Validator: checks all input (body, JSON shape, values)
│   ├── json_handler.py      JsonHandler: reads request bodies, parses JSON, writes JSON responses
│   ├── error_handler.py     ErrorHandler: JSON error responses
│   └── errors.py            RequestError, BodyTooLargeError
├── storage/                 package storage
│   ├── __init__.py          exports Order, OrderLine, OrderWriter, StorageError, file_name_part
│   └── order_writer.py      OrderWriter: writes orders as text files to the order folder
├── order/                   order files written by POST /api/orders (created at runtime, ignored by git)
├── host.json                Azure Functions host settings: route prefix "api"
├── requirements.txt         Python packages, pinned: azure-functions==1.26.0, tzdata==2026.6
├── local.settings.json      local settings for func start (FUNCTIONS_WORKER_RUNTIME=python), ignored by git
├── .funcignore              files left out of the Azure Functions deploy package
├── rest.http                example requests with expected responses for every endpoint, sent with a function key
├── README.md
├── .gitignore               Python caches and virtual environments, old *.exe builds, order files, secrets (.env, local.settings.json), editor/OS files
├── .vscode/
│   ├── tasks.json           "pip install", and the default build task "func start"
│   ├── settings.json        REST Client environments for rest.http ($shared = local, azure = URL + function key), ignored by git
│   └── extensions.json      recommends the Python, Azure Functions and REST Client extensions
└── .github/
    ├── ISSUE_TEMPLATE.md        issue template
    └── PULL_REQUEST_TEMPLATE.md pull request template
```

The project has no licence file.

The virtual environment (`.venv/`) and `__pycache__/` folders are ignored by git and not shown.

The git branch is `main`.

### Code structure

| File | Class / function | Responsibility |
| --- | --- | --- |
| `function_app.py` | `app` | The `FunctionApp`, with auth level `FUNCTION` for every function. |
| | `ORDER_DIR` | Constant: the order folder, `order/` next to `function_app.py`. |
| | `get_all_products`, `calculate_total_price`, `create_order` | The three Azure functions (`GET products`, `POST calculate-total-price`, `POST orders`). Each passes the request to the same `RequestHandler`. The Python function names are the function names in Azure. |
| `handlers/request_handler.py` | `ORDER_TIME_ZONE` | Constant: the time zone of order dates (`Europe/Stockholm`). |
| | `CATALOG` | Constant: the sample products, prices in cents. |
| | `RequestHandler` | Holds the catalog plus an `OrderWriter`, the order time zone, a `JsonHandler`, an `ErrorHandler` and a `Validator`. |
| | `RequestHandler.create` | Builds a `RequestHandler` with the sample catalog and its helpers, writing orders to the given folder. Loads `ORDER_TIME_ZONE`; if that fails, it logs a warning and uses the server's time zone. |
| | `get_all_products` | Handler for `GET /api/products`. |
| | `calculate_total_price` | Handler for `POST /api/calculate-total-price`: reads the request, has `Validator` check the values, finds the product, and prices it with `line_net_cents` and `add_vat`. |
| | `create_order` | Handler for `POST /api/orders`: reads the request, has `Validator` check the values, has `build_order` price it (dated now in `ORDER_TIME_ZONE`) and has `OrderWriter` save it. |
| | `_read_request` | Shared by the POST handlers: reads the body, checks it is not empty, parses it and checks its JSON shape. |
| | `_find_product` | Looks up a product by ID. |
| `handlers/order_handler.py` | `build_order` | Looks up every product, prices each line, sums them, adds VAT once and returns a `storage.Order`. Raises `RequestError` for an unknown product and `TotalTooLargeError` for a too-large total. |
| `handlers/models.py` | `Product` | A product in the catalog (`id`, `name`, `price_cents`); `to_json` gives `price` as a decimal amount. |
| | `ProductRequest` | Body of `POST /api/calculate-total-price` and one order product. `FIELDS` lists its JSON fields and types; `from_json` builds it from a checked body. |
| | `OrderRequest` | Body of `POST /api/orders`, with `products` as `ProductRequest`s. Same `FIELDS` / `from_json` pattern. |
| | `FieldSpec` | Type alias for `FIELDS`: JSON field name → `str`, `int`, or `[FieldSpec]` for an array of objects. |
| `handlers/pricing.py` | `VAT_PERCENT` | Constant VAT rate in percent (`25`). |
| | `MAX_NET_CENTS` | Constant: the largest net amount accepted, so net × 125 fits in a signed 64-bit integer. |
| | `TotalTooLargeError` | Raised when a price is above `MAX_NET_CENTS`. |
| | `TotalPrice` | Net amount and VAT in cents; `total_cents` and `to_json` (`priceExclVat`, `vat`, `totalPrice`). |
| | `line_net_cents` | Unit price × quantity in cents, with the overflow check. |
| | `add_vat` | Adds VAT to a net amount, rounded half up to whole cents. |
| | `cents_to_amount` | Converts whole cents to a decimal amount for responses. |
| `handlers/validator.py` | `Validator.validate_body` | Refuses an empty or whitespace-only body. |
| | `Validator.validate_json` | Checks that a parsed body is a JSON object with only known fields, each of the right type (strings, 64-bit integers that are not booleans, arrays of objects), and returns it. |
| | `Validator.validate_product_request` | Refuses an empty `productId` or a `quantity` of 0 or less. |
| | `Validator.validate_order_request` | Checks the customer fields with `validate_text`, that the names give a file-name part, that `products` is not empty, and each product with `validate_product_request`. |
| | `validate_text` | Checks a required text field: not blank, at most `MAX_TEXT_LENGTH` characters, no control characters. |
| | `MAX_TEXT_LENGTH` | Constant: the longest a customer text field may be (`100` characters). |
| | `MIN_INT64`, `MAX_INT64` | Constants: the range accepted for JSON integers. |
| `handlers/json_handler.py` | `MAX_BODY_BYTES` | Constant: the largest request body the API reads (1 MB). |
| | `JsonHandler.read_body` | Returns the body, or raises `BodyTooLargeError`. |
| | `JsonHandler.decode` | Parses the body as one UTF-8 JSON value (refusing `NaN` and `Infinity`), or raises `RequestError`. |
| | `JsonHandler.write` | Returns a compact UTF-8 JSON `HttpResponse` with the given status code. |
| `handlers/error_handler.py` | `ErrorHandler.write` | Returns `{ "error": "<message>" }` with the given status code, using `JsonHandler`. |
| `handlers/errors.py` | `RequestError` | Exception for a refused request; its message goes to the client, `status` is `400`. |
| | `BodyTooLargeError` | `RequestError` with `status` `413`. |
| `storage/order_writer.py` | `Order`, `OrderLine` | A validated and priced order and its lines, amounts in cents. |
| | `OrderWriter.write` | Creates the folder if needed and writes the order to `firstname_lastname_yyyyMMdd.txt`, adding `_2`, `_3` … if the file exists. Opens files with mode `"x"` (exclusive create), so an existing file is never overwritten. Returns the file name. |
| | `StorageError` | Raised when no file name can be made or the daily limit is reached. File-system errors are raised as `OSError`. |
| | `MAX_ORDERS_PER_DAY` | Constant: the most order files per customer and date (`1000`). |
| | `format_order` | Builds the text written to the order file, with Swedish labels. |
| | `format_amount` | Formats cents as an amount with two decimals. |
| | `file_name_part` | Turns a name into a safe file-name part (lower case, letters and digits, `-` for spaces). Also used by `Validator.validate_order_request`. |

### Dependencies between the classes

```mermaid
graph TD
    subgraph entry["function_app.py"]
        functions["get_all_products / calculate_total_price / create_order"]
    end
    subgraph handlers["package handlers"]
        RequestHandler --> JsonHandler
        RequestHandler --> ErrorHandler
        RequestHandler --> Validator
        RequestHandler --> build_order
        RequestHandler --> pricing
        build_order --> pricing
        ErrorHandler --> JsonHandler
    end
    subgraph storage["package storage"]
        OrderWriter
        file_name_part
    end
    functions --> RequestHandler
    RequestHandler --> OrderWriter
    build_order --> OrderWriter
    Validator --> file_name_part
```

(`build_order --> OrderWriter` stands for its use of `storage.Order` and `storage.OrderLine`, the types `OrderWriter` writes.)

The helpers are passed to `RequestHandler.__init__` by `RequestHandler.create`, not created inside the handlers. `storage` has its own `Order` types because it must not depend on `handlers`.

Input is checked in these steps:

1. `JsonHandler.read_body` limits the body size to `MAX_BODY_BYTES`.
2. `Validator.validate_body` refuses an empty body.
3. `JsonHandler.decode` parses one valid JSON value.
4. `Validator.validate_json` checks the shape: a JSON object with only known fields of the right types.
5. `Validator.validate_product_request` or `Validator.validate_order_request` checks the values: required fields, allowed ranges and lengths, and no control characters.
6. `calculate_total_price` or `build_order` checks against the catalog: every product exists and the total is not too large.
7. `OrderWriter.write` (orders only) checks again that the names give a usable file name.

Steps 1 to 4 are shared by both POST handlers in `_read_request`. Errors are raised as exceptions (`RequestError`, `TotalTooLargeError`) and turned into responses in one place per handler.

### Module imports

The imports between project modules. `storage` imports no project module. All other imports are from the standard library, except `azure.functions` (package `azure-functions`). `tzdata` is not imported: `zoneinfo` uses it when the system has no time zone database (Windows).

```mermaid
graph TD
    function_app --> handlers.request_handler
    handlers.request_handler --> handlers.error_handler
    handlers.request_handler --> handlers.errors
    handlers.request_handler --> handlers.json_handler
    handlers.request_handler --> handlers.models
    handlers.request_handler --> handlers.order_handler
    handlers.request_handler --> handlers.pricing
    handlers.request_handler --> handlers.validator
    handlers.request_handler --> storage
    handlers.order_handler --> handlers.errors
    handlers.order_handler --> handlers.models
    handlers.order_handler --> handlers.pricing
    handlers.order_handler --> storage
    handlers.validator --> handlers.errors
    handlers.validator --> handlers.models
    handlers.validator --> storage
    handlers.models --> handlers.pricing
    handlers.error_handler --> handlers.json_handler
    handlers.json_handler --> handlers.errors
    storage --> storage.order_writer
```

| Module | Imports |
| --- | --- |
| `function_app` | `pathlib`, `azure.functions`, `handlers` |
| `handlers/__init__` | `handlers.request_handler` |
| `handlers/request_handler` | `json`, `logging`, `datetime`, `http`, `pathlib`, `typing`, `zoneinfo`, `azure.functions`, `handlers.error_handler`, `handlers.errors`, `handlers.json_handler`, `handlers.models`, `handlers.order_handler`, `handlers.pricing`, `handlers.validator`, `storage` |
| `handlers/order_handler` | `json`, `collections.abc`, `datetime`, `handlers.errors`, `handlers.models`, `handlers.pricing`, `storage` |
| `handlers/models` | `dataclasses`, `typing`, `handlers.pricing` |
| `handlers/pricing` | `dataclasses`, `typing` |
| `handlers/validator` | `unicodedata`, `typing`, `handlers.errors`, `handlers.models`, `storage` |
| `handlers/json_handler` | `json`, `http`, `typing`, `azure.functions`, `handlers.errors` |
| `handlers/error_handler` | `http`, `azure.functions`, `handlers.json_handler` |
| `handlers/errors` | `http` |
| `storage/__init__` | `storage.order_writer` |
| `storage/order_writer` | `unicodedata`, `dataclasses`, `datetime`, `pathlib` |

### Request flow for `POST /api/calculate-total-price`

```mermaid
sequenceDiagram
    participant C as Client
    participant H as Functions host
    participant R as RequestHandler
    participant J as JsonHandler
    participant V as Validator
    participant E as ErrorHandler
    C->>H: POST /api/calculate-total-price (+ function key)
    H->>R: calculate_total_price(req)
    R->>J: read_body (max 1 MB)
    R->>V: validate_body
    R->>J: decode
    R->>V: validate_json(value, ProductRequest.FIELDS)
    R->>V: validate_product_request
    alt body too large, invalid JSON, invalid input, unknown product or too large
        R->>E: write(400 or 413, message)
        E->>J: write(status, {error})
        J-->>C: 400/413 { "error": "..." }
    else valid
        R->>R: _find_product, line_net_cents, add_vat (in cents)
        R->>J: write(200, TotalPrice.to_json())
        J-->>C: 200 { "totalPrice": ... }
    end
```

### Request flow for `POST /api/orders`

```mermaid
sequenceDiagram
    participant C as Client
    participant H as Functions host
    participant R as RequestHandler
    participant V as Validator
    participant B as build_order
    participant O as OrderWriter
    participant F as order/ folder
    C->>H: POST /api/orders (+ function key)
    H->>R: create_order(req)
    R->>R: _read_request (size, empty, parse, JSON shape)
    R->>V: validate_order_request
    alt invalid
        R-->>C: 400/413 { "error": "..." }
    else valid
        R->>B: build_order(request, _find_product, now in Europe/Stockholm)
        alt unknown product or total too large
            R-->>C: 400 { "error": "..." }
        else priced
            R->>O: write(order)
            O->>F: create firstname_lastname_yyyyMMdd[_n].txt
            alt file could not be written
                R-->>C: 500 { "error": "could not save order" }
            else saved
                R-->>C: 201 { "orderFile": ..., "totalPrice": ... }
            end
        end
    end
```

### Design notes

- Prices are whole cents (`int`) everywhere, including the catalog, so there are no floating-point rounding errors. They become decimal amounts only in JSON responses (`cents_to_amount`) and in the order file (`format_amount`).
- VAT is the constant `VAT_PERCENT` in `handlers/pricing.py`, an integer percentage so the calculation stays in whole cents. An order's VAT is calculated once on the summed net amount, not per line.
- Python integers never overflow, but `MAX_NET_CENTS` and the 64-bit range check on quantities keep the limits of the earlier Go version, so the same requests are accepted and refused.
- JSON input is checked by hand against each request type's `FIELDS`, so error messages name the field (`products[0].quantity must be an integer`) and no validation library is needed. `true`/`false` are refused as numbers, although `bool` is a subclass of `int` in Python.
- Responses are compact UTF-8 JSON (`ensure_ascii=False`), so `Vetebröd` is sent as is, not as `Vetebr\u00f6d`.
- Order file names are built only from letters, digits and `-`, and text fields may not contain control characters, so request data cannot change the file path or add lines to the file.
- Order files are opened with mode `"x"` (exclusive create), so two orders at the same moment can never overwrite each other; the second one gets the next counter.
- Order dates are always in Swedish time (`ORDER_TIME_ZONE`), not the server's time zone, which is UTC on Azure. `tzdata` provides the time zone database where the system has none.
- `function_app.py` only wires things together. One `RequestHandler` is created when the app starts and shared by all three functions.
- There is one Azure function per endpoint, so each has its own metrics and on/off switch in Azure. Routes and methods are declared once, in the `@app.route` decorators.
- All file handling is in `storage`. `handlers` decides *what* an order is (validation, prices, VAT); `storage` decides *how* it is saved. Saving somewhere else, such as Blob Storage, would only change `storage` and `ORDER_DIR`.
- `OrderWriter.write` checks the file-name parts itself as well, so it is safe to use even without `Validator`.

### Known gaps

- **Order files don't work on Azure.** On Azure the app folder is read-only when the app runs from a package, so `POST /api/orders` returns `500`. Even where it is writable, files would be lost on restart and split between instances. Orders need to be saved somewhere else, such as Azure Blob Storage.
- **`local.settings.json` is not in git.** After a fresh clone, it has to be created by hand before `func start` (see [Getting started](#getting-started)).
- **No licence.** Without a `LICENSE` file, others have no right to use, copy or change the code.
- **Tests.** There are no tests.

## Naming conventions

- Follows [PEP 8](https://peps.python.org/pep-0008/): modules and packages are lowercase (`request_handler.py`, `handlers`), classes `PascalCase` (`RequestHandler`, `OrderWriter`), functions, methods and variables `snake_case` (`calculate_total_price`, `file_name_part`), and constants `UPPER_SNAKE_CASE` (`VAT_PERCENT`, `MAX_BODY_BYTES`).
- Packages are short, lowercase words named after their role (`handlers`, `storage`), directly in the repository root next to `function_app.py`. Each `__init__.py` exports only what other packages need (`__all__`).
- Names starting with `_` are internal to their module or class (`_read_request`, `_find_product`, `_handler`).
- Helper classes are named `<Purpose>Handler` (`RequestHandler`, `JsonHandler`, `ErrorHandler`), or after their role (`Validator`, `OrderWriter`). Their methods start with a verb (`read_body`, `decode`, `write`, `validate_product_request`).
- Validation methods are named `validate_<what>` and raise `RequestError` on failure (they return nothing).
- Exceptions end in `Error` (`RequestError`, `TotalTooLargeError`, `StorageError`).
- Alternative constructors are class methods named `create` or `from_<source>` (`RequestHandler.create`, `ProductRequest.from_json`); the opposite direction is `to_<target>` (`to_json`).
- Amounts in cents end in `_cents` (`price_cents`, `vat_cents`); constants state their unit (`VAT_PERCENT`, `MAX_BODY_BYTES`) or start with `MAX_`/`MIN_` for limits.
- Module names match the main class or responsibility they hold (`request_handler.py` → `RequestHandler`, `order_writer.py` → `OrderWriter`, `pricing.py` → price calculation).
- Azure function names are the Python function names in `function_app.py` (`get_all_products`, `calculate_total_price`, `create_order`).
- JSON fields use `camelCase` (`productId`, `priceExclVat`, `totalPrice`, `firstName`, `postalCode`); Python attributes use `snake_case` (`product_id`), and `from_json`/`to_json` map between them.
- Routes use lowercase kebab-case (`/calculate-total-price`) under the `/api` prefix. Collections use a plural noun, and creating an item is `POST` on the collection (`POST /api/orders`).
- Order files are named `firstname_lastname_yyyyMMdd.txt`, in lower case with `-` for spaces in a name, and `_<n>` added for the second order and later ones on the same date.
- Code, comments, JSON fields and error messages are in English. Text meant for people reading order files (the labels in `format_order`) is in Swedish.
- All public functions, classes and modules have a docstring; all functions have type hints.

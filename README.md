# Stripe Payment Element Integration

This is a demo of a payment system that combines the Stripe Payment Element and the PaymentIntents API in a bookstore built with Python and Flask.
By using this implementation, you can explore Stripe's payment mechanism and test actual transactions.

## 1. Getting started (Build, Configure, and Run)

### Prerequisites

- Python 3.12+ (tested on 3.14)
- Flask 3.1.3
- stripe 17.1.0
- python-dotenv 1.2.4
- A Stripe account (test mode) and its API keys from the [Stripe Dashboard](https://dashboard.stripe.com/test/apikeys)

### Setup
1. Clone the repository:

   ```bash
   git clone https://github.com/yukamoja/sa-takehome-project-python.git
   cd sa-takehome-project-python
   ```

2. Create and activate a virtual environment, then install dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate   # fish: source .venv/bin/activate.fish
   pip install -r requirements.txt
   ```

3. Configure environment variables:

   ```bash
   cp sample.env .env
   ```

   Edit `.env` and set your test-mode keys:

   ```
   STRIPE_PUBLISHABLE_KEY=pk_test_xxx
   STRIPE_SECRET_KEY=sk_test_xxx
   ```

   > `.env` is excluded from version control. Never commit your secret key.

### Running

```bash
flask run
```

Open http://localhost:5000 in your browser.

### Testing the payment flow

1. Select a book on the home page and click Purchase.
2. On the checkout page, enter a test card in the Payment Element:

   | Scenario | Card number |
   |---|---|
   | Successful payment | `4242 4242 4242 4242` |
   | 3D Secure authentication required | `4000 0025 0000 3155` |
   | Declined (insufficient funds) | `4000 0000 0000 9995` |
   | Declined (generic) | `4000 0000 0000 0002` |

   Use any future expiry date, any 3-digit CVC, and any postal code.
3. On success, you are redirected to the success page showing the amount charged and the PaymentIntent ID.

![](./docs/Screenshot%202026-12-11%20at%2017.45.21.png)

4. Verify the payment in the [Stripe Dashboard → Payments](https://dashboard.stripe.com/test/payments).

![](./docs/Screenshot%202026-12-11%20at%2017.47.06.png)
![](./docs/Screenshot%202026-12-11%20at%2017.48.28.png)

## 2. Architecture & how it works

### Payment Flow

```mermaid
sequenceDiagram
    participant B as Browser
    participant S as Flask Server
    participant St as Stripe API

    B->>S: GET /checkout?item=1
    S-->>B: Render checkout page (public key + item_id)
    B->>S: POST /create-payment {"item": "1"}
    S->>St: Create PaymentIntent (amount, currency, metadata)
    St-->>S: client_secret
    S-->>B: {clientSecret}
    B->>B: Mount Payment Element
    B->>St: stripe.confirmPayment()
    St-->>B: Redirect /success?payment_intent=pi_xxx
    B->>S: GET /success?payment_intent=pi_xxx
    S->>St: Retrieve PaymentIntent
    St-->>S: status, amount, metadata
    S-->>B: Render success page
```

1. The server determines the price from the selected item ID. The client never sends the amount.
2. The server creates a PaymentIntent and passes only the `client_secret` to the browser.
3. Stripe.js mounts the Payment Element and confirms the payment directly with Stripe, so card data never touches the server.
4. After confirmation (including 3D Secure if required), Stripe redirects to `/success`.
5. The server retrieves the PaymentIntent to verify its status before showing the result.

### Application structure & Design

```
.
├── app.py                  # Flask routes and Stripe API calls
├── views/
│   ├── layouts/main.html   # Base layout (Bootstrap + Stripe.js)
│   ├── index.html          # Book catalog
│   ├── checkout.html       # Checkout form & Payment Element mount point
│   └── success.html        # Payment confirmation
├── public/
│   ├── js/checkout.js      # Payment Element initialization & confirmation
│   ├── js/custom.js        # Cent-to-dollar formatting
│   ├── css/custom.css
│   └── images/
├── requirements.txt
└── sample.env              # Environment variable template
```

Design decisions:

- Server-side pricing: Amounts are defined on the server to prevent client-side tampering.
- Secret isolation: The secret key stays on the server; the browser only receives the publishable key and `client_secret`.
- Server-side verification: The success page re-fetches the PaymentIntent instead of trusting URL parameters.
- Dynamic payment methods: `automatic_payment_methods` lets payment methods be managed from the Dashboard without code changes.

## 3. Approach, Documentation and Challenges

### Approach
Before implementation, I researched the codebase and Stripe's options (steps 1–2). I then built the integration (step 3) and verified it with Stripe test cards and intentionally invalid inputs (step 4).

1. Audited the boilerplate and identified gaps
   - Reviewed the existing Flask routes (`app.py`) and Jinja2 templates (`views/`).
   - Identified the following missing pieces:
     - shared server-side product pricing
     - PaymentIntent creation
     - Payment Element integration
     - server-side verification on `/success`.

2. Chose the integration pattern
   - Selected the PaymentIntents API with Stripe Payment Element (`automatic_payment_methods` enabled).
   - Separated PaymentIntent creation into a dedicated `POST /create-payment` endpoint so future extensions (e.g., discounts, quantity updates, or Customers) can be added.

3. Implemented end-to-end in layers
   - Backend (`app.py`):
     - extracted a server-side `PRODUCTS` dictionary
     - added `POST /create-payment`
     - updated `GET /success` to verify status via `stripe.PaymentIntent.retrieve()`
   - Frontend (`views/`, `public/js/checkout.js`):
     - loaded Stripe.js
     - mounted the Payment Element
     - added duplicate-submission protection
     - showed decline/validation errors inline

4. Detailed testing
   - Tested successful payments, declined cards, and 3D Secure authentication flows using Stripe test cards.
   - Verified invalid-input handling (`/checkout?item=999`, missing or invalid `payment_intent` on `/success`).

### References
I found the API I needed in the Stripe Docs below.

- [Stripe Docs: Accept a payment (Payment Element)](https://docs.stripe.com/payments/accept-a-payment)
- [Stripe Docs: Stripe.js Reference confirmPayment](https://docs.stripe.com/js/payment_intents/confirm_payment)
- [Stripe API Reference: PaymentIntents](https://docs.stripe.com/api/payment_intents)
- [Stripe Docs: Testing (card number for testing)](https://docs.stripe.com/testing)
- [stripe-python GitHub: Working with API resources](https://github.com/stripe/stripe-python#working-with-api-resources)

### Challenges
- Outdated boilerplate dependencies and Python compatibility
  - Challenge: The original `requirements.txt` pinned older versions of Flask and `stripe` that required an end-of-life Python (3.10) and did not align with current Stripe SDK documentation.
  - Resolution: Upgraded `requirements.txt` (`Flask==3.1.3`, `stripe==17.1.0`, `python-dotenv==1.2.4`) to run on a supported Python (tested on Python 3.14) and align with the latest Stripe API docs and SDK behavior.

- `stripe-python` v17 `StripeObject` handling
  - Challenge: Calling `intent.metadata.get('item_title')` on the retrieved PaymentIntent raised an `AttributeError` because `stripe-python` v17 returns a `StripeObject` rather than a native Python `dict`.
  - Resolution: Converted metadata via `intent.metadata.to_dict().get('item_title')` (with a guard for empty metadata) after checking the `stripe-python` SDK documentation.

## 4. Production readiness & Future architecture

### Reliability

- Use webhooks (`payment_intent.succeeded`, `payment_intent.payment_failed`) as the source of truth for fulfillment, since the browser redirect can fail or be closed.
- Send idempotency keys on PaymentIntent creation to safely retry on network errors.
- Implement retries with exponential backoff and handle Stripe error types explicitly.

### Data persistence

- Store orders in a database (e.g., PostgreSQL) linked to the PaymentIntent ID.
- Manage products and prices via a product catalog (or Stripe Products/Prices) instead of hard-coded values.

### Security

- Manage API keys with a secret manager and use restricted API keys where possible.
- Verify webhook signatures with the endpoint secret.
- Enforce HTTPS, CSRF protection, and a Content Security Policy that allows Stripe.js.
- Enable Radar rules for fraud prevention.

### Observability

- Use structured logging that includes the PaymentIntent ID and `Stripe-Request-Id` for traceability.
- Track metrics such as payment success rate, decline reasons, and API latency.
- Forward logs and metrics to a monitoring platform (e.g., Splunk, Splunk Observability Cloud) with alerts on error spikes and webhook failures.
- Monitor webhook delivery status in the Stripe Dashboard.

# Service Booking System — Frontend

A React + TypeScript single-page application for the Service Booking System
FastAPI backend. Customers can browse services and manage bookings; admins can
manage services, bookings, users, and see dashboard statistics.

The frontend is built step by step against the existing API. The backend was
not modified.

---

## 1. What the app does

### Public
- Browse the service catalogue.
- Search by name, filter by price range, sort, and paginate.
- Open a service detail page.
- Register a customer account or log in.

### Customer
- Dashboard with booking counts by status and the next upcoming booking.
- Create a booking with a 15-minute slot in the future.
- List, filter, and paginate personal bookings.
- Cancel a booking when the backend says it is allowed.

### Admin
- Dashboard with status counts, completed revenue, pipeline totals, and recent
  bookings.
- Create, edit, deactivate, and reactivate services.
- Filter bookings and move them through the allowed status transitions.
- Search users and activate or deactivate accounts.

---

## 2. Tech stack

| Area | Choice |
| --- | --- |
| UI | React 19 |
| Language | TypeScript 6 |
| Build tool | Vite 8 |
| Routing | React Router 7 |
| Linting | ESLint 10 + `typescript-eslint` + React Hooks plugin |
| Styling | Tailwind CSS with the `@tailwindcss/vite` plugin |
| API | Native `fetch` wrapper with typed endpoints |

No additional state-management or data-fetching library is used. Auth state
lives in React context; server data is loaded with a small `useApiQuery` hook.

---

## 3. Prerequisites

- Node.js 20+ and npm
- The FastAPI backend running locally on `http://localhost:8000`
- Python/`uv` only for running the backend (not needed for the frontend itself)

---

## 4. Quick start

### 4.1 Start the backend

From `E:\serviceBOsystem\backend`:

```powershell
uv run uvicorn app.main:app --reload
```

Check it:

```powershell
Invoke-WebRequest http://localhost:8000/health
# {"status":"ok"}
```

### 4.2 Configure the frontend

No API URL is needed by default. The app calls same-origin `/api` and `/health`:

- `npm run dev` proxies them to `http://localhost:8000` (`vite.config.ts`).
- The deployed app proxies them to Render (`vercel.json`).

Same-origin requests keep the HttpOnly auth cookies first-party, so
`SameSite=Lax` continues to work.

To use a different backend origin, copy `.env.example` to `.env` and set
`VITE_API_URL` (no trailing slash), then restart the dev server:

```powershell
cd E:\serviceBOsystem\frontend
Copy-Item .env.example .env
```

```dotenv
VITE_API_URL=http://localhost:8000
```

Authentication uses host-only HttpOnly cookies. If you set `VITE_API_URL`
explicitly, the page and that URL must use the **same host**: `localhost` with
`localhost`, or `127.0.0.1` with `127.0.0.1`.

### 4.3 Install and run

```powershell
npm install
npm run dev
```

Open `http://localhost:5173`.

The backend CORS/CSRF allowlist already contains both
`http://localhost:5173` and `http://127.0.0.1:5173`, so either page origin works
with the dev proxy.

### 4.4 Demo accounts

Available when the backend demo seed has been run:

| Role | Email | Password |
| --- | --- | --- |
| Customer | `customer@example.com` | `Customer123!` |
| Admin | `admin@example.com` | `Admin123!` |

New registrations always create a `CUSTOMER` account.

---

## 5. Scripts

| Command | What it does |
| --- | --- |
| `npm run dev` | Start the Vite dev server with HMR |
| `npm run typecheck` | Type-check with `tsc -b` |
| `npm run lint` | Run ESLint over the project |
| `npm run build` | Type-check and produce a production build in `dist/` |
| `npm run preview` | Serve the production build locally |

---

## 6. Project structure

```text
frontend/
├─ .env.example              # documented API URL
├─ index.html                # page title and metadata
├─ public/
│  ├─ favicon.svg
│  └─ icons.svg
└─ src/
   ├─ main.tsx               # React root
   ├─ index.css              # Tailwind entry, theme tokens, and global base styles
   ├─ App.tsx                # route map, provider, role guards
   ├─ vite-env.d.ts          # VITE_API_URL typing
   ├─ api/
   │  ├─ client.ts           # fetch wrapper, cookie session, refresh, ApiError
   │  └─ endpoints.ts        # typed API surface
   ├─ auth/
   │  ├─ context.ts          # AuthContext and useAuth
   │  ├─ AuthProvider.tsx    # session bootstrap, login/register/logout
   │  └─ RequireRole.tsx     # route guard
   ├─ components/
   │  ├─ Layout.tsx          # header, nav, footer, API health indicator
   │  ├─ PageHeader.tsx
   │  ├─ AdminTabs.tsx
   │  ├─ StatusBadge.tsx
   │  ├─ Pagination.tsx
   │  ├─ Alert.tsx
   │  ├─ Loading.tsx
   │  ├─ EmptyState.tsx
   │  └─ Modal.tsx
   ├─ hooks/
   │  ├─ useApiHealth.ts     # one-time /health ping for the footer
   │  └─ useApiQuery.ts      # loading / error / reload state machine
   ├─ lib/
   │  ├─ format.ts           # money, dates, labels, API error helpers
   │  └─ datetime.ts         # local date/time -> ISO, 15-minute slots
   ├─ pages/
   │  ├─ ServicesPage.tsx
   │  ├─ ServiceDetailPage.tsx
   │  ├─ LoginPage.tsx
   │  ├─ RegisterPage.tsx
   │  ├─ DashboardPage.tsx
   │  ├─ MyBookingsPage.tsx
   │  ├─ BookingCreatePage.tsx
   │  ├─ AdminDashboardPage.tsx
   │  ├─ AdminServicesPage.tsx
   │  ├─ AdminBookingsPage.tsx
   │  ├─ AdminUsersPage.tsx
   │  └─ NotFoundPage.tsx
   └─ types/
      └─ models.ts           # shared API types
```

---

## 7. Step-by-step build log

### Step 1 — Scaffold the Vite application

Created the frontend inside the existing repository with the React +
TypeScript template:

```powershell
cd E:\serviceBOsystem
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install
```

The template was intentionally kept small. The default demo components and
styles were removed or replaced as the real screens were built.

Verified the dev server started on `http://localhost:5173`.

### Step 2 — Install runtime dependencies

```powershell
npm install react-router-dom
```

Added a `typecheck` script so type checking can be run on its own:

```json
{
  "scripts": {
    "dev": "vite",
    "typecheck": "tsc -b",
    "build": "tsc -b && vite build",
    "lint": "eslint .",
    "preview": "vite preview"
  }
}
```

Kept the generated ESLint and TypeScript configuration. Adjusted
`.gitignore` so that `.env` is ignored while `.env.example` is tracked.

### Step 3 — Environment and API foundation

Files added:

- `.env.example` — documents `VITE_API_URL`.
- `.env` — local value, git-ignored.
- `src/vite-env.d.ts` — types `import.meta.env.VITE_API_URL`.
- `src/api/client.ts` — the single HTTP entry point.
- `src/hooks/useApiHealth.ts` — pings `/health` for the footer indicator.

`src/api/client.ts` is responsible for:

1. Reading optional `VITE_API_URL` and stripping any trailing slash; an empty
   value means same-origin requests.
2. Adding `Accept: application/json`.
3. Sending JSON bodies, or `application/x-www-form-urlencoded` for login.
4. Sending `credentials: "include"` so the browser attaches the HttpOnly auth
   cookies; no token header or token storage exists in JavaScript.
5. Converting non-2xx responses into a typed `ApiError` that carries the
   backend error envelope:

   ```json
   { "error": { "code": "...", "message": "...", "fields": [], "request_id": "..." } }
   ```

6. Turning network failures into `ApiError` with code `NETWORK_ERROR`.
7. Refreshing the cookie session once on `401` and retrying the request.

The shared `request<T>()` function means pages never call `fetch` directly.

The footer shows `API same-origin · connected/offline` (or the configured URL),
which makes a wrong `VITE_API_URL` or a stopped backend immediately visible.

### Step 4 — Routing, layout, and placeholders

Installed and configured React Router. Created:

- `Layout` with the brand, role-aware navigation, logout control, routed
  content, and footer.
- `PagePlaceholder` for the first pass (later deleted).
- The full route map in `App.tsx`:

  | Path | Page | Access |
  | --- | --- | --- |
  | `/` | redirect to `/services` | Public |
  | `/services` | Catalogue | Public |
  | `/services/:id` | Service detail | Public |
  | `/login` | Login | Public |
  | `/register` | Register | Public |
  | `/dashboard` | Customer dashboard | Customer |
  | `/bookings` | My bookings | Customer |
  | `/bookings/new` | Create booking | Customer |
  | `/admin` | Admin overview | Admin |
  | `/admin/services` | Manage services | Admin |
  | `/admin/bookings` | Manage bookings | Admin |
  | `/admin/users` | Manage users | Admin |
  | `*` | Not found | Public |

Replaced the default Vite styling with Tailwind CSS through the Vite plugin.
`src/index.css` imports Tailwind, defines the shared colour and font tokens,
and sets global base styles; page and component layouts use Tailwind utilities.
Updated the document title and meta description in `index.html`.

### Step 5 — Authentication and session handling

The browser never sees an authentication token. `POST /auth/login` verifies
the credentials, sets two host-only **HttpOnly** cookies, and returns the
signed-in `User`:

| Cookie | Path | Purpose |
| --- | --- | --- |
| `access_token` | `/api/v1` | Short-lived JWT for protected API calls |
| `refresh_token` | `/api/v1/auth` | Opaque rotating token used only by refresh/logout |

Both cookies use `SameSite=Lax`; `Secure` is enabled outside local/test. There
are no token strings in the login or refresh JSON, and no token storage API in
the frontend.

Login is **form-encoded** (`application/x-www-form-urlencoded`) because the
backend uses `OAuth2PasswordRequestForm`; `username` is the email.
Registration, refresh, and logout use no token body.

#### CSRF protection

Unsafe requests (`POST`, `PATCH`, `DELETE`) that use the auth cookies, plus the
login/refresh/logout endpoints, must send an `Origin` header from the backend's
CORS allowlist. A missing or untrusted Origin is rejected with
`403 CSRF_ORIGIN_INVALID` before cookie authentication runs. `SameSite=Lax`
provides a second layer for ordinary cross-site requests.

#### Cookie session client — `src/api/client.ts`

- Every fetch sends `credentials: "include"`; the browser attaches cookies.
- If a request returns `401`, the client posts to `/auth/refresh` once and
  retries the original request once.
- **Single-flight refresh:** concurrent requests share one refresh promise.
  This matters because the backend rotates the refresh cookie and treats reuse
  of an old token as a leaked session, revoking the whole family.
- A failed refresh notifies `AuthProvider` through the unauthorized handler;
  JavaScript cannot clear HttpOnly cookies itself.

#### Auth state — `src/auth/AuthProvider.tsx`

- On first load, calls `GET /auth/me` only when the `svc.session` hint in
  `localStorage` says this browser has signed in. Both cookies are HttpOnly, so
  a readable hint is what keeps a signed-out visitor from firing the probe
  (`401`) and then `/auth/refresh` (`401`) on every page load. Login sets the
  hint; logout and a failed refresh clear it.
- Exposes `user`, `status` (`loading | authenticated | anonymous`),
  `isAdmin`, `login`, `register`, and `logout` through `AuthContext`.
- `register()` creates the account and then logs in with the same credentials.
- `logout()` waits for the server-confirmed `204`, which expires both cookies,
  and only then clears local state and navigates away.
- If logout cannot reach the API, the user **stays signed in** and the layout
  shows an error with a retry action. A network failure must not pretend the
  session ended when the cookies still exist.
- The previous `svc.tokens` localStorage entry is removed on startup. Existing
  users must log in once after this migration because old bearer tokens are no
  longer accepted.

#### Route guards — `src/auth/RequireRole.tsx`

- Anonymous visitors are redirected to `/login`, with the requested URL kept
  in router state so they return after signing in.
- A signed-in user who opens the wrong area is redirected to their own home
  page (`/dashboard` for customers, `/admin` for admins).
- While the session is being restored, a short “Checking your session…”
  message is shown.

#### Account screens

- `LoginPage` — email/password form, inline API error, demo account hints.
- `RegisterPage` — full name, email, password, confirmation, and field-level
  errors mapped from the backend error envelope.

The API never puts the role inside the access token, so the UI always relies
on the `role` returned by `/auth/me`.

### Step 6 — Public service catalogue

Added typed models in `src/types/models.ts`. Prices are typed as strings
because FastAPI serialises `Decimal` as a JSON string such as `"45.50"`; the
UI formats them for display instead of doing floating-point maths.

#### Catalogue — `src/pages/ServicesPage.tsx`

Uses `GET /api/v1/services` with:

- `search`
- `min_price` / `max_price`
- `sort_by` = `name | price | created_at`
- `sort_order` = `asc | desc`
- `page` and `page_size`

The page has a search field, price range, sort selector, a Clear action, a
responsive card grid, loading/error/empty states, and pagination.

#### Detail — `src/pages/ServiceDetailPage.tsx`

Uses `GET /api/v1/services/{id}` and shows description, price, duration, and
availability. The booking call to action adapts to the visitor:

- Anonymous → “Log in to book”.
- Customer → “Book this service”, linking to
  `/bookings/new?service=<id>`.
- Admin → an explanatory note, since booking creation is customer-only.

### Step 7 — Customer dashboard and bookings

#### Dashboard — `src/pages/DashboardPage.tsx`

Uses:

- `GET /api/v1/bookings/summary` for counts by status and the next upcoming
  booking.
- `GET /api/v1/bookings?page_size=5&sort_by=created_at&sort_order=desc` for
  recent bookings.

Shows one stat card per status, an upcoming-booking panel, and a recent
bookings table.

#### Create booking — `src/pages/BookingCreatePage.tsx`

Uses `POST /api/v1/bookings` with:

```json
{
  "service_id": "uuid",
  "scheduled_at": "2026-12-04T18:30:00.000Z",
  "contact_phone": "+1 555 0100",
  "notes": "optional"
}
```

Rules enforced in the UI, matching the backend:

- The slot must be in the future.
- The slot must be on an exact 15-minute boundary.
- `scheduled_at` is sent as a timezone-aware ISO string.
- Phone and notes are trimmed and omitted when empty.

The date field defaults to tomorrow. Time is a select of 15-minute slots from
08:00 to 18:00. Backend field errors are attached to the matching inputs.
After success the user is sent to `/bookings` with a success notice.

#### My bookings — `src/pages/MyBookingsPage.tsx`

Uses `GET /api/v1/bookings` with status and date-range filters, sorted by
`scheduled_at` descending, plus pagination.

Each row shows the service, scheduled time, price at booking, and status.
The Cancel button is rendered only when the API returns `can_cancel: true`,
and calls `POST /api/v1/bookings/{id}/cancel`. This keeps client behaviour in
sync with the backend's cancellation rules (pending or confirmed, before the
start time).

### Step 8 — Admin area

`AdminTabs` adds sub-navigation across the four admin screens.

#### Overview — `src/pages/AdminDashboardPage.tsx`

Uses `GET /api/v1/admin/stats` and shows:

- Total bookings.
- Completed revenue.
- Pending, confirmed, and in-progress pipeline values.
- Counts by status.
- Recent bookings.

#### Services — `src/pages/AdminServicesPage.tsx`

Uses:

- `GET /api/v1/admin/services` with search and availability filters.
- `POST /api/v1/admin/services`.
- `PATCH /api/v1/admin/services/{id}`.
- `DELETE /api/v1/admin/services/{id}` (deactivate).

Create and edit share a modal form with validation for name, price
(`>= 0`, two decimals), and duration (`1..1440`). The table also supports
reactivating an inactive service through `PATCH { is_available: true }`.

#### Bookings — `src/pages/AdminBookingsPage.tsx`

Uses:

- `GET /api/v1/admin/bookings` with status and date filters.
- `PATCH /api/v1/admin/bookings/{id}/status`.

The “Next action” column renders exactly the statuses returned in
`allowed_next_statuses`, so the UI cannot offer an invalid transition:

```text
PENDING     -> CONFIRMED | CANCELLED
CONFIRMED   -> IN_PROGRESS | CANCELLED
IN_PROGRESS -> COMPLETED
COMPLETED   -> (terminal)
CANCELLED   -> (terminal)
```

Cancelling asks for confirmation first.

#### Users — `src/pages/AdminUsersPage.tsx`

Uses:

- `GET /api/v1/admin/users` with search, role, and active filters.
- `PATCH /api/v1/admin/users/{id}` with `{ is_active }`.

The current admin's own Deactivate button is disabled, matching the backend
rule that prevents self-deactivation.

### Step 9 — Shared states, formatting, and responsive polish

Reusable pieces:

- `Alert` — error/success/info banner with optional retry.
- `Loading` — accessible status text.
- `EmptyState` — consistent “nothing here” panel with an action.
- `Pagination` — previous/next plus “Page X of Y · N results”.
- `Modal` — Escape/backdrop close, body scroll lock, labelled dialog.
- `StatusBadge` — one colour per booking status.
- `PageHeader` — eyebrow, title, description, actions.
- `useApiQuery` — loading/error/reload lifecycle with cancellation guard.

Formatting helpers in `src/lib/format.ts`:

- `formatMoney` uses `Intl.NumberFormat` with NPR, rendered as `Rs 1,500.00`.
- `formatDateTime` / `formatDate` use the visitor's locale.
- `statusLabel` and `roleLabel` produce readable labels.
- `getErrorMessage` and `getFieldErrors` translate `ApiError`.

Responsive behaviour is implemented with Tailwind utilities:

- Catalogue and dashboard content reflow across phone, tablet, and desktop widths.
- Tables scroll horizontally within their own containers on small screens.
- Login and registration use centered account surfaces; the booking form uses a wider centered column.
- Booking date/time fields stack on narrow screens and sit side by side when space allows.
- The mobile header keeps account controls and visible horizontally scrollable route links in deliberate rows.
- Stable scrollbar gutter prevents the shared header from shifting between routes.

Accessibility basics:

- Every input is inside a visible, associated `<label>`.
- Icon-only close button has an `aria-label`.
- Alerts use `role="alert"` or `role="status"`.
- Loading text uses `role="status"`.
- Modal is `role="dialog"` with `aria-modal="true"`.

### Step 10 — Verification

All commands were run in `E:\serviceBOsystem\frontend`:

```powershell
npm run typecheck   # passed
npm run lint        # passed
npm run build       # passed
```

Production build result:

```text
dist/index.html                   0.54 kB │ gzip:  0.33 kB
dist/assets/index-*.css          12.00 kB │ gzip:  2.99 kB
dist/assets/index-*.js          306.63 kB │ gzip: 92.65 kB
✓ built
```

Live API checks against the running backend:

- `GET /health` → `{"status":"ok"}`.
- Customer login → `200` with `customer@example.com` and HttpOnly
  `access_token` / `refresh_token` cookies; no token fields in the JSON.
- `GET /auth/me` with the cookies → `customer@example.com`, role `CUSTOMER`,
  active.
- Refresh rotation → `204` and a new refresh cookie value.
- Unsafe request with `Origin: https://attacker.example` → `403
  CSRF_ORIGIN_INVALID`.
- `GET /services` → paginated, sorted results.
- `GET /bookings/summary` → status counts and next upcoming booking.
- `POST /bookings` → `201 PENDING`, price snapshot `45.50`, `can_cancel: true`.
- `POST /bookings/{id}/cancel` → `CANCELLED`, `can_cancel: false`.
- Admin login, `GET /admin/stats`, `/admin/bookings`, `/admin/users`,
  `/admin/services` → all returned expected data.
- `POST /auth/logout` → `204` and expired auth cookies.
- CORS preflight from `http://localhost:5173` → allowed.

Headless Chrome checks against the running dev server:

- Public catalogue rendered live service data and the footer showed
  `connected`.
- Anonymous `/dashboard` redirected to `/login`.
- Customer login reached `/dashboard` with status cards and recent bookings,
  with no `svc.tokens` in localStorage and no readable auth cookies in
  `document.cookie`.
- Reloading `/dashboard` restored the session from the HttpOnly cookies.
- Deleting the access cookie triggered the cookie refresh and restored it.
- Logout returned to `/services` and removed both auth cookies.
- Simulated logout failure kept the signed-in UI visible with an error.
- A customer opening `/admin` was redirected back to `/dashboard`.
- Admin login reached `/admin` with statistics.
- Admin services, bookings, and users tables all rendered rows.
- An admin opening `/bookings/new` was redirected back to `/admin`.
- A booking was created through the UI, appeared as `Pending`, and was
  cancelled through the customer list.


---

## 8. API integration notes

### Base URL

```ts
const API_URL = (import.meta.env.VITE_API_URL ?? "")
  .replace(/\/+$/, "")
```

An empty `API_URL` means same-origin. Development uses the Vite proxy;
production uses the Vercel rewrites in `vercel.json`.

### Endpoints used

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| `GET` | `/health` | Public | Footer status |
| `POST` | `/api/v1/auth/register` | Public | Create customer |
| `POST` | `/api/v1/auth/login` | Public | Form-encoded login; sets HttpOnly cookies |
| `POST` | `/api/v1/auth/refresh` | Refresh cookie | Rotate cookie pair; `204` |
| `POST` | `/api/v1/auth/logout` | Refresh cookie | Revoke session and clear cookies |
| `POST` | `/api/v1/auth/logout-all` | User | Revoke all sessions and clear cookies |
| `GET` | `/api/v1/auth/me` | User | Session bootstrap |
| `GET` | `/api/v1/services` | Public | Catalogue |
| `GET` | `/api/v1/services/{id}` | Public | Service detail |
| `POST` | `/api/v1/bookings` | Customer | Create booking |
| `GET` | `/api/v1/bookings/summary` | Customer | Dashboard summary |
| `GET` | `/api/v1/bookings` | Customer | My bookings |
| `GET` | `/api/v1/bookings/{id}` | Customer | Booking detail |
| `POST` | `/api/v1/bookings/{id}/cancel` | Customer | Cancel booking |
| `GET` | `/api/v1/admin/stats` | Admin | Dashboard stats |
| `GET` | `/api/v1/admin/services` | Admin | All services |
| `POST` | `/api/v1/admin/services` | Admin | Create service |
| `PATCH` | `/api/v1/admin/services/{id}` | Admin | Update service |
| `DELETE` | `/api/v1/admin/services/{id}` | Admin | Deactivate service |
| `GET` | `/api/v1/admin/bookings` | Admin | All bookings |
| `PATCH` | `/api/v1/admin/bookings/{id}/status` | Admin | Change status |
| `GET` | `/api/v1/admin/users` | Admin | All users |
| `PATCH` | `/api/v1/admin/users/{id}` | Admin | Activate/deactivate |

### Error handling

The backend always uses this envelope:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed.",
    "fields": [{ "field": "email", "message": "..." }],
    "request_id": "..."
  }
}
```

`ApiError` keeps `status`, `code`, `message`, and `fields`. Forms show
`message` in an alert and place matching `fields` under the relevant input.
Every data screen offers a retry action.

### Money and dates

- Prices are decimal strings from the API. The UI formats them, and never
  performs arithmetic on them.
- `scheduled_at` is sent as an ISO-8601 string with a timezone. The backend
  normalises it to UTC.
- Slot times are built from the browser's local date/time and converted with
  `toISOString()`, so users pick times in their own timezone.

### Pagination

`Page<T>` has `items`, `total`, `page`, `page_size`, and `pages`. The maximum
accepted `page_size` is 100. All list screens surface a Previous/Next control
and the total result count.

---

## 9. Configuration reference

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `VITE_API_URL` | No | _(empty = same-origin)_ | Optional backend origin without a trailing slash. Leave unset to use the dev proxy / Vercel rewrites |

Vite only exposes variables prefixed with `VITE_`. Restart the dev server
after changing `.env`.

---

## 10. Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Footer says `API ... · offline` | Backend stopped or wrong URL | Start uvicorn; check `.env` |
| Requests fail with CORS | Frontend opened on a non-allowed origin | Use `localhost:5173` or `127.0.0.1:5173`, or update backend CORS |
| Requests return `403 CSRF_ORIGIN_INVALID` | Unsafe request had a missing/untrusted `Origin` | Use an allowed origin; the API only accepts cookie-authenticated mutations from its CORS allowlist |
| Login works but the session disappears | Page and API use different sites; third-party cookies blocked | Leave `VITE_API_URL` unset so requests stay same-origin, or use the Vercel proxy |
| Login says invalid credentials | Demo seed not applied | Run the backend seed, or register a new account |
| Login fails with a network error | Backend not reachable | Confirm `GET /health` responds |
| Session disappears after reload | HttpOnly cookies expired or were cleared | Log in again |
| Every request returns 401 after a refresh failure | Refresh cookie was rotated, revoked, or reused | Log in again |
| Logout shows an error and stays signed in | Logout API unreachable, so cookies could not be cleared | Restore the backend and retry logout |
| Booking button missing | Wrong role | Customers book; admins manage |
| Booking rejected for the slot | Time not on a 15-minute boundary, or in the past | Pick a future 15-minute option |
| Admin sees “forbidden” | Signed in as a customer | Use an admin account |
| Cannot deactivate own admin account | Backend rule | Use another admin account |

---

## 11. Deliberately out of scope

- Docker and container orchestration (deferred; the app runs against a local
  backend).
- Automated frontend tests (no test runner configured yet).
- Admin creation of other admins. Registration always creates customers, and
  admin provisioning remains a backend concern.

---

## 12. Backend relationship

The frontend consumes the documented API. The cookie-auth migration also
changed backend auth endpoints, so the backend now returns the signed-in user
from login and keeps both tokens in HttpOnly cookies. The backend remains
responsible for:

- Password hashing and authentication.
- Refresh-token rotation and reuse detection.
- Role enforcement and account deactivation.
- Booking validation, price snapshotting, cancellation rules, and status
  transitions.
- Pagination, filtering, sorting, and statistics.

The UI mirrors backend rules but never replaces server-side validation.

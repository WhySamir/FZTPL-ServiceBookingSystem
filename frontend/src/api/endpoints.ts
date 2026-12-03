import type {
  AdminStats,
  Booking,
  BookingCreateInput,
  BookingStatus,
  BookingSummary,
  Page,
  PaymentProof,
  RegisterInput,
  Service,
  ServiceInput,
  User,
} from "../types/models"
import { API_PREFIX, request } from "./client"

type ParamValue = string | number | boolean | null | undefined

function query(params: Record<string, ParamValue>): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") {
      search.set(key, String(value))
    }
  }
  const text = search.toString()
  return text ? `?${text}` : ""
}

export interface ServiceFilters {
  [key: string]: ParamValue
  search?: string
  min_price?: string
  max_price?: string
  sort_by?: "name" | "price" | "created_at"
  sort_order?: "asc" | "desc"
  is_available?: boolean
  page?: number
  page_size?: number
}

export interface BookingFilters {
  [key: string]: ParamValue
  status?: BookingStatus | ""
  date_from?: string
  date_to?: string
  sort_by?: "scheduled_at" | "created_at" | "status"
  sort_order?: "asc" | "desc"
  page?: number
  page_size?: number
}

export interface UserFilters {
  [key: string]: ParamValue
  role?: "CUSTOMER" | "ADMIN" | ""
  is_active?: boolean
  search?: string
  sort_by?: "created_at" | "email"
  sort_order?: "asc" | "desc"
  page?: number
  page_size?: number
}

const base = API_PREFIX

export const api = {
  auth: {
    register: (payload: RegisterInput) =>
      request<User>(`${base}/auth/register`, { method: "POST", body: payload, auth: false }),

    // The backend uses OAuth2PasswordRequestForm, so this is form-encoded.
    login: (email: string, password: string) =>
      request<User>(`${base}/auth/login`, {
        method: "POST",
        body: new URLSearchParams({ username: email, password }),
        auth: false,
      }),

    refresh: () =>
      request<void>(`${base}/auth/refresh`, {
        method: "POST",
        auth: false,
      }),

    logout: () =>
      request<void>(`${base}/auth/logout`, {
        method: "POST",
        auth: false,
      }),

    logoutAll: () => request<void>(`${base}/auth/logout-all`, { method: "POST" }),

    me: () => request<User>(`${base}/auth/me`),
  },

  services: {
    list: (filters: ServiceFilters = {}) =>
      request<Page<Service>>(`${base}/services${query(filters)}`),
    get: (id: string) => request<Service>(`${base}/services/${id}`),
  },

  bookings: {
    create: (payload: BookingCreateInput) =>
      request<Booking>(`${base}/bookings`, { method: "POST", body: payload }),
    summary: () => request<BookingSummary>(`${base}/bookings/summary`),
    list: (filters: BookingFilters = {}) =>
      request<Page<Booking>>(`${base}/bookings${query(filters)}`),
    get: (id: string) => request<Booking>(`${base}/bookings/${id}`),
    cancel: (id: string) =>
      request<Booking>(`${base}/bookings/${id}/cancel`, { method: "POST" }),
    uploadPaymentProof: (id: string, file: File) => {
      const form = new FormData()
      form.append("file", file)
      return request<Booking>(`${base}/bookings/${id}/payment-proof`, {
        method: "POST",
        body: form,
      })
    },
    paymentProof: (id: string) =>
      request<PaymentProof>(`${base}/bookings/${id}/payment-proof`),
  },

  admin: {
    stats: () => request<AdminStats>(`${base}/admin/stats`),

    services: {
      list: (filters: ServiceFilters = {}) =>
        request<Page<Service>>(`${base}/admin/services${query(filters)}`),
      get: (id: string) => request<Service>(`${base}/admin/services/${id}`),
      create: (payload: ServiceInput) =>
        request<Service>(`${base}/admin/services`, { method: "POST", body: payload }),
      update: (id: string, payload: Partial<ServiceInput>) =>
        request<Service>(`${base}/admin/services/${id}`, { method: "PATCH", body: payload }),
      deactivate: (id: string) =>
        request<void>(`${base}/admin/services/${id}`, { method: "DELETE" }),
    },

    bookings: {
      list: (filters: BookingFilters = {}) =>
        request<Page<Booking>>(`${base}/admin/bookings${query(filters)}`),
      get: (id: string) => request<Booking>(`${base}/admin/bookings/${id}`),
      setStatus: (id: string, status: BookingStatus) =>
        request<Booking>(`${base}/admin/bookings/${id}/status`, {
          method: "PATCH",
          body: { status },
        }),
      paymentProof: (id: string) =>
        request<PaymentProof>(`${base}/admin/bookings/${id}/payment-proof`),
    },

    users: {
      list: (filters: UserFilters = {}) =>
        request<Page<User>>(`${base}/admin/users${query(filters)}`),
      setActive: (id: string, isActive: boolean) =>
        request<User>(`${base}/admin/users/${id}`, {
          method: "PATCH",
          body: { is_active: isActive },
        }),
    },
  },
}

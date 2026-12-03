export type Role = "CUSTOMER" | "ADMIN"

export type BookingStatus =
  | "PENDING"
  | "CONFIRMED"
  | "IN_PROGRESS"
  | "COMPLETED"
  | "CANCELLED"

export const BOOKING_STATUSES: BookingStatus[] = [
  "PENDING",
  "CONFIRMED",
  "IN_PROGRESS",
  "COMPLETED",
  "CANCELLED",
]

/** Prices arrive as decimal strings (for example "45.50") to avoid float drift. */
export type Money = string

export interface User {
  id: string
  email: string
  full_name: string
  role: Role
  is_active: boolean
  created_at: string
}

export interface Service {
  id: string
  name: string
  description: string
  price: Money
  duration_minutes: number
  is_available: boolean
  created_at: string
  updated_at: string
}

export interface ServiceSummary {
  id: string
  name: string
  price: Money
}

export interface CustomerSummary {
  id: string
  full_name: string
  email: string
}

export interface Booking {
  id: string
  user_id: string
  service_id: string
  status: BookingStatus
  scheduled_at: string
  contact_phone: string | null
  notes: string | null
  price_at_booking: Money
  cancelled_at: string | null
  created_at: string
  updated_at: string
  payment_proof_uploaded_at: string | null
  has_payment_proof: boolean
  service: ServiceSummary
  customer: CustomerSummary
  can_cancel?: boolean | null
  allowed_next_statuses?: BookingStatus[] | null
}

/** A stored payment screenshot, base64-encoded by the API for direct display. */
export interface PaymentProof {
  booking_id: string
  filename: string
  content_type: string
  uploaded_at: string
  data_url: string
}

export interface BookingSummary {
  counts: Record<string, number>
  next_upcoming: Booking | null
}

export interface AdminStats {
  status_counts: Record<string, number>
  revenue: Money
  pipeline_pending: Money
  pipeline_confirmed: Money
  pipeline_in_progress: Money
  recent_bookings: Booking[]
}

export interface Page<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  pages: number
}

export interface RegisterInput {
  email: string
  full_name: string
  password: string
}

export interface ServiceInput {
  name: string
  description: string
  price: Money
  duration_minutes: number
  is_available: boolean
}

export interface BookingCreateInput {
  service_id: string
  /** ISO-8601 timestamp with a timezone (the API converts it to UTC). */
  scheduled_at: string
  contact_phone?: string
  notes?: string
}

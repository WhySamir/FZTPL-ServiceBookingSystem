/** Slots must sit on an exact 15-minute boundary and be in the future. */
export const SLOT_STEP_MINUTES = 15
export const OPEN_HOUR = 8
export const CLOSE_HOUR = 18

export function localDateInputValue(date = new Date()): string {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, "0")
  const day = String(date.getDate()).padStart(2, "0")
  return `${year}-${month}-${day}`
}

/**
 * Combine a local `<input type="date">` and `<input type="time">` into the
 * timezone-aware ISO string the API expects.
 */
export function buildScheduledAt(date: string, time: string): string | null {
  if (!date || !time) return null

  const value = new Date(`${date}T${time}:00`)
  if (Number.isNaN(value.getTime())) return null

  return value.toISOString()
}

export function isSlotInFuture(date: string, time: string): boolean {
  const scheduledAt = buildScheduledAt(date, time)
  return scheduledAt !== null && new Date(scheduledAt).getTime() > Date.now()
}

export function slotOptions(): string[] {
  const options: string[] = []
  for (let minutes = OPEN_HOUR * 60; minutes <= CLOSE_HOUR * 60; minutes += SLOT_STEP_MINUTES) {
    const hour = String(Math.floor(minutes / 60)).padStart(2, "0")
    const minute = String(minutes % 60).padStart(2, "0")
    options.push(`${hour}:${minute}`)
  }
  return options
}

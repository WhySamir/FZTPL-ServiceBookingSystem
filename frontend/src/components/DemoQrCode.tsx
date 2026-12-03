import { useMemo } from "react"

/** Module count of the fake symbol (a real version-2 QR is 25×25 too). */
const SIZE = 25
const DARK = "#0f172a"

interface Matrix {
  dark: boolean[][]
  reserved: boolean[][]
}

function buildMatrix(payload: string): boolean[][] {
  const matrix: Matrix = {
    dark: Array.from({ length: SIZE }, () => Array<boolean>(SIZE).fill(false)),
    reserved: Array.from({ length: SIZE }, () => Array<boolean>(SIZE).fill(false)),
  }

  const set = (row: number, col: number, dark: boolean) => {
    if (row < 0 || col < 0 || row >= SIZE || col >= SIZE) return
    matrix.dark[row][col] = dark
    matrix.reserved[row][col] = true
  }

  // Three 7×7 finder patterns with their one-module separators.
  const drawFinder = (top: number, left: number) => {
    for (let row = -1; row <= 7; row += 1) {
      for (let col = -1; col <= 7; col += 1) {
        const inside = row >= 0 && row <= 6 && col >= 0 && col <= 6
        const onRing = row === 0 || row === 6 || col === 0 || col === 6
        const onCore = row >= 2 && row <= 4 && col >= 2 && col <= 4
        set(top + row, left + col, inside && (onRing || onCore))
      }
    }
  }

  drawFinder(0, 0)
  drawFinder(0, SIZE - 7)
  drawFinder(SIZE - 7, 0)

  // 5×5 alignment pattern in the free bottom-right corner.
  const center = SIZE - 7
  for (let row = -2; row <= 2; row += 1) {
    for (let col = -2; col <= 2; col += 1) {
      const ring = Math.max(Math.abs(row), Math.abs(col)) === 2
      set(center + row, center + col, ring || (row === 0 && col === 0))
    }
  }

  // Timing patterns along row/column 6.
  for (let index = 8; index < SIZE - 8; index += 1) {
    set(6, index, index % 2 === 0)
    set(index, 6, index % 2 === 0)
  }

  // Deterministic pseudo-random data modules so the symbol is stable per payload.
  let seed = 2166136261
  for (let index = 0; index < payload.length; index += 1) {
    seed ^= payload.charCodeAt(index)
    seed = Math.imul(seed, 16777619)
  }
  let state = (seed >>> 0) || 1

  for (let row = 0; row < SIZE; row += 1) {
    for (let col = 0; col < SIZE; col += 1) {
      if (matrix.reserved[row][col]) continue
      state ^= state << 13
      state >>>= 0
      state ^= state >>> 17
      state ^= state << 5
      state >>>= 0
      matrix.dark[row][col] = (state & 3) !== 0
    }
  }

  return matrix.dark
}

interface DemoQrCodeProps {
  /** Text the pattern is derived from; change it to get a different symbol. */
  payload: string
  /** Rendered edge length in pixels. */
  size?: number
  className?: string
}

/**
 * A decorative stand-in for the business payment QR. It is intentionally *not*
 * a valid QR symbol: it exists so the pay/verify screens can be designed and
 * reviewed before a real merchant QR is supplied.
 */
export function DemoQrCode({ payload, size = 140, className }: DemoQrCodeProps) {
  const cells = useMemo(() => {
    const matrix = buildMatrix(payload)
    return matrix.flatMap((row, rowIndex) =>
      row.flatMap((dark, colIndex) => (dark ? [{ row: rowIndex, col: colIndex }] : [])),
    )
  }, [payload])

  return (
    <svg
      aria-label="Demo payment QR code (not scannable)"
      className={`shrink-0 rounded-xl border border-line bg-white p-2 ${className ?? ""}`}
      height={size}
      role="img"
      shapeRendering="crispEdges"
      viewBox={`-1 -1 ${SIZE + 2} ${SIZE + 2}`}
      width={size}
    >
      <rect fill="#ffffff" height={SIZE + 2} width={SIZE + 2} x={-1} y={-1} />
      {cells.map(({ row, col }) => (
        <rect fill={DARK} height={1} key={`${row}-${col}`} width={1} x={col} y={row} />
      ))}
    </svg>
  )
}

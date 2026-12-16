import type { CSSProperties } from 'react'
const paths = {
  grid: 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  scan: 'M8 3H4a1 1 0 0 0-1 1v4 M16 3h4a1 1 0 0 1 1 1v4 M3 16v4a1 1 0 0 0 1 1h4 M21 16v4a1 1 0 0 1-1 1h-4 M7 12h3l2-4 2 8 2-4h2',
  history: 'M3 12a9 9 0 1 0 3-6.7L3 8 M3 3v5h5 M12 7v5l3 2',
  layers: 'M12 3 2 8l10 5 10-5-10-5z M2 12l10 5 10-5 M2 16l10 5 10-5',
  activity: 'M2 12h5l3-8 4 16 3-8h5',
  target: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z M12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10z M12 11v2',
  bolt: 'M13 2 4 14h7l-1 8 10-13h-7l1-7z',
  bars: 'M4 20V11 M10 20V5 M16 20V8 M22 20H2',
  arrow: 'M5 12h14 M13 6l6 6-6 6',
  chevron: 'M9 18l6-6-6-6',
  check: 'M5 12l4 4L19 6',
  smile: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z M8 14c2 4 6 4 8 0 M8 9h.1 M16 9h.1',
  menu: 'M3 6h18 M3 12h18 M3 18h18',
  refresh: 'M20 7v5h-5 M4 17v-5h5 M5 9a8 8 0 0 1 14-3l1 6 M19 15a8 8 0 0 1-14 3l-1-6',
  file: 'M6 3h8l5 5v13H6z M14 3v6h5 M9 13h7 M9 17h7',
} as const
export type IconName = keyof typeof paths
export function Icon({ name, size = 20, style }: { name: IconName; size?: number; style?: CSSProperties }) {
  return <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none"
    stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" style={style}>
    <path d={paths[name]} />
  </svg>
}

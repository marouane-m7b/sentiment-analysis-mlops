export function HeroArt() {
  return <svg className="hero-art" viewBox="0 0 440 190" fill="none" aria-hidden="true" preserveAspectRatio="xMidYMid slice">
    <defs>
      <linearGradient id="wave" x1="0" y1="160" x2="430" y2="10" gradientUnits="userSpaceOnUse">
        <stop stopColor="#167d91" stopOpacity=".05" /><stop offset=".52" stopColor="#42e4d0" />
        <stop offset="1" stopColor="#80b9ff" stopOpacity=".45" />
      </linearGradient>
      <pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse">
        <circle cx="2" cy="2" r="1" fill="#8bd8df" opacity=".22" />
      </pattern>
    </defs>
    <rect width="440" height="190" fill="url(#dots)" />
    {Array.from({ length: 19 }, (_, i) => <path key={i}
      d={`M -35 ${115 + i * 3} C 40 ${135 + i * 2}, 70 ${15 + i * 4}, 142 ${43 + i * 4} S 228 ${161 + i * 2}, 294 ${81 + i * 3} S 391 ${5 + i * 4}, 478 ${31 + i * 5}`}
      stroke="url(#wave)" strokeWidth="1.35" opacity={.45 + i * .025} />)}
    <circle cx="292" cy="108" r="4" fill="#62efcf" />
    <circle cx="292" cy="108" r="9" stroke="#62efcf" opacity=".45" />
  </svg>
}

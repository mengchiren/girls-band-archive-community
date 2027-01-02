<script>
let markUid = 0
</script>

<script setup>
const gradId = `gba-pick-bg-${++markUid}`
const sheenId = `gba-pick-sheen-${markUid}`
</script>

<template>
  <svg viewBox="0 0 48 48" width="42" height="42" aria-hidden="true" class="record-mark">
    <defs>
      <linearGradient :id="gradId" x1="12" y1="3" x2="36" y2="45" gradientUnits="userSpaceOnUse">
        <stop offset="0%" stop-color="#28324a"/>
        <stop offset="52%" stop-color="#151b2b"/>
        <stop offset="100%" stop-color="#0c101b"/>
      </linearGradient>
      <linearGradient :id="sheenId" x1="8" y1="5" x2="38" y2="34" gradientUnits="userSpaceOnUse">
        <stop offset="0%" stop-color="#ffffff" stop-opacity=".28"/>
        <stop offset="42%" stop-color="#ffffff" stop-opacity="0"/>
        <stop offset="100%" stop-color="#ffffff" stop-opacity=".1"/>
      </linearGradient>
    </defs>

    <!-- Rounded guitar pick outer silhouette -->
    <path
      class="mark-body"
      d="M24 3 C34.8 3 42.6 9.3 42.6 18.7 C42.6 29.8 31.8 42.1 24 45 C16.2 42.1 5.4 29.8 5.4 18.7 C5.4 9.3 13.2 3 24 3 Z"
      :fill="`url(#${gradId})`"
    />
    <path
      class="mark-rim"
      d="M24 3 C34.8 3 42.6 9.3 42.6 18.7 C42.6 29.8 31.8 42.1 24 45 C16.2 42.1 5.4 29.8 5.4 18.7 C5.4 9.3 13.2 3 24 3 Z"
      fill="none"
      stroke="rgba(255,255,255,.16)"
      stroke-width="1"
    />
    <!-- Inner subtle gloss bevel -->
    <path
      d="M24 5.2 C33.2 5.2 40.3 10.7 40.3 18.8 C40.3 28.4 30.8 39.4 24 42.3 C17.2 39.4 7.7 28.4 7.7 18.8 C7.7 10.7 14.8 5.2 24 5.2 Z"
      fill="none"
      :stroke="`url(#${sheenId})`"
      stroke-width="1"
    />

    <!-- Vinyl groove highlights centered at (24, 20.5) -->
    <g fill="none" stroke="rgba(255,255,255,.26)" stroke-width="0.9" stroke-linecap="round">
      <path d="M9.7 18.4 A14.5 14.5 0 0 1 20.8 6.4"/>
      <path d="M11.8 18.2 A12.4 12.4 0 0 1 20.2 8.7"/>
      <path d="M38.3 22.6 A14.5 14.5 0 0 1 27.2 34.6"/>
      <path d="M36.2 22.8 A12.4 12.4 0 0 1 27.8 32.3"/>
    </g>

    <!-- Five-band spectrum vinyl ring (K-ON / MyGO / Ave / GBC / BTR) -->
    <g class="mark-prism" fill="none" stroke-width="2.5" stroke-linecap="round">
      <path d="M25.98 10.29 A10.4 10.4 0 0 1 33.10 15.46" stroke="#f0a32e"/>
      <path d="M34.32 19.23 A10.4 10.4 0 0 1 31.61 27.59" stroke="#4da8eb"/>
      <path d="M28.40 29.93 A10.4 10.4 0 0 1 19.60 29.93" stroke="#b859a8"/>
      <path d="M16.39 27.59 A10.4 10.4 0 0 1 13.68 19.23" stroke="#eb3446"/>
      <path d="M14.90 15.46 A10.4 10.4 0 0 1 22.02 10.29" stroke="#f46ab1"/>
    </g>

    <!-- Center record label & crisp 4-point stage star -->
    <circle cx="24" cy="20.5" r="7.1" fill="#0d121d" stroke="rgba(255,255,255,.16)" stroke-width="0.7"/>
    <g class="mark-star">
      <path d="M24 14.3 L25.55 18.95 L30.2 20.5 L25.55 22.05 L24 26.7 L22.45 22.05 L17.8 20.5 L22.45 18.95 Z" fill="#ffffff"/>
      <circle cx="24" cy="20.5" r="1.45" fill="#ffe599"/>
    </g>

    <!-- Accent sparkle & pick tip gleam -->
    <path class="mark-spark" d="M35.2 8.2 L35.85 10.15 L37.8 10.8 L35.85 11.45 L35.2 13.4 L34.55 11.45 L32.6 10.8 L34.55 10.15 Z" fill="#ffd97d"/>
    <path d="M20.6 39.2 L24 41.8 L27.4 39.2" fill="none" stroke="rgba(255,255,255,.42)" stroke-width="1" stroke-linecap="round" stroke-linejoin="round"/>
  </svg>
</template>

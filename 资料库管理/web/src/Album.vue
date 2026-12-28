<script setup>
defineProps({art:String,position:Number})
const titles = {haruhikage:'HARUHIKAGE',keion:'AFTER SCHOOL',gbc:'GIRLS BAND CRY',btr:'BOCCHI THE ROCK!'}
</script>
<template>
<svg viewBox="0 0 560 330" class="album" aria-hidden="true">
  <defs>
    <linearGradient id="sheen" x1=".25" y1="0" x2=".68" y2=".99">
      <stop stop-color="#323646"/><stop offset=".35" stop-color="#090b1a"/><stop offset=".54" stop-color="#242835"/><stop offset=".59" stop-color="#101322"/><stop offset=".95" stop-color="#0e121d"/>
    </linearGradient>
    <linearGradient id="jacket" x1="0" y1="0" x2=".68" y2=".99">
      <stop stop-color="var(--dark)"/><stop offset="1" stop-color="var(--cover)"/>
    </linearGradient>
    <pattern id="dots" width="4" height="4" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".78" fill="#fff" opacity=".44"/></pattern>
    <pattern id="rain" width="17" height="59" patternUnits="userSpaceOnUse" patternTransform="rotate(21)">
      <path stroke="#c3ecff" stroke-width=".7" d="M4 2v25 M13 21v38 M8 10v7"/>
    </pattern>
    <path id="star" d="M0-22C2-4 4-2 17 0 4 2 2 4 0 22-2 4-4 2-17 0-4-2-2-4 0-22"/>
    <path id="building" d="M0 0H16V-4H28V-35H37V-52H59V-20H67V-6H79V-48H88V-57H120V-25H139V-46H155V-77H181V-51H191V-39H207V-31H216V-43H239V-64H268V-34H276V90H0Z"/>
    <clipPath id="sleeve"><rect width="268" height="268"/></clipPath>
  </defs>
  <circle cx="315" cy="170" r="220" stroke="var(--cover)" stroke-width=".7" fill="none" opacity=".42"/>
  <circle cx="315" cy="170" r="231" stroke="var(--cover)" stroke-width="1.2" stroke-dasharray="1 5" fill="none" opacity=".5"/>
  <g transform="translate(360 171)" class="vinyl">
    <circle r="147" fill="url(#sheen)" stroke="#111427" stroke-width="2"/>
    <circle v-for="n in 34" :key="n" :r="54+n*2.63" fill="none" stroke="#8493bb" :stroke-width="n%9===0?1.5:.58" :opacity="n%9===0?.54:.36"/>
    <path d="M0 0L-42-140A147 147 0 0 1 42-140Z M0 0L-42 140A147 147 0 0 1 42 140Z" opacity=".15" fill="white" transform="rotate(34)"/>
    <circle r="48" fill="var(--label)"/><circle r="42" fill="none" stroke="#161828" stroke-width=".8"/>
    <circle r="8" fill="none" stroke="#161828" stroke-width=".8"/><circle r="4" fill="#171a2c"/>
    <text x="27" y="6" text-anchor="middle" fill="var(--dark)" font-size="18" font-family="serif" font-weight="bold">A</text>
    <path stroke="#11172e" stroke-width="1" d="M-20-15h40m-32-3h24m-33 38h42m-39 3h36"/>
  </g>
  <g class="sleeve" transform="translate(51 53) rotate(-9)">
    <rect width="268" height="268" x="-4" y="3" fill="#111d3a"/>
    <g clip-path="url(#sleeve)">
      <rect width="268" height="268" fill="url(#jacket)"/>
      <circle cx="179" cy="129" r="104" fill="var(--label)" />
      <circle cx="179" cy="129" r="102" fill="url(#dots)"/>
      <template v-if="art==='haruhikage'">
        <path d="M0 181Q110 184 268 59V210H0Z" fill="var(--cover)" opacity=".5"/>
        <use href="#building" transform="translate(-4 205)" fill="var(--cover)"/>
        <use href="#building" transform="translate(278 226) scale(-1 1)" fill="var(--dark)"/>
        <path stroke="#eefaff" stroke-width="1.6" stroke-dasharray="3 4" d="M52 191h54m-82 22h120m40-33h59m-90-18h24M0 187h46m52-18h20m48-33h11"/>
        <path d="M0 125Q180 178 260 48 M0 101Q174 163 260 29 M0 127Q180 196 260 48" stroke="#121c58" stroke-width="1.6" fill="none"/>
        <path stroke="#101a54" stroke-width="6" d="M245 20v231M227 54h45M115 118v122"/>
        <rect width="268" height="268" fill="url(#rain)" opacity=".5"/>
      </template>
      <template v-else-if="art==='keion'">
        <g transform="translate(38 100) rotate(-3)">
          <ellipse cx="104" cy="127" rx="120" ry="15" fill="var(--dark)"/>
          <ellipse cx="105" cy="120" rx="110" ry="12" fill="#fff8ec"/>
          <ellipse cx="181" cy="53" rx="31" ry="26" fill="none" stroke="#fff8ec" stroke-width="12"/>
          <path d="M12 24Q12 122 75 120H120Q187 119 185 24Z" fill="#fff8ec"/>
          <ellipse cx="98" cy="24" rx="87" ry="13" fill="var(--cover)" stroke="#fff8ec" stroke-width="5"/>
          <path stroke="var(--cover)" stroke-width="4" fill="none" d="M17 49Q118 73 181 49M21 62Q118 86 177 62"/>
          <path transform="translate(63 0)" d="M0 0q20-18 0-35t0-37M28-2q20-18 0-35t0-31" fill="none" stroke="#fff8ec" stroke-width="4"/>
        </g>
      </template>
      <template v-else-if="art==='gbc'">
        <use href="#building" transform="translate(-4 216)" fill="var(--cover)"/>
        <use href="#building" transform="translate(278 244) scale(-1 1)" fill="var(--dark)"/>
        <path d="M-20 65Q47 135 89 66Q160 173 226 35Q258 67 290 65M0 186L268 139" stroke="var(--dark)" stroke-width="3.5" fill="none"/>
        <path d="M89 58v150m137-187v200m-224-40L268 133" stroke="var(--dark)" stroke-width="7"/>
        <path d="M0 205Q160 173 278 155" fill="none" stroke="#fffbe0" stroke-width="3.5" stroke-dasharray="22 6"/>
      </template>
      <template v-else>
        <path d="M0 196 268 154V268H0Z" fill="var(--dark)"/>
        <g transform="translate(81 144) rotate(-30)" stroke="var(--dark)" stroke-linejoin="round">
          <path d="M36-6C21-16 10-6 12 8c2 16-18 10-23 28-6 23 17 43 45 43 25 0 48-18 45-36-2-11-13-13-24-9-10 4-12-4-8-14 5-11 0-20-11-26Z" fill="var(--cover)" stroke-width="3"/>
          <path d="M31 29V-62l-6-9 9-19h13l4 17-8 12v90Z" fill="#fce9f1" stroke-width="3"/>
          <path d="M20 41h34m-34 13h34M34-71V54m5-125V54" fill="none" stroke="#fce9f1" stroke-width="2"/>
          <path d="M31-50h12m-12 13h12m-12 13h12m-12 13h12m-12 13h12" fill="none" stroke-width="1.4"/>
        </g>
        <path d="M10 182h31l8-10 9 20 9-10h22m81-3h21l8-15 7 24 9-8h43" fill="none" stroke="#fce9f1" stroke-width="2"/>
      </template>
      <rect width="268" height="268" fill="url(#dots)" opacity=".2"/>
      <path d="M0 0H268V268H0Z" fill="none" stroke="white" opacity=".46" stroke-width="2"/>
      <text v-if="position" x="17" y="29" fill="#fff" letter-spacing=".8" font-size="10" font-weight="700" font-family="Arial,sans-serif">SIDE A 　 / 　 0{{position}}</text>
      <text x="16" y="247" fill="#fff" font-family="Arial,sans-serif" font-weight="900" font-style="italic" font-size="18">{{titles[art]}}</text>
      <g fill="#fff"><use href="#star" x="71" y="84"/><use href="#star" transform="translate(47 64) scale(.45)"/></g>
      <g transform="translate(218 225)"><path v-for="n in 11" :key="n" :d="'M'+(n*3)+' 0v22'" stroke="#fff" :stroke-width="n%3+0.66"/></g>
    </g>
  </g>
  <g fill="var(--cover)">
    <use href="#star" x="42" y="224"/>
    <use href="#star" transform="translate(79 27) scale(.5)"/>
    <use href="#star" transform="translate(477 42) scale(.62)"/>
    <use href="#star" transform="translate(501 260) scale(1.45)"/>
  </g>
</svg>
</template>

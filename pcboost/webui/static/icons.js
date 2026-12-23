/* PC Boost 1.0 — animated SVG icon set (hand-built, stroke based, animated in app.css) */
const ICONS = {
  dash: `<path d="M4.4 17a8.2 8.2 0 1 1 15.2 0"/><path class="tick" d="M12 4.4v1.6M5.6 8l1.2 1M18.4 8l-1.2 1M3.6 13h1.6M18.8 13h1.6" opacity=".55"/><path class="needle" d="M12 15l4.2-5.6"/><circle cx="12" cy="15" r="1.6" fill="currentColor" stroke="none"/>`,
  modes: `<g class="rk"><path d="M12 2.8c3.2 2.2 4.6 5.8 4 9.4l-2.2 2.2h-3.6L8 12.2c-.6-3.6.8-7.2 4-9.4z"/><circle cx="12" cy="9" r="1.7"/><path d="M8.2 13.6 5.4 17l3.2-.6M15.8 13.6l2.8 3.4-3.2-.6"/></g><path class="flame" d="M10.6 17.6c.2 1.5.8 2.7 1.4 3.6.6-.9 1.2-2.1 1.4-3.6"/>`,
  tweaks: `<path d="M6 3.5v17M12 3.5v17M18 3.5v17" opacity=".3"/><circle class="k1" cx="6" cy="9" r="2.3"/><circle class="k2" cx="12" cy="15.5" r="2.3"/><circle class="k3" cx="18" cy="8" r="2.3"/>`,
  hardware: `<rect x="7" y="7" width="10" height="10" rx="2.2"/><rect class="die" x="10" y="10" width="4" height="4" rx="1" fill="currentColor" stroke="none"/><path class="pins" d="M9.5 3v4M14.5 3v4M9.5 17v4M14.5 17v4M3 9.5h4M3 14.5h4M17 9.5h4M17 14.5h4"/>`,
  focus: `<circle cx="12" cy="12" r="8"/><circle class="in" cx="12" cy="12" r="3.4"/><path class="cross" d="M12 1.8v4.4M12 17.8v4.4M1.8 12h4.4M17.8 12h4.4"/>`,
  process: `<path class="ecg" d="M2.5 12.5h4.2l2.3-7 4 13.5 2.4-6.5h6"/>`,
  startup: `<path class="pl" d="M12 3v8.2"/><path class="ring" d="M6.2 6.9a8.2 8.2 0 1 0 11.6 0"/>`,
  clean: `<path class="sp1" d="M11 3.2l1.7 4.6 4.6 1.7-4.6 1.7L11 15.8 9.3 11.2 4.7 9.5l4.6-1.7z"/><path class="sp2" d="M18.6 14.4l.9 2.3 2.3.9-2.3.9-.9 2.3-.9-2.3-2.3-.9 2.3-.9z"/><path class="sp3" d="M5.2 16.4l.6 1.5 1.5.6-1.5.6-.6 1.5-.6-1.5-1.5-.6 1.5-.6z"/>`,
  storage: `<ellipse class="top" cx="12" cy="6.2" rx="8" ry="3"/><path d="M4 6.2v5.6c0 1.7 3.6 3 8 3s8-1.3 8-3V6.2"/><path d="M4 11.8v5.6c0 1.7 3.6 3 8 3s8-1.3 8-3v-5.6"/><circle class="led" cx="17" cy="17.6" r=".9" fill="currentColor" stroke="none"/>`,
  network: `<circle cx="12" cy="12" r="9"/><ellipse class="mer" cx="12" cy="12" rx="4.2" ry="9"/><path d="M3.2 12h17.6M5 7.6h14M5 16.4h14" opacity=".5"/>`,
  apps: `<rect class="a1" x="4" y="4" width="7" height="7" rx="2"/><rect class="a2" x="13" y="4" width="7" height="7" rx="2"/><rect class="a3" x="4" y="13" width="7" height="7" rx="2"/><rect class="a4" x="13" y="13" width="7" height="7" rx="2"/>`,
  health: `<path class="heart" d="M12 20.2S4.6 15.8 4.6 10a4 4 0 0 1 7.4-2.1A4 4 0 0 1 19.4 10c0 5.8-7.4 10.2-7.4 10.2z"/><path class="ecg2" d="M2.6 12.2h4.2l1.6-3.2 3 6 2-4h8"/>`,
  backup: `<path class="ccw" d="M4.2 12a7.8 7.8 0 1 0 2.4-5.6"/><path d="M4 3.8v4.4h4.4"/><path class="hand" d="M12 7.6V12l3 1.8"/>`,
  settings: `<g class="gear"><circle cx="12" cy="12" r="8.5" stroke-width="3.2" stroke-dasharray="2.55 2.55" opacity=".9"/><circle cx="12" cy="12" r="6.1"/></g><circle cx="12" cy="12" r="2.4"/>`,
  bolt: `<path class="bolt" d="M13.4 2.8 5.2 13.4h5.6l-1 7.8 8.2-10.8h-5.6z"/>`,
  check: `<path class="draw" d="M4.5 12.8l4.7 4.7L19.5 7"/>`,
  x: `<path d="M6 6l12 12M18 6 6 18"/>`,
  warn: `<path d="M12 3.6 21.4 20H2.6z"/><path d="M12 10v4.6"/><circle cx="12" cy="17.4" r=".8" fill="currentColor" stroke="none"/>`,
  refresh: `<path class="spin" d="M20 11.6A8 8 0 1 0 18.3 17"/><path d="M20.4 4.6v7h-7"/>`,
  search: `<circle cx="10.5" cy="10.5" r="6.2"/><path d="M15.2 15.2 20.6 20.6"/>`,
  play: `<path d="M7 4.6v14.8L19.4 12z" fill="currentColor" fill-opacity=".15"/>`,
  undo: `<path d="M9 14 4 9l5-5"/><path d="M4 9h10.4a5.6 5.6 0 0 1 0 11.2H10"/>`,
  shield: `<path class="sh" d="M12 2.8 4.4 5.8v5.6c0 4.6 3.1 8.2 7.6 9.8 4.5-1.6 7.6-5.2 7.6-9.8V5.8z"/><path class="draw" d="M8.6 12.2l2.5 2.6 4.4-5"/>`,
  trash: `<path d="M4.4 6.8h15.2M9.6 6.8V4.4h4.8v2.4M6.4 6.8l.9 13h9.4l.9-13M10 10.6v6.2M14 10.6v6.2"/>`,
  folder: `<path d="M3.2 6.6a2 2 0 0 1 2-2h4l2 2.4h7.6a2 2 0 0 1 2 2v8.6a2 2 0 0 1-2 2H5.2a2 2 0 0 1-2-2z"/>`,
  flame: `<path class="fl" d="M12 21c-3.9 0-6.6-2.7-6.6-6.3 0-3.2 2.2-5 3.7-7 .5 1.6 1.4 2.4 2.3 2.8-.3-2.9.8-5.6 3.4-7.6.3 3 3.8 5.2 3.8 10 0 3.6-2.7 8.1-6.6 8.1z"/>`,
  gamepad: `<path d="M7 7.6h10a4.6 4.6 0 0 1 4.4 5.6l-.8 3.6a2.4 2.4 0 0 1-4 1.2L14.4 16H9.6l-2.2 2a2.4 2.4 0 0 1-4-1.2l-.8-3.6A4.6 4.6 0 0 1 7 7.6z"/><path d="M8 10.8v3M6.5 12.3h3"/><circle class="b1" cx="15.4" cy="11.6" r=".9" fill="currentColor" stroke="none"/><circle class="b2" cx="17.6" cy="13.4" r=".9" fill="currentColor" stroke="none"/>`,
  transfer: `<path class="ar1" d="M4 8h14M14 4l4 4-4 4"/><path class="ar2" d="M20 16H6M10 12l-4 4 4 4"/>`,
  gauge: `<path d="M4.4 17a8.2 8.2 0 1 1 15.2 0"/><path class="needle" d="M12 15l4.2-5.6"/><circle cx="12" cy="15" r="1.6" fill="currentColor" stroke="none"/>`,
  ram: `<rect x="2.6" y="7.4" width="18.8" height="8.2" rx="1.6"/><rect class="d1" x="5.2" y="9.6" width="3" height="3.6" rx=".6" fill="currentColor" stroke="none"/><rect class="d2" x="10.5" y="9.6" width="3" height="3.6" rx=".6" fill="currentColor" stroke="none"/><rect class="d3" x="15.8" y="9.6" width="3" height="3.6" rx=".6" fill="currentColor" stroke="none"/><path d="M6 15.6v2.6M9 15.6v2.6M12 15.6v2.6M15 15.6v2.6M18 15.6v2.6"/>`,
  gpu: `<rect x="2.6" y="6.4" width="18.8" height="10.6" rx="2"/><g class="fan"><circle cx="9" cy="11.7" r="3.6"/><path d="M9 8.1c1.6 1 1.6 2.4 0 3.6-1.6-1.2-1.6-2.6 0-3.6zM12.6 11.7c-1 1.6-2.4 1.6-3.6 0 1.2-1.6 2.6-1.6 3.6 0zM9 15.3c-1.6-1-1.6-2.4 0-3.6 1.6 1.2 1.6 2.6 0 3.6zM5.4 11.7c1-1.6 2.4-1.6 3.6 0-1.2 1.6-2.6 1.6-3.6 0z" stroke-width="1.2"/></g><path d="M15 9.4h4M15 12h4M15 14.6h2.6"/><path d="M5 17v2.2M8 17v2.2" opacity=".6"/>`,
  fan: `<g class="fan"><circle cx="12" cy="12" r="2"/><path d="M12 10c-1-3.6-.4-6 1.8-7 1.4 2.6.8 5-1.8 7zM14 12c3.6-1 6-.4 7 1.8-2.6 1.4-5 .8-7-1.8zM12 14c1 3.6.4 6-1.8 7-1.4-2.6-.8-5 1.8-7zM10 12c-3.6 1-6 .4-7-1.8 2.6-1.4 5-.8 7 1.8z"/></g>`,
  thermo: `<path d="M10 14.4V5a2 2 0 0 1 4 0v9.4a4 4 0 1 1-4 0z"/><path class="mercury" d="M12 8v8" stroke-width="2"/>`,
  download: `<path class="ar" d="M12 4v11M7.4 10.8 12 15.4l4.6-4.6"/><path d="M4.4 19.6h15.2"/>`,
  upload: `<path class="ar" d="M12 15.4V4.4M7.4 9 12 4.4 16.6 9"/><path d="M4.4 19.6h15.2"/>`,
  sun: `<circle cx="12" cy="12" r="4.2"/><g class="rays"><path d="M12 2.6v2.4M12 19v2.4M2.6 12H5M19 12h2.4M5.4 5.4l1.7 1.7M16.9 16.9l1.7 1.7M18.6 5.4l-1.7 1.7M7.1 16.9l-1.7 1.7"/></g>`,
  moon: `<path class="mn" d="M20.2 14.6A8.4 8.4 0 0 1 9.4 3.8a8.4 8.4 0 1 0 10.8 10.8z"/>`,
  lang: `<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.8 2.6 4.2 5.6 4.2 9s-1.4 6.4-4.2 9c-2.8-2.6-4.2-5.6-4.2-9S9.2 5.6 12 3z"/>`,
  insta: `<rect x="3.4" y="3.4" width="17.2" height="17.2" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17" cy="7" r="1" fill="currentColor" stroke="none"/>`,
  lock: `<rect x="5" y="10.6" width="14" height="10" rx="2.4"/><path d="M8 10.6V7.8a4 4 0 0 1 8 0v2.8"/>`,
  arrow: `<path d="M5 12h14M13 6l6 6-6 6"/>`,
  list: `<path d="M8 6.5h12M8 12h12M8 17.5h12"/><circle cx="4.2" cy="6.5" r=".9" fill="currentColor" stroke="none"/><circle cx="4.2" cy="12" r=".9" fill="currentColor" stroke="none"/><circle cx="4.2" cy="17.5" r=".9" fill="currentColor" stroke="none"/>`,
  eye: `<path d="M2.4 12S6 5.6 12 5.6 21.6 12 21.6 12 18 18.4 12 18.4 2.4 12 2.4 12z"/><circle cx="12" cy="12" r="2.8"/>`,
  copy: `<rect x="8.6" y="8.6" width="11.8" height="11.8" rx="2.4"/><path d="M15.4 8.6V5.8a2.2 2.2 0 0 0-2.2-2.2H5.8a2.2 2.2 0 0 0-2.2 2.2v7.4a2.2 2.2 0 0 0 2.2 2.2h2.8"/>`,
  wifi: `<path class="w3" d="M2.8 9.4a13.4 13.4 0 0 1 18.4 0"/><path class="w2" d="M5.8 12.7a9.2 9.2 0 0 1 12.4 0"/><path class="w1" d="M8.8 16a5 5 0 0 1 6.4 0"/><circle cx="12" cy="19" r="1" fill="currentColor" stroke="none"/>`,
  wrench: `<path d="M14.6 6.2a4.2 4.2 0 0 0 5 5.2l-9.4 9.4a2.2 2.2 0 0 1-3.1-3.1l9.4-9.4a4.2 4.2 0 0 0-1.9-2.1z"/>`,
  star: `<path d="M12 3.4l2.5 5.3 5.8.8-4.2 4.1 1 5.8L12 16.6 6.9 19.4l1-5.8L3.7 9.5l5.8-.8z"/>`,
  user: `<circle cx="12" cy="8" r="3.8"/><path d="M4.4 20c.8-3.8 3.8-5.6 7.6-5.6s6.8 1.8 7.6 5.6"/>`,
  external: `<path d="M13.6 4h6.4v6.4M20 4l-9 9M18 14v4.4a1.6 1.6 0 0 1-1.6 1.6H5.6A1.6 1.6 0 0 1 4 18.4V7.6A1.6 1.6 0 0 1 5.6 6H10"/>`,
  rocket2: `<path d="M5 19c.6-2.6 2-4 4.6-4.6M14 4.4c3.4-.4 5.2 1.4 5.6 5.6-2 3.6-5 6-9.4 7.4L6.6 13.8C8 9.4 10.4 6.4 14 4.4z"/><circle cx="14.6" cy="9.4" r="1.6"/>`,
};

function ic(name, cls = '') {
  const body = ICONS[name] || ICONS.bolt;
  return `<svg class="ic ic-${name} ${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`;
}

/* Brand mark: hexagon core + lightning + orbiting electron */
function logoSVG(size = 44) {
  return `<svg class="logo" width="${size}" height="${size}" viewBox="0 0 64 64" fill="none" aria-hidden="true">
    <defs><linearGradient id="lg1" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="var(--ac)"/><stop offset="1" stop-color="var(--ac2)"/></linearGradient></defs>
    <path class="hex" d="M32 4l24 14v28L32 60 8 46V18z" stroke="url(#lg1)" stroke-width="2.2" stroke-linejoin="round"/>
    <path class="hex2" d="M32 12l17 10v20L32 52 15 42V22z" stroke="url(#lg1)" stroke-width="1" opacity=".45" stroke-linejoin="round"/>
    <path class="zap" d="M35 15 21.5 34h9l-2 15L43 29.5h-9z" fill="url(#lg1)"/>
    <g class="orbit"><circle cx="32" cy="4" r="2.6" fill="var(--ac)"/></g>
  </svg>`;
}

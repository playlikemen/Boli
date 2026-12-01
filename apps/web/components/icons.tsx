// One stroke family: 24px grid, 1.6 stroke, round caps.
type P = { className?: string };
const base = {
  width: 18, height: 18, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor",
  strokeWidth: 1.6, strokeLinecap: "round" as const, strokeLinejoin: "round" as const, "aria-hidden": true,
};

export const IconPlay = (p: P) => <svg {...base} {...p}><path d="M7 5v14l12-7z" /></svg>;
export const IconStop = (p: P) => <svg {...base} {...p}><rect x="6" y="6" width="12" height="12" rx="1.5" /></svg>;
export const IconKey = (p: P) => <svg {...base} {...p}><circle cx="8" cy="15" r="4" /><path d="m11 12 8-8m-3 3 2 2m-4 0 2 2" /></svg>;
export const IconGrid = (p: P) => <svg {...base} {...p}><path d="M4 20V10m6 10V4m6 16v-7m4 7H3" /></svg>;
export const IconWave = (p: P) => <svg {...base} {...p}><path d="M3 12h2m3-5v10m4-13v16m4-11v6m4-3h1" /></svg>;
export const IconMic = (p: P) => <svg {...base} {...p}><rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5 11a7 7 0 0 0 14 0M12 18v3" /></svg>;
export const IconDoc = (p: P) => <svg {...base} {...p}><path d="M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6" /></svg>;
export const IconOut = (p: P) => <svg {...base} {...p}><path d="M14 4h5v16h-5M10 8l-4 4 4 4M6 12h10" /></svg>;
export const IconCopy = (p: P) => <svg {...base} {...p}><rect x="8" y="8" width="12" height="12" rx="2" /><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3" /></svg>;
export const IconDownload = (p: P) => <svg {...base} {...p}><path d="M12 4v11m-5-5 5 5 5-5M5 20h14" /></svg>;
export const IconUpload = (p: P) => <svg {...base} {...p}><path d="M12 20V9m-5 5 5-5 5 5M5 4h14" /></svg>;
export const IconArrow = (p: P) => <svg {...base} {...p}><path d="M5 12h14m-5-5 5 5-5 5" /></svg>;
export const IconGithub = (p: P) => (
  <svg {...base} {...p}><path d="M9 19c-4 1.5-4-2-6-2.5m12 5v-3.5c0-1 .1-1.4-.5-2 2.8-.3 5.5-1.4 5.5-6a4.6 4.6 0 0 0-1.3-3.2 4.2 4.2 0 0 0-.1-3.2s-1.1-.3-3.5 1.3a12 12 0 0 0-6.2 0C6.5 3.3 5.4 3.6 5.4 3.6a4.2 4.2 0 0 0-.1 3.2A4.6 4.6 0 0 0 4 10c0 4.6 2.7 5.7 5.5 6-.6.6-.6 1.2-.5 2V21" /></svg>
);

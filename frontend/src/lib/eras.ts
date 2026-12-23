/** Construction-era colour scale shared by the map and the animation export. */

export const UNKNOWN_COLOR = "#d8d1c4";

export const ERAS = [
  { before: 1500, color: "#541b34", name: "Medieval", range: "Before 1500" },
  { before: 1850, color: "#8f2540", name: "Early town", range: "1500–1849" },
  { before: 1900, color: "#c4512d", name: "Trade town", range: "1850–1899" },
  { before: 1930, color: "#e38b35", name: "Harbour industry", range: "1900–1929" },
  { before: 1960, color: "#d3b64b", name: "Modern civic", range: "1930–1959" },
  { before: 1990, color: "#5f9f78", name: "Late 20th century", range: "1960–1989" },
  { before: Infinity, color: "#277c88", name: "Recent layer", range: "1990+" }
] as const;

export type Era = (typeof ERAS)[number];

export function eraFor(year: number): Era {
  return ERAS.find((era) => year < era.before) ?? ERAS[ERAS.length - 1];
}

export function colorFor(year: number | null) {
  return year === null ? UNKNOWN_COLOR : eraFor(year).color;
}

export function eraLabel(year: number | null) {
  return year === null ? "Unknown year" : eraFor(year).name;
}

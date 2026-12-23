import type { BbrFeature } from "$lib/types";

export type ActivityBin = { decade: number; count: number };

const MIN_PLAUSIBLE_YEAR = 1200;
const MAX_PLAUSIBLE_YEAR = 2030;

/** Counts dated buildings per decade, including empty decades in between. */
export function buildActivityBins(features: BbrFeature[]): ActivityBin[] {
  const years = features
    .map((feature) => feature.properties.year)
    .filter((year): year is number => year !== null && year >= MIN_PLAUSIBLE_YEAR && year <= MAX_PLAUSIBLE_YEAR);
  if (years.length === 0) return [];

  const start = Math.floor(Math.min(...years) / 10) * 10;
  const end = Math.ceil(Math.max(...years) / 10) * 10;
  const counts = new Map<number, number>();
  for (let decade = start; decade <= end; decade += 10) counts.set(decade, 0);
  for (const year of years) {
    const decade = Math.floor(year / 10) * 10;
    counts.set(decade, (counts.get(decade) ?? 0) + 1);
  }
  return [...counts.entries()].map(([decade, count]) => ({ decade, count }));
}

export function busiestBin(bins: ActivityBin[]): ActivityBin | null {
  if (bins.length === 0) return null;
  return bins.reduce((best, bin) => (bin.count > best.count ? bin : best), bins[0]);
}

/** The `limit` busiest non-empty decades, in chronological order. */
export function topBins(bins: ActivityBin[], limit: number): ActivityBin[] {
  return bins
    .filter((bin) => bin.count > 0)
    .sort((a, b) => b.count - a.count)
    .slice(0, limit)
    .sort((a, b) => a.decade - b.decade);
}

/** Share of `part` in `total` as a percentage with one decimal. */
export function percentage(part: number, total: number) {
  return total > 0 ? Math.round((part / total) * 1000) / 10 : 0;
}

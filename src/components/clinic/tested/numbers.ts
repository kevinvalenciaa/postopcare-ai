const US_NUMBER = new Intl.NumberFormat('en-US');

export function inWords(count: number, one: string, more = `${one}s`): string {
  return `${US_NUMBER.format(count)} ${count === 1 ? one : more}`;
}

export function outOf(part: number, all: number): string {
  return `${US_NUMBER.format(part)} of ${US_NUMBER.format(all)}`;
}

export function withPercent(part: number, all: number): string {
  return `${outOf(part, all)} (${Math.round((100 * part) / all)}%)`;
}

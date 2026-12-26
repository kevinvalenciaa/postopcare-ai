import { CoveredSurgery } from '@/types/clinicGuide';

/** The surgery that a clinic's own name means. The API compares names the same way. */
export function coveredSurgery(
  surgeries: CoveredSurgery[],
  typedName: string
): CoveredSurgery | undefined {
  const wanted = plain(typedName);
  return surgeries.find(({ name, otherNames }) =>
    [name, ...otherNames].map(plain).includes(wanted)
  );
}

/** Without capitals, extra spaces and hyphens. */
function plain(name: string): string {
  const words = name.toLowerCase().split(/[\s-]+/);
  return words.filter(Boolean).join(' ');
}

import { CoveredSurgery } from '@/types/clinicGuide';

// The API reads a name in the same way. See Packet.is_for in ingestion/source_importer.py.
const IN_BRACKETS = /[([]([^()[\]]*)[)\]]/g;
const SIDE = /\b(?:left|right|both|bilateral)(?: sided?)?\b/g;

/** The surgery that a clinic's own name means, such as "Right total knee replacement (TKR)". */
export function coveredSurgery(
  surgeries: CoveredSurgery[],
  typedName: string
): CoveredSurgery | undefined {
  const parts = partsWithoutSide(typedName);
  if (parts.length === 0) return undefined;
  return surgeries.find(({ name, otherNames }) => {
    const ours = [name, ...otherNames].map(plain);
    // "Both knee replacements" has an "s".
    return parts.every((part) => ours.some((our) => part === our || part === `${our}s`));
  });
}

/** "Right total knee replacement (TKR)" as "total knee replacement" and "tkr". */
function partsWithoutSide(name: string): string[] {
  const inBrackets = [...name.matchAll(IN_BRACKETS)].map(([, inside]) => inside);
  return [name.replace(IN_BRACKETS, ' '), ...inBrackets]
    .map((part) => plain(plain(part).replace(SIDE, ' ')))
    .filter(Boolean);
}

/** Without capitals, commas, hyphens and extra spaces. */
function plain(name: string): string {
  const words = name.toLowerCase().split(/[\s,-]+/);
  return words.filter(Boolean).join(' ');
}

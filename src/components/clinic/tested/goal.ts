import { TestResults } from '@/types/testResults';
import { inWords } from './numbers';

type Blind = TestResults['blind'];

/** The fewest mistakes that reach the goal. */
export function mistakesToFind({ goalPercent, mistakes }: Blind): number {
  return Math.ceil((goalPercent * mistakes) / 100);
}

export function goalVerdict(blind: Blind): string {
  const goal = `our goal of ${blind.goalPercent}%`;
  const short = mistakesToFind(blind) - blind.caught;
  return short > 0 ? `It misses ${goal} by ${inWords(short, 'mistake')}.` : `It reaches ${goal}.`;
}

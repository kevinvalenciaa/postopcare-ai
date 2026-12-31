import { GuideReview } from '@/types/clinicGuide';

interface GuidedStep {
  number: number;
  title: string;
  /** What to look at and what comes next. */
  sentence: string;
}

export const LAST_STEP = 6;

export const STEPS = {
  settle: {
    number: 1,
    title: 'Settle the problems',
    sentence: 'Pick an answer to each problem, then go on to the suggested lines.',
  },
  suggest: {
    number: 2,
    title: 'Answer the suggested lines',
    sentence: 'Add the ones you want, with one for some patients only, then approve.',
  },
  approve: {
    number: 3,
    title: 'Approve the guide',
    sentence: 'Click “Approve” at the bottom, then fit the guide to a patient.',
  },
  openFit: {
    number: 4,
    title: 'Fit it to a patient',
    sentence: 'Click “Fit to a patient” to make a copy for one person.',
  },
  fit: {
    number: 4,
    title: 'Fit it to a patient',
    sentence: 'Tap what applies, see which lines change, then hand over the copy.',
  },
  handOver: {
    number: 5,
    title: 'Hand it over',
    sentence: 'Print the copy or have its code scanned, then open the patient page.',
  },
  read: {
    number: LAST_STEP,
    title: 'Read it as the patient',
    sentence: 'Pick a surgery date to see that day’s advice, and you’ve seen every step.',
  },
} satisfies Record<string, GuidedStep>;

export type StepName = keyof typeof STEPS;

export function reviewStep(review: GuideReview): StepName {
  if (review.status === 'published') return 'openFit';
  if (review.problems.length > 0) return 'settle';
  return review.suggestions.some(({ answer }) => answer === 'unanswered') ? 'suggest' : 'approve';
}

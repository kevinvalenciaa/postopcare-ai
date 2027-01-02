import { createGuide, draftGuide } from '@/lib/clinicApi';
import { DraftOrder, NewGuide, PastedSheet, PatientDetail, Phones } from '@/types/clinicGuide';
import { PublishedPage } from '@/types/surgery';

export type SourceName = 'own-sheet' | 'published';

/** The surgery that a guide is for, with the published pages on it. */
export interface SurgeryForGuide {
  /** Null for a name that isn't on the list. */
  surgeryId: string | null;
  name: string;
  pages: PublishedPage[];
}

/** What a clinician fills in. It is kept while they change the surgery or try again. */
export interface Typed extends Phones {
  source: SourceName;
  sheet: string;
  /** Puts the clinic's own name for the surgery on the guide. */
  usesOwnName: boolean;
}

export const NOTHING_TYPED: Typed = {
  source: 'own-sheet',
  daytimePhone: '',
  afterHoursPhone: '',
  sheet: '',
  usesOwnName: false,
};

/** What was typed that isn't in `saved`, as in "You haven't saved your sheet". */
export function unsavedName(typed: Typed, saved: Typed): string | undefined {
  const isUnsaved = (name: 'sheet' | keyof Phones) =>
    typed[name] !== '' && typed[name] !== saved[name];
  if (isUnsaved('sheet')) return 'your sheet';
  const hasNewPhone = isUnsaved('daytimePhone') || isUnsaved('afterHoursPhone');
  return hasNewPhone ? 'the phone numbers' : undefined;
}

/** A sheet stays behind if the guide is made from published pages. */
export function sentWith(source: SourceName, typed: Typed): Typed {
  return source === 'own-sheet' ? typed : { ...typed, sheet: '' };
}

/** What is sent to the API. */
export type Order =
  | { source: 'own-sheet'; pasted: PastedSheet }
  | { source: 'published'; draft: DraftOrder };

export function sendOrder(order: Order, confirmed: PatientDetail[]): Promise<NewGuide> {
  return order.source === 'own-sheet'
    ? createGuide(order.pasted, confirmed)
    : draftGuide(order.draft, confirmed);
}

export function canBeDrafted({ surgeryId, pages }: SurgeryForGuide): boolean {
  return surgeryId !== null && pages.some((page) => page.isDraftedFrom);
}

interface SourceText {
  label: string;
  hint: string;
  submitLabel: string;
  failureTitle: string;
  pagesTitle: string;
  /** What the server does in its one request, and how long that usually takes. */
  progress: string;
  /** For someone who left before it failed, as in "you'll have to start again". */
  startOver: string;
}

export const SOURCE_TEXTS: Record<SourceName, SourceText> = {
  'own-sheet': {
    label: 'Our own sheet',
    hint: 'Keeps your wording. AI sorts the lines by topic and never rewords them.',
    submitLabel: 'Check this sheet',
    failureTitle: 'We couldn’t check your sheet',
    pagesTitle: 'We’ll compare your sheet with',
    progress:
      'Sorting your sheet into lines, then checking them with AI. This usually takes between 10 seconds and a good minute, depending on its length.',
    startOver: 'paste your sheet again',
  },
  published: {
    label: 'Published sources',
    hint: 'AI drafts from the pages listed here, each line with the passage it stands on.',
    submitLabel: 'Draft and check',
    failureTitle: 'We couldn’t draft this guide',
    pagesTitle: 'We’ll draft from these pages',
    progress:
      'Drafting lines from the pages, then checking them with AI. This usually takes about 20 seconds.',
    startOver: 'start again',
  },
};

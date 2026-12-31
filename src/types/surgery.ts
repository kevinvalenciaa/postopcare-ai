// What the endpoints under /api/surgeries return. See src/backend/api/surgeries.py.

export interface ListedSurgery {
  id: string;
  name: string;
  medicalNames: string[];
  otherNames: string[];
  shortForms: string[];
  specialty: string;
}

/** A guide that everyone may be shown. */
export interface FinishedGuide {
  /** In the clinic's own words. */
  operationName: string;
  patientSlug: string;
  /** True for one that ships with the app. */
  isExample: boolean;
  /** Of the review page. Only an example's may be shown, because nobody can change it there. */
  reviewId: string | null;
}

export interface FoundSurgery {
  result: 'ready' | 'can_be_drafted' | 'needs_your_sheet';
  surgery: ListedSurgery;
  /** Only if the result is `ready`. */
  guide: FinishedGuide | null;
  /** Of the pages that a guide can be drafted from. */
  publishers: string[];
}

/** A published page, before anything is made from it. */
export interface PublishedPage {
  title: string;
  publisher: string;
  /** Null for a drug label, whose address opens raw data. */
  link: string | null;
  licence: string;
  /** "2023-11" when the page gives only a month. */
  lastReviewedOn: string | null;
  fetchedOn: string;
  /** Past the date its publisher set for checking it again. */
  isOverdue: boolean;
  /** False when a sheet is only compared with it. */
  isDraftedFrom: boolean;
}

export interface SurgeryWithPages {
  surgery: ListedSurgery;
  pages: PublishedPage[];
}

export type SurgeryAnswer =
  | FoundSurgery
  /** The name could mean any of these, or an operation that isn't on the list. */
  | { result: 'ask_which'; choices: FoundSurgery[] }
  | { result: 'not_an_operation'; name: string }
  | { result: 'unknown' };

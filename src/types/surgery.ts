// What POST /api/surgeries/search returns. See src/backend/api/surgeries.py.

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
}

export interface FoundSurgery {
  result: 'ready' | 'can_be_drafted' | 'needs_your_sheet';
  surgery: ListedSurgery;
  /** Only if the result is `ready`. */
  guide: FinishedGuide | null;
  /** Of the sources a sheet for it is compared with. */
  publishers: string[];
}

export type SurgeryAnswer =
  | FoundSurgery
  /** The name could mean any of these, or an operation that isn't on the list. */
  | { result: 'ask_which'; choices: FoundSurgery[] }
  | { result: 'not_an_operation'; name: string }
  | { result: 'unknown' };

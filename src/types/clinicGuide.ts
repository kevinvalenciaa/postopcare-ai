// What the endpoints under /api/guides take and return. See src/backend/api/guides.py.

/** A surgery we have published sources for. */
export interface CoveredSurgery {
  name: string;
  /** Such as "TKR". Leaves out names that could mean another surgery. */
  otherNames: string[];
  publishers: string[];
}

export interface PasteOptions {
  /** False when the API has no OpenAI key. */
  canPaste: boolean;
  surgeries: CoveredSurgery[];
  maxSheetLength: number;
}

export type PatientDetailKind = 'label' | 'record_number' | 'email' | 'date';

/** Something in the pasted text that could identify a patient, with the words around it. */
export interface PatientDetail {
  kind: PatientDetailKind;
  text: string;
  before: string;
  after: string;
}

export interface PastedSheet {
  surgery: string;
  daytimePhone: string;
  afterHoursPhone: string;
  sheet: string;
}

export type ProblemKind =
  | 'missing'
  | 'blank'
  | 'warning_level'
  | 'contradiction'
  | 'changed_number'
  | 'dropped_dont'
  | 'medicine'
  | 'quote'
  | 'source_rights'
  | 'vague'
  | 'counts_from_today'
  | 'unstated_days'
  | 'no_source'
  | 'wrong_country';

export type Topic =
  | 'pain'
  | 'medicines'
  | 'nausea'
  | 'bleeding'
  | 'infection'
  | 'clot_signs'
  | 'food'
  | 'activity'
  | 'lifting'
  | 'showering'
  | 'wound_care'
  | 'driving'
  | 'work'
  | 'follow_up'
  | 'other';

export type ActionLevel = 'call_911' | 'call_clinic' | 'normal' | 'none';

export interface SheetLine {
  id: number;
  text: string;
  topic: Topic;
  actionLevel: ActionLevel;
  /** Days after surgery. 0 is the day of surgery, and null means no limit. */
  firstDay: number | null;
  lastDay: number | null;
  /** Its own words are more exact than any day, so no day is shown beside it. */
  isTimedInHours: boolean;
}

/** A source's exact words, with the credit its terms ask for. */
export interface Passage {
  text: string;
  title: string;
  credit: string;
  link: string | null;
  licenceNotice: string | null;
  licenceLink: string | null;
  /** Past the date its publisher set for checking it again. */
  isOverdue: boolean;
}

export interface Problem {
  /** The same after any edit that leaves the problem as it was. */
  key: string;
  kind: ProblemKind;
  message: string;
  /** What the clinician has to supply. */
  needs: { id: string; text: string }[];
  lineIds: number[];
  missing: string | null;
  passages: Passage[];
}

export interface GuideReview {
  operationName: string;
  daytimePhone: string;
  afterHoursPhone: string;
  lines: SheetLine[];
  /** Parts of the sheet that are in no line, such as titles and page numbers. */
  leftOut: string[];
  /** Riskiest first. */
  problems: Problem[];
  notes: { kind: string; message: string; lineIds: number[] }[];
}

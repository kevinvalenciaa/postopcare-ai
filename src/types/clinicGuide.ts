// What the endpoints under /api/guides take and return. See src/backend/api/guides.py and reviews.py.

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

export interface PastedSheet extends Phones {
  surgery: string;
  sheet: string;
}

export type ProblemKind =
  | 'missing'
  | 'blank'
  | 'mixed_sides'
  | 'other_number'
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

export type Option = 'drain' | 'stitches' | 'blood_thinner' | 'opioid' | 'acetaminophen';

/** What the clinician writes. The days come from the text. */
export interface WrittenLine {
  text: string;
  topic: Topic;
  /** Null when the clinician left the group alone. The words then decide. */
  actionLevel: ActionLevel | null;
}

/** Where a line goes. Its words can rule out the less urgent groups. */
export interface LineGroup {
  /** The one it gets if the clinician leaves it alone. */
  group: ActionLevel;
  choices: ActionLevel[];
}

interface GuideLine {
  text: string;
  topic: Topic;
  actionLevel: ActionLevel;
  /** Set when the line is for some patients only. */
  option: Option | null;
}

export interface SheetLine extends GuideLine {
  id: number;
  /** Days after surgery. 0 is the day of surgery, and null means no limit. */
  firstDay: number | null;
  lastDay: number | null;
  /** Its own words are more exact than any day, so no day is shown beside it. */
  isTimedInHours: boolean;
}

/** A source's exact words, with the credit its terms ask for. */
export interface Passage {
  text: string;
  /** The parts of the text about the subject, in order. All of it if it is short. */
  excerpt: string[];
  title: string;
  credit: string;
  link: string | null;
  licenceNotice: string | null;
  licenceLink: string | null;
  /** "2023-11" when the page gives only a month. */
  lastReviewedOn: string | null;
  fetchedOn: string;
  /** Past the date its publisher set for checking it again. */
  isOverdue: boolean;
}

export type Amount = 'pounds' | 'time' | 'temperature' | 'times_a_day';

export interface NumberBox {
  asksFor: Amount;
}

/** The lines a number settles. The same number goes into every box that asks for it. */
export interface FillIn {
  lines: LineToFill[];
  /** The amounts the lines give now, when they contradict each other. */
  choices: string[];
}

export interface LineToFill {
  lineId: number;
  parts: (string | NumberBox)[];
}

/** What the clinician settled without changing a line. */
export type Choice = 'not_needed' | 'both_right' | 'own_rule' | 'as_it_is' | 'skipped';

export interface Problem {
  /** The same after any edit that leaves the problem as it was. */
  key: string;
  kind: ProblemKind;
  message: string;
  /** What the clinician has to supply. */
  needs: { id: string; text: string }[];
  lineIds: number[];
  missing: Topic | 'phone_numbers' | null;
  /** The group a line about what is missing belongs in. */
  missingLevel: ActionLevel;
  passages: Passage[];
  /** The suggested lines that would settle it. */
  suggestionKeys: string[];
  fillIn: FillIn | null;
  /** The question that published sources answer differently. */
  disagreement: string | null;
  /** What keeping it means. Null when only a change settles it. */
  keepAs: Choice | null;
}

export interface Suggestion extends GuideLine {
  key: string;
  passage: Passage;
  answer: 'unanswered' | 'added' | 'skipped';
  lineId: number | null;
  decisionId: number | null;
}

/** What was done to one line. */
export interface Edit {
  id: number;
  /** Null when the line was added. */
  before: GuideLine | null;
  /** Null when the line was deleted. */
  after: GuideLine | null;
}

export interface Decision {
  id: number;
  choice: Choice;
  about: string;
}

interface GuideVersion {
  operationName: string;
  versionNumber: number;
  edits: Edit[];
  decisions: Decision[];
}

export interface Phones {
  daytimePhone: string;
  afterHoursPhone: string;
}

export interface DraftReview extends GuideVersion, Phones {
  status: 'draft';
  /** Changes when the guide does. A change has to send it back. */
  revision: string;
  /** The version patients see until this one is approved. */
  openVersion: number | null;
  openLinksHaveOtherPhones: boolean;
  lines: SheetLine[];
  /** Parts of the sheet that are in no line, such as titles and page numbers. */
  leftOut: string[];
  /** The ones left to settle, riskiest first. */
  problems: Problem[];
  suggestions: Suggestion[];
  notes: { kind: string; message: string; lineIds: number[] }[];
}

export interface PublishedReview extends GuideVersion {
  status: 'published';
  signedByName: string;
  signedOn: string;
  patientPath: string;
}

export type GuideReview = DraftReview | PublishedReview;

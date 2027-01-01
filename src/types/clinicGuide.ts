// What the endpoints under /api/guides take and return. See src/backend/api/guides.py and reviews.py.

export interface StartOptions {
  /** False without an OpenAI key, or at a limit. Pasting and drafting are off then. */
  canAskModel: boolean;
  maxSheetLength: number;
  /** Set once the public demo has no live guide left for this visitor today. */
  limit: DemoLimit | null;
  /** Null outside the public demo, where no guide ends. */
  guidesLastHours: number | null;
}

export interface DemoLimit {
  /** Which limit it is and when it ends, in words for the visitor. */
  reason: string;
  /** What to look at instead. */
  examples: { operationName: string; patientSlug: string }[];
}

export interface NewGuide {
  id: string;
  operationName: string;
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
  /** A person says that it is a recovery sheet, whatever the model thinks. */
  isConfirmedSheet: boolean;
}

export interface DraftOrder extends Phones {
  surgeryId: string;
}

export type ProblemKind =
  | 'missing'
  | 'lost_words'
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
  | 'wrong_country'
  | 'left_out_sign'
  | 'left_out_limit'
  | 'other_meaning'
  | 'left_out_part'
  | 'wrong_heading';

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

/** Whom a line is for. An option stands for the patients who have it, and nobody else. */
export type Audience = Option | 'everyone';

/** What the clinician writes. The days come from the text. */
export interface WrittenLine {
  text: string;
  topic: Topic;
  /** Null when the clinician left the group alone. The words then decide. */
  actionLevel: ActionLevel | null;
  /** Null when the clinician left it alone. The words then decide, if they are clear. */
  audience: Audience | null;
}

/** Where a line goes and whom it is for. Its words can rule out the less urgent groups. */
export interface LineGroup {
  /** The one it gets if the clinician leaves it alone. */
  group: ActionLevel;
  choices: ActionLevel[];
  /** Whether the clinician can't leave it alone: the words no longer fit an urgent group. */
  mustChoose: boolean;
  /** Also if the clinician leaves it alone. */
  audience: Audience;
}

/** What a change to a line has to name, so that it can't change another one. */
export interface GuideLine {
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
  /** What the line quotes or rewords. Null when it has no source. */
  passage: Passage | null;
  /** The credit that patients see for the line, which may have other words than its passage. */
  credit: string | null;
}

/** What a source's terms ask to be said beside its text. */
export interface LicenceTerms {
  licenceNotice: string | null;
  licenceLink: string | null;
}

/** A source's exact words, with the credit its terms ask for. */
export interface Passage extends LicenceTerms {
  text: string;
  /** The parts of the text about the subject, in order. All of it if it is short. */
  excerpt: string[];
  title: string;
  credit: string;
  link: string | null;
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
export type Choice =
  | 'not_needed'
  | 'both_right'
  | 'own_rule'
  | 'as_it_is'
  | 'skipped'
  | 'left_out'
  | 'confirmed';

/** The words that the AI check means, in each line and in what the line is based on. */
export interface AiFinding {
  lines: MarkedLine[];
  /** In the problem's only passage. Null when the finding is about the lines alone. */
  basisWords: string | null;
  /** The passage is a part of the pasted sheet, not of a published page. */
  isFromTheSheet: boolean;
}

export interface MarkedLine {
  lineId: number;
  /** The heading that patients see the line under. */
  heading: string;
  words: string;
}

export interface Reading {
  side: 'do' | 'dont';
  /** What patients will read. */
  text: string;
}

/** What a page forbids or gives a time, and no line says. */
export interface LeftOutPassage {
  key: string;
  /** What patients would read. */
  text: string;
  /** The line would quote the first. The others say the same. */
  passages: Passage[];
}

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
  /** The rows of the clinic's own sheet that it is about, if a rule compared them. */
  sheetRows: string | null;
  /** The suggested lines that would settle it. */
  suggestionKeys: string[];
  /** Each needs an answer: to add it as a line, or to leave it out. */
  leftOut: LeftOutPassage[];
  fillIn: FillIn | null;
  /** The two things that an unclear list can mean, or one of them. Empty when neither is safe. */
  readings: Reading[];
  /** The line is a table of plain advice, which needs a line for each of its rows. */
  isTable: boolean;
  /** The question that published sources answer differently. */
  disagreement: string | null;
  /** Null when a rule found it. */
  aiFinding: AiFinding | null;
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

/** Why a drafted line was dropped before anyone saw it. */
export type Fault =
  | 'no_such_piece'
  | 'several_pages'
  | 'exact_words'
  | 'wrong_country'
  | 'medicine'
  | 'surgeons_limit'
  | 'urgency'
  | 'changed_number'
  | 'dropped_dont'
  | 'other_subject';

/** What no drafted line uses, from one page. */
export interface UnusedPieces extends LicenceTerms {
  title: string;
  credit: string;
  link: string | null;
  pieces: string[];
}

/** How a guide was drafted from published pages. */
export interface Drafting {
  pageCount: number;
  dropped: { fault: Fault; count: number }[];
  unused: UnusedPieces[];
}

/** What became of the last time that an AI model checked the guide. */
export interface AiCheck {
  /** Null when nobody has asked for a check. */
  outcome: 'done' | 'too_slow' | 'failed' | null;
  /** How many lines are new or have changed since. */
  changedLines: number;
  /** False when the API has no OpenAI key. */
  canRun: boolean;
}

/** All that is left to do on one topic of a drafted guide. */
export interface TopicStep {
  topic: Topic;
  problemKeys: string[];
  /** The lines to confirm. */
  lineIds: number[];
  /** What the clinician confirms about them. */
  statement: string;
  /** Set once they are confirmed. */
  decisionId: number | null;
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
  /** Null when the lines come from a sheet. */
  drafting: Drafting | null;
  aiCheck: AiCheck;
  /** In the public demo, where a check uses up a live guide. */
  isLiveAiLimited: boolean;
  /** The topics of a drafted guide that have something to settle or confirm. */
  steps: TopicStep[];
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
  /** True for one that ships with the app. Only a copy of it can be changed. */
  isExample: boolean;
}

export type GuideReview = DraftReview | PublishedReview;

/**
 * Gone: the API knows no guide with this id. Ended: it was a visitor's in the public demo, and its
 * day is over.
 */
export type GuideStatus = GuideReview['status'] | 'gone' | 'ended';

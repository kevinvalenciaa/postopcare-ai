// What GET /api/patient-guides/{slug} returns. See src/backend/api/patient_guides.py.

export type LineGroup = 'call_911' | 'call_clinic' | 'normal' | 'do' | 'avoid' | 'medicines';

export type SectionId =
  | 'warning_signs'
  | 'medicines'
  | 'wound'
  | 'activity'
  | 'food'
  | 'follow_up'
  | 'other';

/** Who the title speaks to. The lines are the same for both. */
export type Reader = 'patient' | 'helper';

/** Whose words a line is, to show right below it. */
export interface QuotedFrom {
  text: string;
  link: string | null;
  /** Our own words, such as "(a UK page)". Show them beside the link, not in it. */
  hint: string | null;
}

export interface GuideLine {
  /** The approved wording. Show it exactly as it is. */
  text: string;
  /** The start of `text` if it is one item of a list, such as "Do not:" in "Do not: drive". */
  introduction: string | null;
  /** The first row of `text` if it opens a list in the rows below it, such as "Avoid these:". */
  opening: string | null;
  /**
   * Set when the line is for some patients only, such as "If you have stitches:". Null once staff
   * said that this patient is one of them, and if the line's own words say whom it is for.
   */
  condition: string | null;
  /** Null if the line is reworded, or if its source doesn't ask to be named with it. */
  quotedFrom: QuotedFrom | null;
  group: LineGroup;
  section: SectionId;
  /** Days after surgery. 0 is the day of surgery, and null means no limit. */
  firstDay: number | null;
  lastDay: number | null;
  /** Its own words are more exact than any day, so no day is shown beside it. */
  isTimedInHours: boolean;
}

export interface ClinicPhones {
  daytimePhone: string;
  afterHoursPhone: string;
}

export interface OpenGuide extends ClinicPhones {
  status: 'open';
  isDemo: boolean;
  operationName: string;
  reader: Reader;
  isDraftedByAi: boolean;
  versionNumber: number;
  lines: GuideLine[];
  credits: string[];
  signedByName: string;
  signedByRole: string | null;
  signedOn: string;
  patientUrl: string;
  qrCode: string;
}

export interface WithdrawnGuide extends ClinicPhones {
  status: 'withdrawn';
  isDemo: boolean;
}

/** A visitor's guide in the public demo, once its day is over. */
export interface EndedGuide {
  status: 'ended';
}

export type PatientGuide = OpenGuide | WithdrawnGuide | EndedGuide;

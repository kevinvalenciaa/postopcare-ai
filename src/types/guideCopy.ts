// What the endpoints under /api/guides/{id}/copy take and return. See src/backend/api/patient_copies.py.

import { Option } from './clinicGuide';
import { GuideLine, OpenGuide, Reader } from './patientGuide';

/** What staff said about one patient. An option in neither list is one nobody answered. */
export interface Choices {
  applying: Option[];
  notApplying: Option[];
  reader: Reader;
}

/** An approved line for some patients only. */
export interface LineForSome extends GuideLine {
  option: Option;
}

/** What this copy answers to each question for the patient. */
export interface TeachBack {
  callUs: GuideLine[];
  call911: GuideLine[];
  notThisWeek: GuideLine[];
}

/** An approved guide, fitted to one patient. */
export interface GuideCopy {
  /** Null for the guide as it is, with every line. */
  code: string | null;
  /** The address had a code of another version, or a damaged one. */
  isCodeUnknown: boolean;
  choices: Choices;
  /** All of them, whatever was chosen. */
  linesForSome: LineForSome[];
  /** As the patient gets it. */
  guide: OpenGuide;
  patientPath: string;
  teachBack: TeachBack;
  /** Null unless it is a visitor's guide in the public demo. */
  endsAt: string | null;
}

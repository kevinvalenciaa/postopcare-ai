/** What src/data/testResults.json holds. `python -m tests.evals.page` writes it. */
export interface TestResults {
  blind: PlantedMistakes & { goalPercent: number };
  realGuides: RealGuides;
  otherSets: Record<OtherSet, PlantedMistakes>;
  sheets: SortedSheets;
  drafts: ComparedDrafts;
  oneGuide: { fromASheet: OneGuide; fromPages: OneGuide };
}

export type OtherSet = 'torn_donts' | 'tuning' | 'hidden_instructions';

export interface TestRun {
  command: string;
  date: string;
  model: string;
}

/** Guides with known mistakes, and which of them the check found. */
export interface PlantedMistakes {
  run: TestRun;
  guides: number;
  mistakes: number;
  caughtByRules: number;
  caught: number;
  missed: MissedMistake[];
  falseAlarms: ByFinder<number>;
}

interface ByFinder<Value> {
  byRules: Value;
  byAi: Value;
}

export interface MissedMistake {
  surgery: string;
  lines: string[];
  why: string;
}

export interface RealGuides extends PlantedMistakes {
  sheets: number;
  drafts: number;
  rightFindingsByAi: number;
  mostFalseAlarmsInOneGuide: ByFinder<number>;
  eachFalseAlarm: ByFinder<FalseAlarm[]>;
}

export interface FalseAlarm {
  surgery: string;
  says: string;
  lines: string[];
}

export interface SortedSheets {
  run: TestRun;
  pastes: number;
  texts: number;
  sheets: number;
  recognizedRight: number;
  sortedTheSame: number;
  advice: Tally;
  reasonsToGetHelp: Tally;
  donts: Tally;
  differences: Difference[];
}

/** Pieces of advice, counted in every paste. */
export interface Tally {
  pieces: number;
  toWriteOut: number;
  seriouslyWrong: number;
}

export interface Difference {
  mistake: string;
  isSerious: boolean;
  times: number;
  examples: DifferentAdvice[];
}

export interface DifferentAdvice {
  surgery: string;
  advice: string;
  /** The heading that patients would see it under, or none if it is in no line. */
  standsUnder: string | null;
  /** In how many pastes. */
  times: number;
}

export interface ComparedDrafts {
  run: TestRun;
  drafts: number;
  lines: number;
  different: DifferentLine[];
}

export interface DifferentLine {
  surgery: string;
  line: string;
  passage: string;
  why: string;
  isFoundByTheCheck: boolean;
}

export interface OneGuide {
  guides: number;
  seconds: MiddleAndMost;
  cents: MiddleAndMost;
}

export interface MiddleAndMost {
  middle: number;
  most: number;
}

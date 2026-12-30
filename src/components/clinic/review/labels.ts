import { ActionLevel, Choice, Fault, Option, ProblemKind, Topic } from '@/types/clinicGuide';

type Tone = 'red' | 'amber' | 'green' | 'gray' | 'violet';

export const PROBLEM_KINDS: Record<ProblemKind, { label: string; tone: Tone }> = {
  missing: { label: 'Missing', tone: 'red' },
  lost_words: { label: 'Lost words', tone: 'red' },
  other_number: { label: 'Phone number', tone: 'red' },
  warning_level: { label: 'Warning sign', tone: 'red' },
  left_out_sign: { label: 'Warning sign left out', tone: 'red' },
  mixed_sides: { label: 'Do and don’t mixed', tone: 'red' },
  contradiction: { label: 'Contradiction', tone: 'red' },
  dropped_dont: { label: 'Lost “don’t”', tone: 'red' },
  changed_number: { label: 'Changed number', tone: 'red' },
  other_meaning: { label: 'Other meaning', tone: 'red' },
  left_out_part: { label: 'Part left out', tone: 'red' },
  wrong_heading: { label: 'Wrong heading', tone: 'red' },
  medicine: { label: 'Medicine', tone: 'red' },
  blank: { label: 'Blank', tone: 'amber' },
  vague: { label: 'Vague', tone: 'amber' },
  counts_from_today: { label: 'Unclear start', tone: 'amber' },
  unstated_days: { label: 'Days not stated', tone: 'amber' },
  quote: { label: 'Quote', tone: 'amber' },
  source_rights: { label: 'Source’s terms', tone: 'gray' },
  no_source: { label: 'No source', tone: 'gray' },
  wrong_country: { label: 'Not a US term', tone: 'gray' },
};

export const TOPIC_LABELS: Record<Topic, string> = {
  pain: 'Pain',
  medicines: 'Medicines',
  nausea: 'Nausea',
  bleeding: 'Bleeding',
  infection: 'Infection',
  clot_signs: 'Blood clot signs',
  food: 'Food and drink',
  activity: 'Activity',
  lifting: 'Lifting',
  showering: 'Showering',
  wound_care: 'Wound care',
  driving: 'Driving',
  work: 'Work',
  follow_up: 'Follow-up',
  other: 'Other',
};

/** In the order that the pages list them. */
export const TOPICS = Object.keys(TOPIC_LABELS) as Topic[];

export const GROUP_LABELS: Record<ActionLevel, string> = {
  call_911: 'Call 911',
  call_clinic: 'Call us',
  normal: 'Usually normal',
  none: 'Plain advice',
};

/** Whom a line is for, when it isn't for everyone. */
export const OPTION_LABELS: Record<Option, string> = {
  drain: 'Drain',
  stitches: 'Stitches to remove',
  blood_thinner: 'Blood thinner',
  opioid: 'Opioid pain medicine',
  acetaminophen: 'Acetaminophen',
};

/** The button that settles a problem without a change, named for what it means. */
export const KEEP_LABELS: Record<Choice, string> = {
  not_needed: 'Not needed',
  both_right: 'Both are right',
  own_rule: 'Keep as our own rule',
  as_it_is: 'Keep as it is',
  skipped: 'Skip',
  confirmed: 'Confirm',
};

export const DECISION_LABELS: Record<Choice, string> = {
  not_needed: 'Not needed',
  both_right: 'Both are right',
  own_rule: 'Kept as our own rule',
  as_it_is: 'Kept as it is',
  skipped: 'Skipped',
  confirmed: 'Confirmed',
};

/** Why a drafted line was dropped, as in "2 lines: a limit that only the surgeon can set". */
export const FAULT_LABELS: Record<Fault, string> = {
  no_such_piece: 'a passage that doesn’t exist',
  several_pages: 'passages from several pages in one line',
  exact_words: 'new wording for a page that must be quoted word for word',
  wrong_country: 'a term that only fits the UK',
  medicine: 'a medicine, a dose or a schedule',
  surgeons_limit: 'a limit that only the surgeon can set',
  urgency: 'a change in how soon to get help',
  changed_number: 'a number or unit that isn’t in the passage',
  dropped_dont: 'a “not”, “never” or “avoid” that got lost or added',
  other_subject: 'something else than the passage is about',
};

export const TAG_CLASSES: Record<Tone, string> = {
  red: 'bg-red-100 text-red-900',
  amber: 'bg-amber-100 text-amber-900',
  green: 'bg-green-100 text-green-900',
  gray: 'bg-gray-200 text-gray-900',
  violet: 'bg-violet-100 text-violet-900',
};

/** "Wound care · Call us". Plain advice goes without saying. */
export function filedUnder({ topic, actionLevel }: { topic: Topic; actionLevel: ActionLevel }) {
  const group = actionLevel === 'none' ? [] : [GROUP_LABELS[actionLevel]];
  return [TOPIC_LABELS[topic], ...group].join(' · ');
}

import { ActionLevel, ProblemKind, Topic } from '@/types/clinicGuide';

type Tone = 'red' | 'amber' | 'gray';

export const PROBLEM_KINDS: Record<ProblemKind, { label: string; tone: Tone }> = {
  missing: { label: 'Missing', tone: 'red' },
  warning_level: { label: 'Warning sign', tone: 'red' },
  contradiction: { label: 'Contradiction', tone: 'red' },
  dropped_dont: { label: 'Lost “don’t”', tone: 'red' },
  changed_number: { label: 'Changed number', tone: 'red' },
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

export const ACTION_LABELS: Record<ActionLevel, string | null> = {
  call_911: 'Call 911',
  call_clinic: 'Call the clinic',
  normal: 'Normal',
  none: null,
};

export const TAG_CLASSES: Record<Tone, string> = {
  red: 'bg-red-100 text-red-900',
  amber: 'bg-amber-100 text-amber-900',
  gray: 'bg-gray-200 text-gray-900',
};

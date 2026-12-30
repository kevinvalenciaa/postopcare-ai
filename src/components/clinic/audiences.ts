import { Audience, Option } from '@/types/clinicGuide';

interface OptionText {
  label: string;
  /** Ends a sentence that starts with "patients". */
  who: string;
}

export const OPTION_TEXTS: Record<Option, OptionText> = {
  drain: { label: 'A drain', who: 'with a drain' },
  stitches: { label: 'Stitches to take out', who: 'with stitches to take out' },
  blood_thinner: { label: 'A blood thinner', who: 'who take a blood thinner' },
  opioid: { label: 'An opioid', who: 'who take an opioid' },
  acetaminophen: { label: 'Acetaminophen', who: 'who take acetaminophen' },
};

/** In the order that the pages list them. */
export const AUDIENCES: Audience[] = ['everyone', ...(Object.keys(OPTION_TEXTS) as Option[])];

export function audienceOf(option: Option | null): Audience {
  return option ?? 'everyone';
}

/** "Everyone", or "Only patients with a drain". */
export function audienceLabel(audience: Audience): string {
  return audience === 'everyone' ? 'Everyone' : `Only patients ${OPTION_TEXTS[audience].who}`;
}

/** The same, to end a sentence that starts with "It is". */
export function forWhom(audience: Audience): string {
  if (audience === 'everyone') return 'for everyone';
  return `only for patients ${OPTION_TEXTS[audience].who}`;
}

import { FoundSurgery } from '@/types/surgery';
import { Tone } from '../Tag';
import { Choice, SurgerySearch } from './useSurgerySearch';

export const WHICH_ONE = 'Which one was it?';
export const NONE_OF_THESE = 'None of these';

/** One answer, as the page shows and announces it. */
export interface AnswerText {
  title: string;
  label: string;
  tone: Tone;
  message: string;
}

const FOUND: Record<FoundSurgery['result'], (found: FoundSurgery) => AnswerText> = {
  ready: ({ surgery, guide }) => ({
    title: guide?.operationName ?? surgery.name,
    label: 'Ready',
    tone: 'green',
    message: guide?.isExample
      ? 'An example that comes with the app. No clinician has reviewed it.'
      : 'A finished guide, approved by a clinician.',
  }),
  can_be_drafted: ({ surgery, publishers }) => ({
    title: surgery.name,
    label: 'Can be drafted',
    tone: 'blue',
    message: `We have published pages from: ${publishers.join('; ')}.`,
  }),
  needs_your_sheet: ({ surgery }) => ({
    title: surgery.name,
    label: 'Needs your sheet',
    tone: 'amber',
    message:
      'We have no published source with enough recovery advice. Paste your own sheet, and we’ll check it.',
  }),
};

export function textOfChoice(choice: Choice, typed: string): AnswerText {
  return choice === 'none-of-these' ? notOnTheList(typed) : FOUND[choice.result](choice);
}

export function notOnTheList(typed: string): AnswerText {
  return {
    title: `“${typed}”`,
    label: 'Not on our list',
    tone: 'amber',
    message: 'Check the spelling, or go on with this name and paste your own sheet.',
  };
}

export function notAnOperation(name: string): AnswerText {
  return {
    title: name,
    label: 'Not an operation',
    tone: 'gray',
    message: 'This only covers recovery after surgery.',
  };
}

/** What a screen reader says when an answer arrives. */
export function announcementOf({ name, outcome, choice }: SurgerySearch): string {
  if (outcome.status !== 'answered') return '';
  const { answer } = outcome;
  const typed = name.trim();
  switch (answer.result) {
    case 'ask_which':
      return choice ? asSentence(textOfChoice(choice, typed)) : `${WHICH_ONE} ${optionsIn(answer.choices)}`;
    case 'not_an_operation':
      return asSentence(notAnOperation(answer.name));
    case 'unknown':
      return asSentence(notOnTheList(typed));
    default:
      return asSentence(textOfChoice(answer, typed));
  }
}

function asSentence({ title, label, message }: AnswerText): string {
  return `${title}: ${label}. ${message}`;
}

function optionsIn(choices: FoundSurgery[]): string {
  return [...choices.map(({ surgery }) => surgery.name), NONE_OF_THESE].join(', ');
}

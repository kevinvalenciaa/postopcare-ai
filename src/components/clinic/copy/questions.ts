import { Option } from '@/types/clinicGuide';
import { Choices, LineForSome } from '@/types/guideCopy';

export interface Question {
  title: string;
  /** The choice that rules out all the others. */
  none: string;
  options: Option[];
}

export const QUESTIONS: Question[] = [
  { title: 'Going home with', none: 'Nothing special', options: ['drain', 'stitches'] },
  {
    title: 'Medicines',
    none: 'None of these',
    options: ['blood_thinner', 'opioid', 'acetaminophen'],
  },
];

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

/** The options that apply. Null while nobody has answered, which leaves nothing out. */
export type Answer = Option[] | null;

export function answerTo({ options }: Question, { applying, notApplying }: Choices): Answer {
  const isAnswered = options.some((each) => applying.includes(each) || notApplying.includes(each));
  return isAnswered ? options.filter((each) => applying.includes(each)) : null;
}

/** An answer settles every option of its question that the guide has a line for. */
export function withAnswer(
  choices: Choices,
  { options }: Question,
  answer: Answer,
  linesForSome: LineForSome[]
): Choices {
  const isOther = (option: Option) => !options.includes(option);
  const settled = answer === null ? [] : options.filter((each) => hasLine(each, linesForSome));
  return {
    ...choices,
    applying: [...choices.applying.filter(isOther), ...(answer ?? [])],
    notApplying: [
      ...choices.notApplying.filter(isOther),
      ...settled.filter((each) => !answer?.includes(each)),
    ],
  };
}

/** Taking back the last option leaves the question open: "none" has to be said. */
export function toggled(answer: Answer, option: Option): Answer {
  if (!answer?.includes(option)) return [...(answer ?? []), option];
  const others = answer.filter((each) => each !== option);
  return others.length > 0 ? others : null;
}

export function hasLine(option: Option, linesForSome: LineForSome[]): boolean {
  return linesForSome.some((line) => line.option === option);
}

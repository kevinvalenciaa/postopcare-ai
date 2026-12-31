import { useId } from 'react';
import { LineForSome } from '@/types/guideCopy';
import { OPTION_TEXTS } from '../audiences';
import { Tap } from './Tap';
import { Answer, hasLine, Question, toggled } from './questions';

interface OptionQuestionProps {
  question: Question;
  answer: Answer;
  linesForSome: LineForSome[];
  onAnswer: (answer: Answer) => void;
}

export function OptionQuestion({ question, answer, linesForSome, onAnswer }: OptionQuestionProps) {
  const hintId = useId();
  const { title, none, options } = question;
  const isNone = answer?.length === 0;
  const changesNothing = !options.some((option) => hasLine(option, linesForSome));

  return (
    <fieldset aria-describedby={hintId}>
      <legend className="text-lg font-semibold">{title}</legend>
      <p id={hintId} className="mt-1 text-sm text-gray-700">
        {hintFor(answer, changesNothing)}
      </p>
      <div className="mt-3 grid gap-2 sm:grid-cols-2">
        <Tap
          type="checkbox"
          label={none}
          isChosen={isNone}
          isOff={changesNothing}
          onChange={() => onAnswer(isNone ? null : [])}
        />
        {options.map((option) => {
          const isOff = !hasLine(option, linesForSome);
          return (
            <Tap
              key={option}
              type="checkbox"
              label={OPTION_TEXTS[option].label}
              note={isOff && `No approved line is only for patients ${OPTION_TEXTS[option].who}.`}
              isChosen={answer?.includes(option) ?? false}
              isOff={isOff}
              onChange={() => onAnswer(toggled(answer, option))}
            />
          );
        })}
      </div>
    </fieldset>
  );
}

function hintFor(answer: Answer, changesNothing: boolean): string {
  if (changesNothing) return 'There is nothing to choose: every patient gets the same lines.';
  if (answer === null) return 'Not answered, so nothing is left out. Tap all that apply.';
  return 'Answered. What isn’t tapped doesn’t apply, so its lines are left out.';
}

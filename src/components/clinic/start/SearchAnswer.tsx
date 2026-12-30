import { Button } from '@/components/ui/button';
import { SurgeryAnswer } from '@/types/surgery';
import { Tag } from '../Tag';
import {
  AnswerText,
  NONE_OF_THESE,
  notAnOperation,
  notOnTheList,
  textOfChoice,
  WHICH_ONE,
} from './answers';
import { Choice, SurgerySearch } from './useSurgerySearch';

export type StepFor = (choice: Choice) => React.ReactNode;

interface SearchAnswerProps {
  search: SurgerySearch;
  stepFor: StepFor;
}

export function SearchAnswer({ search, stepFor }: SearchAnswerProps) {
  const { outcome } = search;
  if (outcome.status !== 'answered') return null;
  return (
    <section aria-label="Answer" className="mt-5 border-t pt-5">
      <Answer answer={outcome.answer} search={search} stepFor={stepFor} />
    </section>
  );
}

function Answer({ answer, search, stepFor }: SearchAnswerProps & { answer: SurgeryAnswer }) {
  const typed = search.name.trim();
  switch (answer.result) {
    case 'ask_which':
      return <WhichOne choices={answer.choices} search={search} stepFor={stepFor} />;
    case 'not_an_operation':
      return <AnswerRow text={notAnOperation(answer.name)} />;
    case 'unknown':
      return <AnswerRow text={notOnTheList(typed)} step={stepFor('none-of-these')} />;
    default:
      return <AnswerRow text={textOfChoice(answer, typed)} step={stepFor(answer)} />;
  }
}

interface WhichOneProps extends SearchAnswerProps {
  choices: Exclude<Choice, 'none-of-these'>[];
}

/** The choices stay, so the focus does too, and a wrong click is easy to correct. */
function WhichOne({ choices, search: { name, choice, choose }, stepFor }: WhichOneProps) {
  return (
    <>
      <div role="group" aria-labelledby="which-one">
        <p id="which-one" className="font-semibold">
          {WHICH_ONE}
        </p>
        <div className="mt-3 flex flex-wrap gap-2">
          {choices.map((each) => (
            <ChoiceButton
              key={each.surgery.id}
              isChosen={choice === each}
              onChoose={() => choose(each)}
            >
              {each.surgery.name}
            </ChoiceButton>
          ))}
          <ChoiceButton
            isChosen={choice === 'none-of-these'}
            onChoose={() => choose('none-of-these')}
          >
            {NONE_OF_THESE}
          </ChoiceButton>
        </div>
      </div>
      {choice && (
        <div className="mt-5">
          <AnswerRow text={textOfChoice(choice, name.trim())} step={stepFor(choice)} />
        </div>
      )}
    </>
  );
}

interface ChoiceButtonProps {
  isChosen: boolean;
  onChoose: () => void;
  children: React.ReactNode;
}

function ChoiceButton({ isChosen, onChoose, children }: ChoiceButtonProps) {
  return (
    <Button
      type="button"
      variant="outline"
      className="h-auto min-h-11 max-w-full whitespace-normal aria-pressed:border-blue-700 aria-pressed:bg-blue-50"
      aria-pressed={isChosen}
      onClick={onChoose}
    >
      {children}
    </Button>
  );
}

function AnswerRow({ text, step }: { text: AnswerText; step?: React.ReactNode }) {
  return (
    <div className="flex flex-col items-start justify-between gap-4 sm:flex-row sm:items-center">
      <div>
        <p className="flex flex-wrap items-center gap-x-2 gap-y-1">
          <strong className="font-semibold wrap-anywhere">{text.title}</strong>
          <Tag tone={text.tone}>{text.label}</Tag>
        </p>
        <p className="mt-1 text-gray-700">{text.message}</p>
      </div>
      {step}
    </div>
  );
}

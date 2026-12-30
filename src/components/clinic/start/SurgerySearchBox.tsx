import { Search } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { FailureNotice } from '../FailureNotice';
import { hintClass, inputClass } from '../fieldStyles';
import { SearchAnswer, StepFor } from './SearchAnswer';
import { announcementOf } from './answers';
import { SurgerySearch } from './useSurgerySearch';

export const SEARCH_FIELD = 'surgery-name';
const EXAMPLES = ['lap chole', 'knee replacement', 'hernia repair', 'carpal tunnel release'];
const MAX_NAME_LENGTH = 200;

interface SurgerySearchBoxProps {
  search: SurgerySearch;
  /** The id of the question that the box answers. */
  questionId: string;
  /** What to do next with the surgery that was found. */
  stepFor: StepFor;
  takesFocus?: boolean;
}

export function SurgerySearchBox({
  search,
  questionId,
  stepFor,
  takesFocus = false,
}: SurgerySearchBoxProps) {
  const { name, typeName, outcome, retry } = search;

  return (
    <>
      <form role="search" className="mt-4" onSubmit={(event) => event.preventDefault()}>
        <div className="relative">
          <Search
            className="pointer-events-none absolute top-1/2 left-3 mt-0.5 h-5 w-5 -translate-y-1/2 text-gray-600"
            aria-hidden
          />
          <input
            id={SEARCH_FIELD}
            type="search"
            className={`${inputClass} h-13 pl-11 text-lg`}
            value={name}
            maxLength={MAX_NAME_LENGTH}
            autoComplete="off"
            autoFocus={takesFocus}
            aria-labelledby={questionId}
            aria-describedby="surgery-name-hint"
            onChange={(event) => typeName(event.target.value)}
          />
        </div>
        <p id="surgery-name-hint" className={hintClass}>
          Plain words and short forms both work.
        </p>
      </form>
      <div role="group" aria-label="Examples" className="mt-3 flex flex-wrap items-center gap-2">
        <span className="text-sm text-gray-700">Try</span>
        {EXAMPLES.map((example) => (
          <Button
            key={example}
            type="button"
            variant="outline"
            className="h-11"
            onClick={() => typeName(example)}
          >
            {example}
          </Button>
        ))}
      </div>
      <p role="status" className="sr-only">
        {announcementOf(search)}
      </p>
      {outcome.status === 'failed' && (
        <FailureNotice title="We can’t search right now" onRetry={retry}>
          {outcome.reason}
        </FailureNotice>
      )}
      <SearchAnswer search={search} stepFor={stepFor} />
    </>
  );
}

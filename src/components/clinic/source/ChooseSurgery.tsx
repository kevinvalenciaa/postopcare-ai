import { Button } from '@/components/ui/button';
import { TypedName } from '@/lib/typedName';
import { Panel } from '../Panel';
import { primaryButtonClass } from '../buttonStyles';
import { SurgerySearchBox } from '../start/SurgerySearchBox';
import { surgeryIdOf, useSurgerySearch } from '../start/useSurgerySearch';

interface ChooseSurgeryProps {
  /** The one to go back to, if any. */
  current: string | null;
  onKeep: () => void;
  onChoose: (surgeryId: string | null, typed: TypedName | null) => void;
}

/** The question of the start page again, for who comes without an answer or wants another one. */
export function ChooseSurgery({ current, onKeep, onChoose }: ChooseSurgeryProps) {
  const search = useSurgerySearch();

  return (
    <Panel aria-labelledby="question" className="mt-6 max-w-3xl">
      <h2 id="question" className="text-lg font-semibold">
        What surgery did the patient have?
      </h2>
      <SurgerySearchBox
        search={search}
        questionId="question"
        takesFocus
        stepFor={(choice) => (
          <Button
            type="button"
            size="lg"
            className={`h-12 text-base ${primaryButtonClass}`}
            onClick={() => onChoose(surgeryIdOf(choice), search.typedName)}
          >
            {choice === 'none-of-these' ? 'Go on with this name' : 'Choose this surgery'}
          </Button>
        )}
      />
      {current && (
        <Button
          type="button"
          variant="outline"
          className="mt-6 h-auto min-h-11 whitespace-normal"
          onClick={onKeep}
        >
          Keep {current}
        </Button>
      )}
    </Panel>
  );
}

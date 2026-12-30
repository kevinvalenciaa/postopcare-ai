import { Reader } from '@/types/patientGuide';
import { Tap } from './Tap';

const READERS: Record<Reader, string> = {
  patient: 'The patient',
  helper: 'Someone who helps them',
};

interface ReaderQuestionProps {
  reader: Reader;
  onChoose: (reader: Reader) => void;
}

export function ReaderQuestion({ reader, onChoose }: ReaderQuestionProps) {
  return (
    <fieldset>
      <legend className="text-lg font-semibold">Who will read it</legend>
      <div className="mt-3 grid gap-2 sm:grid-cols-2">
        {(Object.keys(READERS) as Reader[]).map((each) => (
          <Tap
            key={each}
            type="radio"
            name="reader"
            label={READERS[each]}
            note={each === 'helper' && 'Changes the title, not the lines.'}
            isChosen={each === reader}
            onChange={() => onChoose(each)}
          />
        ))}
      </div>
    </fieldset>
  );
}

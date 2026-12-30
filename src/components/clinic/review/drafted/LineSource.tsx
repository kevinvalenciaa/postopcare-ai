import { SheetLine } from '@/types/clinicGuide';
import { PassageCard } from '../Passages';

interface LineSourceProps {
  line: SheetLine;
  /** Whether nobody but the app has written it. */
  isDrafted: boolean;
}

/** The passage that a line stands on. New words have a credit of their own. */
export function LineSource({ line: { passage, credit }, isDrafted }: LineSourceProps) {
  if (!passage) {
    return isDrafted ? (
      <p className="ml-8 text-sm text-gray-700">From the app’s own list. It has no source.</p>
    ) : null;
  }
  const isReworded = credit !== null && !credit.startsWith(passage.credit);
  return (
    <div className="mt-2 ml-8">
      <PassageCard passage={passage} />
      {isReworded && (
        <p className="mt-1 text-sm text-gray-700 wrap-anywhere">Reworded. Patients see this credit: {credit}</p>
      )}
    </div>
  );
}

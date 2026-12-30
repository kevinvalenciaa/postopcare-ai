import { Drafting, TopicStep } from '@/types/clinicGuide';
import { useDraft } from '../ReviewContext';
import { FAULT_LABELS } from '../labels';

/** Where the lines come from, who has checked them, and what the app has already dropped. */
export function DraftedNotice({ drafting: { pageCount, dropped } }: { drafting: Drafting }) {
  const { steps } = useDraft().review;
  const droppedCount = dropped.reduce((sum, { count }) => sum + count, 0);

  return (
    <section
      aria-label="About this draft"
      className="mt-4 rounded-xl border border-amber-400 bg-amber-50 p-4 text-amber-950"
    >
      <p className="font-semibold">
        Drafted by AI from {pageCount} published pages. {whoChecked(steps)}
      </p>
      <p className="mt-1 text-sm">
        On each topic, settle what is open, read every line against its passage, and confirm. The
        checks compare wording and numbers. They don’t judge medical advice, and they can miss
        things.
      </p>
      {droppedCount > 0 && (
        <>
          <p className="mt-3 text-sm font-medium">
            {droppedCount === 1 ? '1 line was' : `${droppedCount} lines were`} dropped before you
            saw {droppedCount === 1 ? 'it' : 'them'}, because of:
          </p>
          <ul className="mt-1 list-disc pl-5 text-sm">
            {dropped.map(({ fault, count }) => (
              <li key={fault}>
                {FAULT_LABELS[fault]} ({count})
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

function whoChecked(steps: TopicStep[]): string {
  const toConfirm = steps.filter(({ lineIds }) => lineIds.length > 0);
  const confirmed = toConfirm.filter(({ decisionId }) => decisionId !== null);
  if (confirmed.length === 0) return 'Nobody has checked it yet.';
  return `${confirmed.length} of ${toConfirm.length} topics are confirmed.`;
}

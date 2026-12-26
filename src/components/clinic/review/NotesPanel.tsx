import { DraftReview } from '@/types/clinicGuide';
import { Panel } from '../Panel';

export function NotesPanel({ notes }: Pick<DraftReview, 'notes'>) {
  if (notes.length === 0) return null;
  return (
    <Panel aria-labelledby="notes-heading">
      <h2 id="notes-heading" className="text-lg font-semibold">
        Notes
      </h2>
      <ul className="mt-2 list-disc space-y-1 pl-5">
        {notes.map((note) => (
          <li key={note.message}>{note.message}</li>
        ))}
      </ul>
    </Panel>
  );
}

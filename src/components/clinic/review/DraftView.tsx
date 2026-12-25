import { Lock } from 'lucide-react';
import { ApproveBar } from './ApproveBar';
import { ChangesPanel } from './ChangesPanel';
import { LeftOutPanel } from './LeftOutPanel';
import { LicenceNotices } from './LicenceNotices';
import { NotesPanel } from './NotesPanel';
import { ProblemList } from './ProblemList';
import { useDraft } from './ReviewContext';
import { SheetPanel } from './SheetPanel';
import { SuggestionsPanel } from './SuggestionsPanel';

export function DraftView() {
  const { review } = useDraft();
  const { problems, suggestions, leftOut, notes, openVersion } = review;
  const passages = [...problems, ...suggestions].flatMap((item) =>
    'passages' in item ? item.passages : [item.passage]
  );

  return (
    <>
      <p className="mt-3 flex items-start gap-2 text-gray-700">
        <Lock className="mt-1 h-4 w-4 shrink-0" aria-hidden />
        {openVersion === null
          ? 'This is a draft. No patient can open it.'
          : `This is a draft. Patients see version ${openVersion} until you approve this one.`}
      </p>
      <div className="mt-6 grid items-start gap-6 lg:grid-cols-2">
        <ProblemList />
        <div className="space-y-6">
          <SheetPanel />
          <ChangesPanel />
          <LeftOutPanel leftOut={leftOut} />
          <NotesPanel notes={notes} />
        </div>
      </div>
      <SuggestionsPanel />
      <LicenceNotices passages={passages} />
      <ApproveBar />
    </>
  );
}

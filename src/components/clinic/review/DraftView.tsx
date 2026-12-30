import { Lock } from 'lucide-react';
import { DraftReview, LicenceTerms } from '@/types/clinicGuide';
import { ApproveBar } from './ApproveBar';
import { ChangesPanel } from './ChangesPanel';
import { LeftOutPanel } from './LeftOutPanel';
import { LicenceNotices } from './LicenceNotices';
import { NotesPanel } from './NotesPanel';
import { ProblemList } from './ProblemList';
import { useDraft } from './ReviewContext';
import { SheetPanel } from './SheetPanel';
import { SuggestionsPanel } from './SuggestionsPanel';
import { DraftedGuide } from './drafted/DraftedGuide';

export function DraftView() {
  const { review } = useDraft();
  const { drafting, openVersion } = review;

  return (
    <>
      <p className="mt-3 flex items-start gap-2 text-gray-700">
        <Lock className="mt-1 h-4 w-4 shrink-0" aria-hidden />
        {openVersion === null
          ? 'This is a draft. No patient can open it.'
          : `This is a draft. Patients see version ${openVersion} until you approve this one.`}
      </p>
      {drafting ? <DraftedGuide drafting={drafting} /> : <CheckedSheet />}
      <SuggestionsPanel />
      <LicenceNotices texts={licensedTexts(review)} />
      <ApproveBar />
    </>
  );
}

function CheckedSheet() {
  const { leftOut, notes } = useDraft().review;
  return (
    <div className="mt-6 grid items-start gap-6 lg:grid-cols-2">
      <ProblemList />
      <div className="space-y-6">
        <SheetPanel />
        <ChangesPanel />
        <LeftOutPanel leftOut={leftOut} />
        <NotesPanel notes={notes} />
      </div>
    </div>
  );
}

/** Every text on the page that isn't the clinic's own. */
function licensedTexts(review: DraftReview): LicenceTerms[] {
  const { drafting, lines, problems, suggestions } = review;
  return [
    ...problems.flatMap(({ passages }) => passages),
    ...suggestions.map(({ passage }) => passage),
    ...(drafting ? [...lines.flatMap(({ passage }) => passage ?? []), ...drafting.unused] : []),
  ];
}

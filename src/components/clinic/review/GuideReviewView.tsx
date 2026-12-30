import { Lock } from 'lucide-react';
import { GuideReview } from '@/types/clinicGuide';
import { numbered } from './anchors';
import { LeftOutPanel } from './LeftOutPanel';
import { NotesPanel } from './NotesPanel';
import { ProblemList } from './ProblemList';
import { SheetPanel } from './SheetPanel';

export function GuideReviewView({ review }: { review: GuideReview }) {
  const { lines, problems } = numbered(review);

  return (
    <>
      <h1 className="text-2xl font-bold text-balance wrap-anywhere sm:text-3xl">
        {review.operationName}
      </h1>
      <p className="mt-3 flex items-center gap-2 text-gray-700">
        <Lock className="h-4 w-4 shrink-0" aria-hidden />
        This is a draft. No patient can open it.
      </p>
      <div className="mt-6 grid items-start gap-6 lg:grid-cols-2">
        <ProblemList problems={problems} />
        <div className="space-y-6">
          <SheetPanel lines={lines} problems={problems} phones={review} />
          <LeftOutPanel leftOut={review.leftOut} />
          <NotesPanel notes={review.notes} />
        </div>
      </div>
    </>
  );
}

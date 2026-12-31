import Link from 'next/link';
import { FinishedGuide } from '@/types/surgery';
import { NextStep } from './NextStep';

/** An example is nobody's own guide, so it also leads to one. */
export function ReadyGuide({
  guide,
  ownGuide,
}: {
  guide: FinishedGuide;
  ownGuide: Omit<React.ComponentProps<typeof NextStep>, 'look' | 'children'>;
}) {
  return (
    <div className="flex shrink-0 flex-col items-start gap-3">
      <NextStep href={`/h/${guide.patientSlug}`}>Open the guide</NextStep>
      {guide.reviewId && (
        <>
          <Link
            href={`/guides/${guide.reviewId}/review`}
            className="inline-flex min-h-11 items-center text-blue-800 underline"
          >
            See how it was checked
          </Link>
          <NextStep {...ownGuide} look="other">
            Start your own guide
          </NextStep>
        </>
      )}
    </div>
  );
}

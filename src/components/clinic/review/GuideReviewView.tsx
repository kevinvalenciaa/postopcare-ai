'use client';

import { useEffect, useRef } from 'react';
import { updateStatus, useGuidesMadeHere } from '@/lib/guidesMadeHere';
import { GuideReview } from '@/types/clinicGuide';
import { Button } from '@/components/ui/button';
import { AskBeforeLeaving } from '../AskBeforeLeaving';
import { ClinicGuidedBar } from '../guided/ClinicGuidedBar';
import { reviewStep } from '../guided/steps';
import { aboutUnsaved } from '../leaveQuestion';
import { DraftView } from './DraftView';
import { PublishedView } from './PublishedView';
import { ReviewProvider, useReview } from './ReviewContext';
import { GUIDE_HEADING } from './anchors';
import { isExample } from './isExample';
import { findUnsaved } from './useTypedText';

export function GuideReviewView({ id, initial }: { id: string; initial: GuideReview }) {
  return (
    <ReviewProvider id={id} initial={initial}>
      <Guide id={id} />
    </ReviewProvider>
  );
}

function Guide({ id }: { id: string }) {
  const { review, refusal, typedText, goTo } = useReview();
  const unsaved = findUnsaved(typedText, review);
  useEffect(() => updateStatus(id, review.status), [id, review.status]);

  return (
    <>
      <ClinicGuidedBar
        guideId={id}
        step={reviewStep(review)}
        patientPath={review.status === 'published' ? review.patientPath : undefined}
      />
      {refusal && <Refusal reason={refusal} />}
      <h1
        id={GUIDE_HEADING}
        tabIndex={-1}
        className="text-2xl font-bold text-balance wrap-anywhere sm:text-3xl"
      >
        {review.operationName}
      </h1>
      {isExample(review) ? <ComesWithTheApp /> : <WayBack id={id} />}
      {review.status === 'draft' ? <DraftView /> : <PublishedView id={id} review={review} />}
      <AskBeforeLeaving
        question={unsaved && aboutUnsaved(unsaved.name)}
        onStay={() => unsaved && goTo(unsaved)}
      />
    </>
  );
}

function ComesWithTheApp() {
  return (
    <p className="mt-2 text-gray-700">
      This example comes with the app. It was drafted from published pages and settled here, like
      any other guide.
    </p>
  );
}

function WayBack({ id }: { id: string }) {
  const isInTheList = useGuidesMadeHere().some((guide) => guide.id === id);
  return (
    <p className="mt-2 text-gray-700">
      {isInTheList
        ? 'The start page lists this guide in this browser. To open it on another computer, save this page’s address.'
        : 'Save this page’s address. It is the only way back to this guide.'}
    </p>
  );
}

/** The change was made on a guide that is no longer there, such as after one in another tab. */
function Refusal({ reason }: { reason: string }) {
  const notice = useRef<HTMLDivElement>(null);
  useEffect(() => notice.current?.focus(), [reason]);

  return (
    <div
      ref={notice}
      role="alert"
      tabIndex={-1}
      className="mb-6 rounded-lg border border-amber-400 bg-amber-50 p-4 text-amber-950"
    >
      <p className="font-semibold">{reason}</p>
      <p className="mt-1">Your last change wasn’t saved. Below is the guide as it is now.</p>
      <TypedTextKept />
    </div>
  );
}

function TypedTextKept() {
  const { review, typedText, goTo } = useReview();
  const unsaved = findUnsaved(typedText, review);
  if (!unsaved) return null;
  if (review.status === 'published') {
    return (
      <p className="mt-1">What you typed is kept. Click “Change this guide” to use it.</p>
    );
  }
  return (
    <Button
      type="button"
      variant="outline"
      className="mt-3 h-11 text-gray-900"
      onClick={() => goTo(unsaved)}
    >
      Go to what you typed
    </Button>
  );
}

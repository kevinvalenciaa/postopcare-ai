'use client';

import { useEffect, useRef } from 'react';
import { GuideReview } from '@/types/clinicGuide';
import { Button } from '@/components/ui/button';
import { DraftView } from './DraftView';
import { PublishedView } from './PublishedView';
import { ReviewProvider, useReview } from './ReviewContext';
import { GUIDE_HEADING } from './anchors';
import { findUnsaved } from './useTypedText';

export function GuideReviewView({ id, initial }: { id: string; initial: GuideReview }) {
  return (
    <ReviewProvider id={id} initial={initial}>
      <Guide />
    </ReviewProvider>
  );
}

function Guide() {
  const { review, refusal } = useReview();
  return (
    <>
      {refusal && <Refusal reason={refusal} />}
      <h1
        id={GUIDE_HEADING}
        tabIndex={-1}
        className="text-2xl font-bold text-balance wrap-anywhere sm:text-3xl"
      >
        {review.operationName}
      </h1>
      <p className="mt-2 text-gray-700">
        Save this page’s address. It is the only way back to this guide.
      </p>
      {review.status === 'draft' ? <DraftView /> : <PublishedView review={review} />}
    </>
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
  const { review, typedText, moveFocus } = useReview();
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
      onClick={() => moveFocus(unsaved.id)}
    >
      Go to what you typed
    </Button>
  );
}

'use client';

import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { approveGuide } from '@/lib/guideChanges';
import { primaryButtonClass } from '../buttonStyles';
import { useDraft } from './ReviewContext';
import { APPROVE_BAR, GUIDE_HEADING } from './anchors';
import { useSave } from './useSave';

/** Always in view: how many problems are left, and the button that they lock. */
export function ApproveBar() {
  const { review, raised } = useDraft();
  const [closeOlderLinks, setCloseOlderLinks] = useState(false);
  const { submit, isSaving, problem } = useSave({
    change: approveGuide(closeOlderLinks),
    focusAfter: () => GUIDE_HEADING,
  });
  const isLocked = review.problems.length > 0;

  return (
    <section
      id={APPROVE_BAR}
      tabIndex={-1}
      aria-label="Approve"
      data-bottom-bar
      className="sticky bottom-0 -mx-4 mt-8 border-t border-gray-300 bg-white px-4 py-3 shadow-[0_-2px_8px_rgb(0_0_0/0.08)] focus:outline-2 focus:-outline-offset-2 focus:outline-blue-700"
    >
      <div className="flex items-center justify-between gap-x-6 gap-y-3">
        <div role="status">
          <p className="font-semibold">{countLeft(review.problems.length)}</p>
          {raised.map(({ key, message }) => (
            <p key={key} className="text-sm wrap-anywhere text-red-800">
              New problem: {message}
            </p>
          ))}
        </div>
        <Button
          type="button"
          size="lg"
          className={`h-12 text-base ${primaryButtonClass}`}
          disabled={isLocked || isSaving}
          onClick={submit}
        >
          Approve
        </Button>
      </div>
      {!isLocked && (
        <div className="mt-2 space-y-2 text-sm text-gray-700">
          <p>
            This is a demo. The guide will be signed “Demo reviewer” and will say that no clinician
            reviewed it. After this, nobody can change this version.
          </p>
          {review.openVersion !== null && (
            <label className="flex items-start gap-2">
              <input
                type="checkbox"
                className="mt-0.5 h-5 w-5 shrink-0 accent-blue-700"
                checked={closeOlderLinks}
                onChange={(event) => setCloseOlderLinks(event.target.checked)}
              />
              Also close the links to older versions. Patients who open one are told to call you.
            </label>
          )}
        </div>
      )}
      {problem}
    </section>
  );
}

function countLeft(count: number): string {
  if (count === 0) return 'No problems left';
  return count === 1 ? '1 problem left' : `${count} problems left`;
}

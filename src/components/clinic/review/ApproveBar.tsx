'use client';

import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { approveGuide } from '@/lib/guideChanges';
import { primaryButtonClass } from '../buttonStyles';
import { useDraft } from './ReviewContext';
import { APPROVE_BAR, GUIDE_HEADING } from './anchors';
import { needsConfirming } from './drafted/tasks';
import { useSave } from './useSave';
import { findUnsaved } from './useTypedText';

const CLOSED_LINKS_NOTE = 'closed-links-note';

/** What is left to do, and the button that it locks. In view if the window has room. */
export function ApproveBar() {
  const { review, raised, wasUndone, typedText, stopApprovalAt } = useDraft();
  const [closeOlderLinks, setCloseOlderLinks] = useState(false);
  const { submit, isSaving, problem } = useSave({
    change: approveGuide(closeOlderLinks),
    focusAfter: () => GUIDE_HEADING,
  });
  const toConfirm = review.steps.filter(needsConfirming).length;
  const isLocked = review.problems.length > 0 || toConfirm > 0;

  function approve() {
    const unsaved = findUnsaved(typedText, review);
    if (unsaved) stopApprovalAt(unsaved);
    else submit();
  }

  return (
    <section
      id={APPROVE_BAR}
      tabIndex={-1}
      aria-label="Approve"
      data-bottom-bar
      className="-mx-4 mt-8 border-t border-gray-300 bg-white px-4 py-3 shadow-[0_-2px_8px_rgb(0_0_0/0.08)] focus:outline-2 focus:-outline-offset-2 focus:outline-blue-700 tall-window:sticky tall-window:bottom-0"
    >
      <div className="flex items-center justify-between gap-x-6 gap-y-3">
        <div role="status">
          <p className="font-semibold">{whatIsLeft(review.problems.length, toConfirm)}</p>
          {raised.map(({ key, message }) => (
            <p key={key} className="text-sm wrap-anywhere text-red-800">
              {wasUndone ? 'Undone. To settle' : 'New problem'}: {message}
            </p>
          ))}
        </div>
        <Button
          type="button"
          size="lg"
          className={`h-12 text-base ${primaryButtonClass}`}
          disabled={isLocked || isSaving}
          onClick={approve}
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
                aria-describedby={review.openLinksHaveOtherPhones ? CLOSED_LINKS_NOTE : undefined}
                onChange={(event) => setCloseOlderLinks(event.target.checked)}
              />
              Also close the links to older versions. Patients who open one are told to call you.
            </label>
          )}
          {review.openLinksHaveOtherPhones && (
            <p id={CLOSED_LINKS_NOTE} className="ml-7 font-medium text-amber-900">
              You changed the phone numbers. Older links that stay open keep the old ones.
            </p>
          )}
        </div>
      )}
      {problem}
    </section>
  );
}

function whatIsLeft(problems: number, topicsToConfirm: number): string {
  const problemsLeft = `${problems || 'No'} ${problems === 1 ? 'problem' : 'problems'} left`;
  if (topicsToConfirm === 0) return problemsLeft;
  return `${problemsLeft}, ${topicsToConfirm} ${topicsToConfirm === 1 ? 'topic' : 'topics'} to confirm`;
}

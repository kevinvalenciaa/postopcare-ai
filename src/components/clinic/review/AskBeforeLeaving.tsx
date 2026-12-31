'use client';

import { useEffect, useRef } from 'react';
import { Button } from '@/components/ui/button';
import { useHeldExits } from '@/lib/useHeldExits';
import { primaryButtonClass } from '../buttonStyles';
import { useReview } from './ReviewContext';
import { findUnsaved } from './useTypedText';

/** Asks before anyone leaves a page that has something typed on it and not saved. */
export function AskBeforeLeaving() {
  const { review, typedText, moveFocus } = useReview();
  const unsaved = findUnsaved(typedText, review);
  const { exit, stay } = useHeldExits(unsaved !== undefined);
  if (!exit || !unsaved) return null;

  function goBackToForm() {
    stay();
    if (unsaved) moveFocus(unsaved.id);
  }

  return (
    <LeaveQuestion unsavedName={unsaved.name} onStay={goBackToForm} onLeave={exit} />
  );
}

interface LeaveQuestionProps {
  unsavedName: string;
  onStay: () => void;
  onLeave: () => void;
}

function LeaveQuestion({ unsavedName, onStay, onLeave }: LeaveQuestionProps) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => dialog.current?.showModal(), []);

  return (
    <dialog
      ref={dialog}
      aria-labelledby="leave-heading"
      aria-describedby="leave-reason"
      className="m-auto w-[calc(100%-2rem)] max-w-md rounded-xl bg-white p-5 text-gray-900 shadow-xl backdrop:bg-black/50"
      onCancel={onStay}
    >
      <h2 id="leave-heading" className="text-lg font-semibold">
        Leave without saving?
      </h2>
      <p id="leave-reason" className="mt-2 text-gray-700">
        You haven’t saved {unsavedName}. If you leave this page, what you typed is lost.
      </p>
      <div className="mt-5 flex flex-wrap gap-3">
        <Button type="button" className={`h-11 ${primaryButtonClass}`} onClick={onStay}>
          Stay on this page
        </Button>
        <Button type="button" variant="outline" className="h-11" onClick={onLeave}>
          Leave without saving
        </Button>
      </div>
    </dialog>
  );
}

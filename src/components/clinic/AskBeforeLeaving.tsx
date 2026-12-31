'use client';

import { useEffect, useRef } from 'react';
import { Button } from '@/components/ui/button';
import { useHeldExits } from '@/lib/useHeldExits';
import { primaryButtonClass } from './buttonStyles';
import { LeaveQuestion } from './leaveQuestion';

interface AskBeforeLeavingProps {
  /** Without it, nobody is asked. */
  question: LeaveQuestion | undefined;
  /** For a page that takes the person to it. Otherwise the focus goes back to where it was. */
  onStay?: () => void;
}

/** Asks before anyone leaves a page that has something typed on it and not saved. */
export function AskBeforeLeaving({ question, onStay }: AskBeforeLeavingProps) {
  const { exit, stay } = useHeldExits(question !== undefined);
  if (!exit || !question) return null;

  function stayHere() {
    stay();
    onStay?.();
  }

  return <LeaveDialog question={question} onStay={stayHere} onLeave={exit} />;
}

interface LeaveDialogProps {
  question: LeaveQuestion;
  onStay: () => void;
  onLeave: () => void;
}

function LeaveDialog({ question, onStay, onLeave }: LeaveDialogProps) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => dialog.current?.showModal(), []);

  function close() {
    dialog.current?.close(); // gives the focus back, which taking it off the page doesn't
    onStay();
  }

  return (
    <dialog
      ref={dialog}
      aria-labelledby="leave-heading"
      aria-describedby="leave-reason"
      className="m-auto w-[calc(100%-2rem)] max-w-md rounded-xl bg-white p-5 text-gray-900 shadow-xl backdrop:bg-black/50"
      onCancel={close}
    >
      <h2 id="leave-heading" className="text-lg font-semibold">
        {question.title}
      </h2>
      {/* Live, because a guide that is being made can fail while this is open. */}
      <p id="leave-reason" aria-live="polite" className="mt-2 text-gray-700">
        {question.reason}
      </p>
      <div className="mt-5 flex flex-wrap gap-3">
        <Button type="button" className={`h-11 ${primaryButtonClass}`} onClick={close}>
          Stay on this page
        </Button>
        <Button type="button" variant="outline" className="h-11" onClick={onLeave}>
          {question.leaveLabel}
        </Button>
      </div>
    </dialog>
  );
}

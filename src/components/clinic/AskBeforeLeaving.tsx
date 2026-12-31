'use client';

import { useEffect, useRef } from 'react';
import { Button } from '@/components/ui/button';
import { useHeldExits } from '@/lib/useHeldExits';
import { primaryButtonClass } from './buttonStyles';

interface AskBeforeLeavingProps {
  /** What isn't saved, as in "You haven't saved line 6". Without it, nobody is asked. */
  unsavedName: string | undefined;
  /** For a page that takes the person to it. Otherwise the focus goes back to where it was. */
  onStay?: () => void;
}

/** Asks before anyone leaves a page that has something typed on it and not saved. */
export function AskBeforeLeaving({ unsavedName, onStay }: AskBeforeLeavingProps) {
  const { exit, stay } = useHeldExits(unsavedName !== undefined);
  if (!exit || !unsavedName) return null;

  function stayHere() {
    stay();
    onStay?.();
  }

  return <LeaveQuestion unsavedName={unsavedName} onStay={stayHere} onLeave={exit} />;
}

interface LeaveQuestionProps {
  unsavedName: string;
  onStay: () => void;
  onLeave: () => void;
}

function LeaveQuestion({ unsavedName, onStay, onLeave }: LeaveQuestionProps) {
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
        Leave without saving?
      </h2>
      <p id="leave-reason" className="mt-2 text-gray-700">
        You haven’t saved {unsavedName}. If you leave this page, what you typed is lost.
      </p>
      <div className="mt-5 flex flex-wrap gap-3">
        <Button type="button" className={`h-11 ${primaryButtonClass}`} onClick={close}>
          Stay on this page
        </Button>
        <Button type="button" variant="outline" className="h-11" onClick={onLeave}>
          Leave without saving
        </Button>
      </div>
    </dialog>
  );
}

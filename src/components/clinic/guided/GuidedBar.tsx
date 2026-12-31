'use client';

import { X } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { closeGuidedExample, GuidePlace, useIsGuided } from '@/lib/guidedExample';
import { LAST_STEP, StepName, STEPS } from './steps';

interface GuidedBarProps {
  place: GuidePlace;
  step: StepName;
  className?: string;
  /** Where to go from here, if the page itself has no way on. */
  children?: React.ReactNode;
}

/** Only for whoever started the guided example, until they close it. It keeps nothing from working. */
export function GuidedBar({ place, step, className = '', children }: GuidedBarProps) {
  const isGuided = useIsGuided(place);
  if (!isGuided) return null;
  const { number, title, sentence } = STEPS[step];
  return (
    <section
      aria-label="Guided example"
      className={`bg-blue-950 px-4 text-sm text-white print:hidden ${className}`}
    >
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-3">
        <p role="status" className="py-2">
          <strong className="font-semibold">
            Step {number} of {LAST_STEP}: {title}.
          </strong>{' '}
          {sentence}
        </p>
        <div className="flex shrink-0 items-center gap-1">
          {children}
          <Button
            type="button"
            variant="ghost"
            size="icon"
            className="h-11 w-11 hover:bg-blue-900 hover:text-white"
            aria-label="Close the guided example"
            onClick={close}
          >
            <X aria-hidden />
          </Button>
        </div>
      </div>
    </section>
  );
}

/** The button goes with the bar, so the focus has to go somewhere. */
function close() {
  closeGuidedExample();
  const main = document.querySelector('main');
  if (!main) return;
  main.tabIndex = -1;
  main.focus({ preventScroll: true });
}

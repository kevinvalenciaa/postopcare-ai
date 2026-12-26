'use client';

import { Button } from '@/components/ui/button';
import { GuideChange } from '@/lib/guideChanges';
import { cn } from '@/lib/utils';
import { FocusAfter } from './ReviewContext';
import { useSave } from './useSave';

interface ChangeButtonProps extends React.ComponentProps<typeof Button> {
  change: GuideChange;
  focusAfter: FocusAfter;
}

/** A button that makes one change to the guide. */
export function ChangeButton({ change, focusAfter, className, ...props }: ChangeButtonProps) {
  const { submit, isSaving, problem } = useSave({ change, focusAfter });
  return (
    <>
      <Button
        type="button"
        variant="outline"
        className={cn('h-auto min-h-11 whitespace-normal', className)}
        disabled={isSaving}
        onClick={submit}
        {...props}
      />
      <div className="basis-full empty:hidden">{problem}</div>
    </>
  );
}

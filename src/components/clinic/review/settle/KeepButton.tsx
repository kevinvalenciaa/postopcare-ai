import { keepProblem } from '@/lib/guideChanges';
import { Problem } from '@/types/clinicGuide';
import { primaryButtonClass } from '../../buttonStyles';
import { ChangeButton } from '../ChangeButton';
import { useDraft } from '../ReviewContext';
import { KEEP_LABELS } from '../labels';

const PRIMARY = { variant: 'default', className: primaryButtonClass } as const;

/** Settles a problem without a change. Some problems have no such button. */
export function KeepButton({ problem }: { problem: Problem }) {
  const { focusOnNextProblem } = useDraft();
  if (!problem.keepAs) return null;
  return (
    <ChangeButton
      {...(problem.keepAs === 'own_rule' && PRIMARY)}
      change={keepProblem(problem.key)}
      focusAfter={focusOnNextProblem}
    >
      {KEEP_LABELS[problem.keepAs]}
    </ChangeButton>
  );
}

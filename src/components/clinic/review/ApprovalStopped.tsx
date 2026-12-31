import { useDraft } from './ReviewContext';
import { findUnsaved } from './useTypedText';

interface ApprovalStoppedProps {
  formId: string;
  /** What to do about it, if the form has no "Save" and "Cancel". */
  children?: React.ReactNode;
}

/** Says in an open form that it is why the guide wasn't approved. */
export function ApprovalStopped({ formId, children }: ApprovalStoppedProps) {
  const { review, typedText } = useDraft();
  const unsaved = findUnsaved(typedText, review);
  if (typedText.stoppedAt !== formId || unsaved?.id !== formId) return null;
  return (
    <p
      role="alert"
      className="mb-4 rounded-lg border border-amber-400 bg-amber-50 p-3 text-amber-950"
    >
      The guide isn’t approved yet. {children ?? `Save or cancel ${unsaved.name} first.`}
    </p>
  );
}

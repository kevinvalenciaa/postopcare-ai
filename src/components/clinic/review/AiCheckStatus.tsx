import { Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { loadStartOptions } from '@/lib/clinicApi';
import { checkWithAi } from '@/lib/guideChanges';
import { AiCheck } from '@/types/clinicGuide';
import { useLoaded } from '../start/useLoaded';
import { useDraft } from './ReviewContext';
import { AI_CHECK } from './anchors';
import { useSave } from './useSave';

/** Whether an AI model has checked the guide as it is now, and a button to do it again. */
export function AiCheckStatus() {
  const { aiCheck, drafting, isLiveAiLimited } = useDraft().review;
  const isUpToDate = aiCheck.outcome === 'done' && aiCheck.changedLines === 0;
  const Check = isLiveAiLimited ? LimitedCheckButton : CheckButton;

  return (
    <section
      id={AI_CHECK}
      tabIndex={-1}
      aria-label="AI check"
      className="mt-3 flex scroll-mt-4 flex-wrap items-center gap-x-4 gap-y-2 rounded-lg border bg-white px-4 py-3 text-sm text-gray-900 focus:outline-2 focus:outline-blue-700"
    >
      <p className="min-w-48 flex-1">
        <span className="font-semibold">{headlineOf(aiCheck)}</span>{' '}
        {aiCheck.outcome === 'done'
          ? `It compared each line with ${drafting ? 'its source' : 'your sheet'} and with the other lines. It doesn’t judge medical advice, and it can be wrong.`
          : 'Only the app’s own rules have checked this guide.'}
      </p>
      {aiCheck.canRun && !isUpToDate && (
        <Check label={aiCheck.outcome === 'done' ? 'Check again' : 'Check with AI'} />
      )}
    </section>
  );
}

/** Asks for the limit itself: the review comes from the page's server, not from this visitor. */
function LimitedCheckButton({ label }: { label: string }) {
  const { value: options, failure } = useLoaded(loadStartOptions);
  if (options?.limit) return <p className="basis-full text-gray-700">{options.limit.reason}</p>;
  if (!options && !failure) return null;
  return <CheckButton label={label} />;
}

function CheckButton({ label }: { label: string }) {
  const { submit, isSaving, problem } = useSave({
    change: checkWithAi(),
    failureTitle: 'The AI check didn’t run',
    focusAfter: () => AI_CHECK,
  });
  return (
    <>
      <Button
        type="button"
        variant="outline"
        className="h-11"
        disabled={isSaving}
        onClick={submit}
      >
        {isSaving && <Loader2 className="animate-spin" aria-hidden />}
        {label}
      </Button>
      {isSaving && (
        <p role="status" className="basis-full text-gray-700">
          Checking. This usually takes less than half a minute.
        </p>
      )}
      <div className="basis-full empty:hidden">{problem}</div>
    </>
  );
}

function headlineOf({ outcome, changedLines, canRun }: AiCheck): string {
  if (outcome === 'done') {
    if (changedLines === 0) return 'AI checked every line.';
    return `AI hasn’t checked ${changedLines === 1 ? '1 new or changed line' : `${changedLines} new or changed lines`}.`;
  }
  if (!canRun) return 'The AI check didn’t run: the app has no OpenAI key.';
  if (outcome === 'too_slow') return 'The AI check didn’t run: the model took too long.';
  if (outcome === 'failed') return 'The AI check didn’t run: the AI service had a problem.';
  return 'No AI has checked this guide.';
}

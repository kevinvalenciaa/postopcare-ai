import { longDate } from '@/lib/longDate';
import { TestRun } from '@/types/testResults';
import { Panel } from '../Panel';

interface TestSectionProps {
  id: string;
  title: string;
  run?: TestRun;
  children: React.ReactNode;
}

/** One test: what and how, the result, what it missed, and how to repeat it. */
export function TestSection({ id, title, run, children }: TestSectionProps) {
  const headingId = `${id}-heading`;
  return (
    <Panel id={id} aria-labelledby={headingId} className="space-y-4">
      <h2 id={headingId} className="text-xl font-semibold text-balance">
        {title}
      </h2>
      {children}
      {run && <HowToRepeat run={run} />}
    </Panel>
  );
}

export function HowToRepeat({ run }: { run: TestRun }) {
  return (
    <p className="border-t pt-3 text-sm text-gray-700">
      {longDate(run.date)}, {run.model}. Repeat it from <code>src/backend</code>:{' '}
      <code className="rounded bg-gray-100 px-1.5 py-0.5 wrap-anywhere">{run.command}</code>
    </p>
  );
}

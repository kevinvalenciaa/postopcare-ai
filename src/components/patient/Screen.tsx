import { ChevronLeft } from 'lucide-react';

export type ScreenId = 'today' | 'help' | 'guide';

interface ScreenProps {
  id: ScreenId;
  children: React.ReactNode;
}

/** patient-guide.css shows one screen at a time. The first one opens by default. */
export function Screen({ id, children }: ScreenProps) {
  return (
    <section
      id={id}
      aria-labelledby={screenTitleId(id)}
      tabIndex={-1}
      className="patient-screen space-y-4 py-4 outline-none"
    >
      {children}
    </section>
  );
}

export function screenTitleId(id: ScreenId): string {
  return `${id}-title`;
}

export function ScreenTitle({ id, children }: { id: ScreenId; children: string }) {
  return (
    <div>
      <a
        href="#today"
        className="-ml-1 inline-flex min-h-11 items-center gap-1 font-medium text-blue-700 hover:underline"
      >
        <ChevronLeft className="h-5 w-5" aria-hidden />
        Back to today
      </a>
      <h1 id={screenTitleId(id)} className="text-2xl font-bold text-gray-900">
        {children}
      </h1>
    </div>
  );
}

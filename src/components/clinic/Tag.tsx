export type Tone = 'red' | 'amber' | 'green' | 'gray' | 'violet' | 'blue';

const TONE_CLASSES: Record<Tone, string> = {
  red: 'bg-red-100 text-red-900',
  amber: 'bg-amber-100 text-amber-900',
  green: 'bg-green-100 text-green-900',
  gray: 'bg-gray-200 text-gray-900',
  violet: 'bg-violet-100 text-violet-900',
  blue: 'bg-blue-100 text-blue-900',
};

export function Tag({ tone, children }: { tone: Tone; children: React.ReactNode }) {
  return (
    <span className={`rounded-md px-2 py-0.5 text-sm font-medium ${TONE_CLASSES[tone]}`}>
      {children}
    </span>
  );
}

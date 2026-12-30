import { KeyRound } from 'lucide-react';

export function ModelIsOff() {
  return (
    <p
      role="note"
      className="flex items-start gap-3 rounded-lg border border-amber-400 bg-amber-50 p-4 text-amber-950"
    >
      <KeyRound className="mt-0.5 h-5 w-5 shrink-0" aria-hidden />
      <span>
        <strong className="font-semibold">Drafting and pasting are off,</strong> because this app has
        no OpenAI key. An AI model drafts a guide and sorts a pasted sheet, and the key lets the app
        use it. The search, finished guides and the sample sheet work without one.
      </span>
    </p>
  );
}

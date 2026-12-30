import { MarkedText } from './MarkedText';

interface SheetQuoteProps {
  text: string;
  /** Words to mark. */
  words?: string | null;
}

/** Rows of the clinic's own sheet, as they were pasted. */
export function SheetQuote({ text, words = null }: SheetQuoteProps) {
  return (
    <blockquote className="rounded-lg bg-gray-100 p-3 whitespace-pre-line wrap-anywhere">
      <MarkedText text={text} words={words} />
    </blockquote>
  );
}

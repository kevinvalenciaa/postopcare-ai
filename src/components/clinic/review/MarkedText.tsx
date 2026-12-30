interface MarkedTextProps {
  text: string;
  /** Exact words from the text. Null, or words that aren't in it, mark nothing. */
  words: string | null;
}

/** A text with some of its words marked. */
export function MarkedText({ text, words }: MarkedTextProps) {
  const start = words ? text.indexOf(words) : -1;
  if (!words || start === -1) return text;
  return (
    <>
      {text.slice(0, start)}
      <mark className="rounded-sm bg-yellow-200 text-inherit">{words}</mark>
      {text.slice(start + words.length)}
    </>
  );
}

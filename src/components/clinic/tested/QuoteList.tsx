export interface Quote {
  surgery: string;
  lines: string[];
  note?: React.ReactNode;
}

/** The lines of made-up guides, word for word. */
export function QuoteList({ quotes }: { quotes: Quote[] }) {
  return (
    <ul className="space-y-3">
      {quotes.map(({ surgery, lines, note }, position) => (
        <li key={position} className="border-l-4 border-gray-300 pl-3">
          <p className="text-sm text-gray-700">{surgery}</p>
          {lines.map((line) => (
            <blockquote key={line} className="whitespace-pre-line wrap-anywhere">
              “{line}”
            </blockquote>
          ))}
          {note && <p className="mt-1 text-sm text-gray-700">{note}</p>}
        </li>
      ))}
    </ul>
  );
}

/** For a list that is long and less important, closed at first. */
export function MoreQuotes({ title, quotes }: { title: string; quotes: Quote[] }) {
  if (quotes.length === 0) return null;
  return (
    <details>
      <summary className="cursor-pointer py-1 font-medium text-blue-800">{title}</summary>
      <div className="mt-3">
        <QuoteList quotes={quotes} />
      </div>
    </details>
  );
}

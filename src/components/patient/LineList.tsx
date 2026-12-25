import { whenLabel } from '@/lib/guideDays';
import { GuideLine } from '@/types/patientGuide';

interface LineListProps {
  lines: GuideLine[];
  /** The days to show with a line, or null for none. */
  daysOf?: (line: GuideLine) => string | null;
}

export function LineList({ lines, daysOf = whenLabel }: LineListProps) {
  return (
    <ul className="list-disc space-y-1.5 pl-5 text-gray-900 marker:text-gray-400 print:space-y-0.5">
      {lines.map((line, index) => {
        const days = daysOf(line);
        return (
          <li key={index} className="break-inside-avoid">
            {line.condition && <strong className="font-semibold">{line.condition} </strong>}
            <span className="whitespace-pre-line wrap-anywhere">{line.text}</span>{' '}
            {days && (
              <span className="block text-sm text-gray-600 print:inline print:text-[1em] print:before:content-['('] print:after:content-[')']">
                {days}
              </span>
            )}
          </li>
        );
      })}
    </ul>
  );
}

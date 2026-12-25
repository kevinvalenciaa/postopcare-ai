import { whenLabel } from '@/lib/guideDays';
import { GuideLine } from '@/types/patientGuide';

/** Lines for one moment, so when each applies is already clear. */
export function LineList({ lines }: { lines: GuideLine[] }) {
  return (
    <Bullets>
      {lines.map((line, index) => (
        <li key={index}>
          <LineText line={line} />
        </li>
      ))}
    </Bullets>
  );
}

/** Lines from the whole guide, each with the days it applies. */
export function DatedLineList({ lines }: { lines: GuideLine[] }) {
  return (
    <Bullets>
      {lines.map((line, index) => {
        const when = whenLabel(line);
        return (
          <li key={index}>
            <LineText line={line} />{' '}
            {when && (
              <span className="block text-sm text-gray-600 print:inline print:text-[1em] print:before:content-['('] print:after:content-[')']">
                {when}
              </span>
            )}
          </li>
        );
      })}
    </Bullets>
  );
}

function Bullets({ children }: { children: React.ReactNode }) {
  return (
    <ul className="list-disc space-y-1.5 pl-5 text-gray-900 marker:text-gray-400 print:space-y-0.5">
      {children}
    </ul>
  );
}

function LineText({ line }: { line: GuideLine }) {
  return (
    <>
      {line.condition && <strong className="font-semibold">{line.condition} </strong>}
      <span className="whitespace-pre-line wrap-anywhere">{line.text}</span>
    </>
  );
}

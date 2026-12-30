import { Panel } from '../Panel';

export function LeftOutPanel({ leftOut }: { leftOut: string[] }) {
  if (leftOut.length === 0) return null;
  return (
    <Panel aria-labelledby="left-out-heading">
      <h2 id="left-out-heading" className="text-lg font-semibold">
        Left out of the guide
      </h2>
      <p className="mt-1 text-sm text-gray-700">
        These parts of your sheet are in no line. Check that no advice is among them.
      </p>
      <ul className="mt-3 list-disc space-y-1 pl-5">
        {leftOut.map((text, index) => (
          <li key={index} className="wrap-anywhere">
            {text}
          </li>
        ))}
      </ul>
    </Panel>
  );
}

import { OpenGuide } from '@/types/patientGuide';

export function WhoMadeThis({ guide }: { guide: OpenGuide }) {
  const role = guide.signedByRole && ` (${guide.signedByRole})`;
  return (
    <div className="space-y-2 text-sm text-gray-700 print:space-y-1 print:text-[9pt]">
      <p>
        {guide.isDemo ? 'Signed' : 'Approved'} by {guide.signedByName}
        {role} on {longDate(guide.signedOn)}. Version {guide.versionNumber}.
      </p>
      {guide.credits.length > 0 && (
        <>
          <h3 className="font-semibold text-gray-900">Sources and credits</h3>
          <ul className="list-disc space-y-1 pl-5 marker:text-gray-400 print:space-y-0">
            {guide.credits.map((credit) => (
              <li key={credit} className="wrap-anywhere">
                {credit}
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}

function longDate(isoDate: string): string {
  // The API sends a date with no time. Reading it as UTC keeps it on the same day everywhere.
  return new Date(isoDate).toLocaleDateString('en-US', { dateStyle: 'long', timeZone: 'UTC' });
}

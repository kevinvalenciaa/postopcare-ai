/** Staff would otherwise take the copy for the one they fitted. */
export function UnknownCodeNotice({ versionNumber }: { versionNumber: number }) {
  return (
    <div
      role="alert"
      className="mt-4 rounded-lg border border-amber-400 bg-amber-50 p-4 text-amber-950"
    >
      <p className="font-semibold">This address has no choices for version {versionNumber}</p>
      <p className="mt-1">
        It was made for another version, or it is damaged. This copy has every line of the guide, so
        fit it to the patient again.
      </p>
    </div>
  );
}

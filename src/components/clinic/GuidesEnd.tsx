/** In the public demo, where someone makes a guide. Elsewhere the API gives no hours. */
export function GuidesEnd({ afterHours }: { afterHours: number | null }) {
  if (!afterHours) return null;
  return (
    <p className="mt-3 text-sm text-gray-700">
      This is a public demo: a guide ends after {afterHours} hours.
    </p>
  );
}

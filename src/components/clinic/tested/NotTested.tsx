const HEADING = 'not-tested';

/** First on the page, because it matters more than any number below. */
export function NotTested() {
  return (
    <section
      aria-labelledby={HEADING}
      className="rounded-xl border border-amber-300 bg-amber-50 p-5 text-amber-950"
    >
      <h2 id={HEADING} className="text-lg font-semibold">
        What nobody has tested yet
      </h2>
      <ul className="mt-2 list-disc space-y-1 pl-5">
        <li>No clinician has reviewed any guide.</li>
        <li>No clinic has used the app.</li>
        <li>No sheet came from a real clinic. All of them are made up.</li>
        <li>
          Nobody has tried a real phone, a real printer, a screen reader or a browser other than
          Chromium.
        </li>
        <li>
          Nobody medical has checked the test texts, the right answers or what we count as a
          mistake.
        </li>
      </ul>
    </section>
  );
}

import { Button } from '@/components/ui/button';
import { Problem } from '@/types/clinicGuide';
import { useDraft } from './ReviewContext';
import { PHONE_FORM } from './anchors';
import { phonesOf } from './useTypedText';

/** While such a problem is open, it shows the form for the clinic's numbers itself. */
export function isAboutPhones(problem: Problem | undefined): boolean {
  return problem?.missing === 'phone_numbers' || problem?.kind === 'other_number';
}

/** The clinic's two numbers, with a button that opens their form. */
export function PhonesToRead() {
  const { review, typedText, moveFocus } = useDraft();
  const phones = phonesOf(review);

  return (
    <div className="flex flex-wrap items-center justify-between gap-2 text-sm text-gray-700">
      <dl>
        <Phone label="Daytime phone" number={phones.daytimePhone} />
        <Phone label="After-hours phone" number={phones.afterHoursPhone} />
      </dl>
      <Button
        type="button"
        variant="outline"
        className="h-11"
        onClick={() => {
          typedText.typePhones(phones, {});
          moveFocus(PHONE_FORM);
        }}
      >
        Change the numbers
      </Button>
    </div>
  );
}

function Phone({ label, number }: { label: string; number: string }) {
  return (
    <div className="flex flex-wrap gap-x-1">
      <dt>{label}:</dt>
      <dd>{number || 'not given'}</dd>
    </div>
  );
}

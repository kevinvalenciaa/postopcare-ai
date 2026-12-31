import { createSampleGuide } from '@/lib/clinicApi';
import { startGuidedExample } from '@/lib/guidedExample';
import { NewGuideButton } from './NewGuideButton';

export function SampleButton() {
  return (
    <NewGuideButton create={startSample} failureTitle="We couldn’t open the sample">
      Try the sample sheet
    </NewGuideButton>
  );
}

async function startSample() {
  const guide = await createSampleGuide();
  startGuidedExample(guide.id);
  return guide;
}

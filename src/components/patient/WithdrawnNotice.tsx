import { dialLink } from '@/lib/phone';
import { WithdrawnGuide } from '@/types/patientGuide';
import { DemoBanner } from './DemoBanner';
import { MessagePage } from './MessagePage';

export function WithdrawnNotice({ guide }: { guide: WithdrawnGuide }) {
  return (
    <MessagePage banner={guide.isDemo && <DemoBanner />}>
      Your clinic has changed this guide. Call{' '}
      <PhoneNumber phone={guide.daytimePhone} isDemo={guide.isDemo} />.
      <span className="mt-3 block text-base font-normal text-gray-700">
        After hours, call <PhoneNumber phone={guide.afterHoursPhone} isDemo={guide.isDemo} />. In an
        emergency, call 911.
      </span>
    </MessagePage>
  );
}

function PhoneNumber({ phone, isDemo }: { phone: string; isDemo: boolean }) {
  const link = isDemo ? null : dialLink(phone);
  if (!link) return <span className="whitespace-nowrap">{phone}</span>;
  return (
    <a href={link} className="whitespace-nowrap text-blue-700 underline">
      {phone}
    </a>
  );
}

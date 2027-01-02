import { cn } from '@/lib/utils';
import { GuideLine, OpenGuide } from '@/types/patientGuide';
import { CallButton, DEMO_CALL_NOTE_ID } from './CallButton';
import { FullGuideLink } from './FullGuideLink';
import { IconHeading } from './IconHeading';
import { LineList } from './LineList';
import { Screen, ScreenTitle } from './Screen';
import { GROUPS, linesInGroup } from './groups';

const LEVEL_STYLES = {
  call_911: { card: 'border-red-300 bg-red-50', icon: 'bg-red-700 text-white' },
  call_clinic: { card: 'border-amber-300 bg-amber-50', icon: 'bg-amber-700 text-white' },
  normal: { card: 'border-green-300 bg-green-50', icon: 'bg-green-700 text-white' },
};

export function GetHelpScreen({ guide }: { guide: OpenGuide }) {
  const { isDemo, daytimePhone, afterHoursPhone, lines } = guide;
  const normalLines = linesInGroup('normal', lines);
  return (
    <Screen id="help">
      <ScreenTitle id="help">Get help</ScreenTitle>
      <HelpLevel level="call_911" lines={linesInGroup('call_911', lines)}>
        <CallButton
          phone="911"
          isDemo={isDemo}
          className="bg-red-700 text-lg font-bold text-white"
        >
          Call 911
        </CallButton>
      </HelpLevel>
      <HelpLevel level="call_clinic" lines={linesInGroup('call_clinic', lines)}>
        <ClinicCallButton label="Daytime" phone={daytimePhone} isDemo={isDemo} />
        <ClinicCallButton label="After hours" phone={afterHoursPhone} isDemo={isDemo} />
      </HelpLevel>
      {normalLines.length > 0 && <HelpLevel level="normal" lines={normalLines} />}
      <p className="text-gray-700">
        This page doesn’t alert your clinic. You need to call.
        {isDemo && <span id={DEMO_CALL_NOTE_ID}> Call buttons don’t dial in this demo.</span>}
      </p>
      <div className="flex">
        <FullGuideLink />
      </div>
    </Screen>
  );
}

interface HelpLevelProps {
  level: keyof typeof LEVEL_STYLES;
  lines: GuideLine[];
  /** Call buttons, if this level has any. */
  children?: React.ReactNode;
}

function HelpLevel({ level, lines, children }: HelpLevelProps) {
  const { title, icon } = GROUPS[level];
  const styles = LEVEL_STYLES[level];
  const endsWithLink = Boolean(lines.at(-1)?.quotedFrom?.link);
  return (
    <div className={cn('rounded-xl border-2 p-4 sm:p-5', styles.card)}>
      <IconHeading as="h2" icon={icon} iconClass={styles.icon}>
        {title}
      </IconHeading>
      {lines.length > 0 && <LineList lines={lines} />}
      {children && (
        // A finger that aims at the link must not call someone.
        <div className={cn('mt-4 flex flex-wrap gap-3', endsWithLink && 'mt-12')}>{children}</div>
      )}
    </div>
  );
}

interface ClinicCallButtonProps {
  label: string;
  phone: string;
  isDemo: boolean;
}

function ClinicCallButton({ label, phone, isDemo }: ClinicCallButtonProps) {
  return (
    <CallButton
      phone={phone}
      isDemo={isDemo}
      className="border border-gray-500 bg-white text-gray-900"
    >
      <span className="text-sm">{label}</span>
      <span className="text-lg font-bold wrap-anywhere">{phone}</span>
    </CallButton>
  );
}

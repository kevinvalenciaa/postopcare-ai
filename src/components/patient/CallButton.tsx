import { dialLink } from '@/lib/phone';
import { cn } from '@/lib/utils';

export const DEMO_CALL_NOTE_ID = 'demo-call-note';

interface CallButtonProps {
  phone: string;
  isDemo: boolean;
  className: string;
  children: React.ReactNode;
}

export function CallButton({ phone, isDemo, className, children }: CallButtonProps) {
  const link = isDemo ? null : dialLink(phone);
  const buttonClass = cn(
    'flex min-h-12 flex-1 flex-col items-center justify-center rounded-lg px-4 py-2 text-center',
    className
  );
  if (link) {
    return (
      <a href={link} className={buttonClass}>
        {children}
      </a>
    );
  }
  return (
    <button
      type="button"
      aria-disabled="true"
      aria-describedby={isDemo ? DEMO_CALL_NOTE_ID : undefined}
      className={cn(buttonClass, 'cursor-not-allowed')}
    >
      {children}
    </button>
  );
}

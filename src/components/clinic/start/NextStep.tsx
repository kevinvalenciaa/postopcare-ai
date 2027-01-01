import Link from 'next/link';
import { Button } from '@/components/ui/button';
import { primaryButtonClass } from '../buttonStyles';

const LOOKS = {
  main: { className: `h-12 text-base ${primaryButtonClass}` },
  other: { variant: 'outline', className: 'h-12 text-base' },
} as const;

interface NextStepProps {
  href: string;
  look?: keyof typeof LOOKS;
  /** Off without a key or at a limit. The page says why at its top. */
  isOff?: boolean;
  onGo?: () => void;
  children: React.ReactNode;
}

export function NextStep({ href, look = 'main', isOff = false, onGo, children }: NextStepProps) {
  if (isOff) {
    return (
      <Button type="button" size="lg" {...LOOKS[look]} disabled>
        {children}
      </Button>
    );
  }
  return (
    <Button asChild size="lg" {...LOOKS[look]}>
      <Link href={href} onClick={onGo}>
        {children}
      </Link>
    </Button>
  );
}

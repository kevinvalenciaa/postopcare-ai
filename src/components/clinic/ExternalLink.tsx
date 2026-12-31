import { cn } from '@/lib/utils';

interface ExternalLinkProps {
  href: string;
  className?: string;
  children: React.ReactNode;
}

/** On paper it is plain text. */
export function ExternalLink({ href, className, children }: ExternalLinkProps) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noreferrer"
      className={cn('text-blue-800 underline print:text-inherit print:no-underline', className)}
    >
      {children}
    </a>
  );
}

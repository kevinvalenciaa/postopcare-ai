import { ReactNode } from 'react';

interface GoesOnBelowHeadingProps {
  heading: ReactNode;
  children: ReactNode;
}

/**
 * On paper it can go on on the next page, and its heading is printed there again: "drive" must
 * never stand there without its "Do not:". It is a table header, because browsers repeat those.
 */
export function GoesOnBelowHeading({ heading, children }: GoesOnBelowHeadingProps) {
  return (
    <div className="print:table print:w-full">
      <div className="print:table-header-group print:break-inside-avoid print:break-after-avoid">
        {heading}
      </div>
      {children}
    </div>
  );
}

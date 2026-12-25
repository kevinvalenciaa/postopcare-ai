const NUMBER_WITH_OPTIONAL_EXTENSION = /^([\d\s()+.\-]+?)(?:\s*(?:ext\.?|extension|x)\s*(\d+))?$/i;

/** A link that dials the number, or null when the text isn't clearly one phone number. */
export function dialLink(phone: string): string | null {
  const match = NUMBER_WITH_OPTIONAL_EXTENSION.exec(phone.trim());
  if (!match) return null;
  const [, number, extension] = match;
  const digits = number.replace(/[^\d+]/g, '');
  return extension ? `tel:${digits},${extension}` : `tel:${digits}`;
}

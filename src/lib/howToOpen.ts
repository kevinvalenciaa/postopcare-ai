/** An address that means "this same device" wherever it is opened. */
const OWN_ADDRESS = /^https?:\/\/(localhost|127\.0\.0\.1|\[::1\])(:|\/|$)/i;

/** What to say beside the QR code of a guide. */
export function howToOpen(patientUrl: string): string {
  if (OWN_ADDRESS.test(patientUrl)) {
    return `This code only works once phones can reach this app. For now, open ${patientUrl} on the computer that runs it.`;
  }
  return `Scan the code to open this guide on your phone, or go to ${patientUrl}`;
}

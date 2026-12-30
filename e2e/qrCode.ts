import { Locator } from '@playwright/test';
import jsQR from 'jsqr';

/** What a phone's camera reads from the code as it is on the screen, or on paper. */
export async function readQrCode(code: Locator) {
  const screenshot = (await code.screenshot()).toString('base64');
  const { pixels, width, height } = await code.evaluate(async (_element, png) => {
    const image = new Image();
    image.src = `data:image/png;base64,${png}`;
    await image.decode();
    const canvas = document.createElement('canvas');
    canvas.width = image.width;
    canvas.height = image.height;
    const context = canvas.getContext('2d')!;
    context.drawImage(image, 0, 0);
    const { data } = context.getImageData(0, 0, image.width, image.height);
    return { pixels: Array.from(data), width: image.width, height: image.height };
  }, screenshot);
  return jsQR(new Uint8ClampedArray(pixels), width, height)?.data;
}

(() => {
  const CAMERA = 'CP-E25A';
  const SITE = 'https://web.ezykam.com';
  const selectedCamera = () =>
    document.querySelector('.ant-tree-node-selected')?.innerText.trim();

  const playing = [...document.querySelectorAll('video')]
    .filter((v) => v.videoWidth && !v.paused);
  if (location.origin !== SITE || playing.length !== 1 || selectedCamera() !== CAMERA) {
    throw Error(
      `Select ${CAMERA} alone and start playback first. ` +
      'If it is already playing, the ezyKam+ page layout may have changed.'
    );
  }

  window.stopE25?.();

  const video = playing[0];
  const source = video.srcObject;
  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d');
  let active = true;
  let timer;
  let request;
  let failures = 0;
  let lastTime = -1;

  const button = document.createElement('button');
  button.textContent = 'Connecting • Stop local feed';
  button.style.cssText =
    'position:fixed;right:15px;bottom:15px;background:#143342;color:white;' +
    'border:1px solid teal;border-radius:8px;padding:12px;z-index:2147483647';
  document.body.append(button);

  const end = () => {
    active = false;
    clearTimeout(timer);
    request?.abort();
    button.remove();
  };
  button.onclick = window.stopE25 = end;

  const stillValid = () =>
    active &&
    video.isConnected &&
    video.srcObject === source &&
    selectedCamera() === CAMERA;

  async function send() {
    if (!stillValid()) return end();
    const started = performance.now();
    let delay = 125;
    let timeout;
    try {
      if (video.readyState < 2 || video.paused || video.currentTime === lastTime) {
        delay = 250;
        return;
      }
      const frameTime = video.currentTime;
      if (canvas.width !== video.videoWidth) canvas.width = video.videoWidth;
      if (canvas.height !== video.videoHeight) canvas.height = video.videoHeight;
      ctx.drawImage(video, 0, 0);
      const blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/jpeg', 0.83));
      if (!stillValid()) return end();
      request = new AbortController();
      timeout = setTimeout(() => request.abort(), 5000);
      if (!blob) throw Error('No JPEG');
      const response = await fetch('URLHERE', {
        method: 'POST',
        body: blob,
        signal: request.signal,
        credentials: 'omit',
        redirect: 'error',
        referrerPolicy: 'no-referrer',
      });
      if (response.status === 403 || response.status === 404) {
        console.error('Copy the current bridge from the new viewer');
        return end();
      }
      if (!response.ok) throw Error('Upload failed ' + response.status);
      lastTime = frameTime;
      failures = 0;
      button.textContent = 'Live • Stop local feed';
    } catch (error) {
      if (!active) return;
      if (!failures) console.warn('Camera bridge will retry', error);
      delay = Math.min(15000, 1000 * 2 ** Math.min(failures++, 4));
      button.textContent = 'Retry in ' + delay / 1000 + 's • Stop local feed';
    } finally {
      clearTimeout(timeout);
      if (active) {
        timer = setTimeout(
          send,
          failures ? delay : Math.max(20, delay - (performance.now() - started))
        );
      }
    }
  }

  send();
})();

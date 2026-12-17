# CP-E25A local video bridge

Use a live CP Plus CP-E25A feed in VLC or Python while it plays in the signed-in ezyKam+ web client. A small Python server keeps the latest JPEG in memory and serves an MJPEG stream on the same computer.

**The browser must keep playing.** The bridge relies on the vendor session for sign-in and stream setup. It provides no standalone offline login, RTSP service, audio or motor control. Use the original player for pan and tilt.

![Local monitor displaying a synthetic color test pattern](preview.png)

*The preview uses a generated test pattern. No camera footage is included.*

## Run locally

Requires Python 3.10 or later, desktop Chrome and an authorized [ezyKam+](https://web.ezykam.com/) session. The receiver uses only the Python standard library.

1. Download the repository and open a terminal in its folder. Run `python receiver.py`. The monitor opens in your default browser. Use `python receiver.py --no-browser` to print its private URL instead. It listens on port 8876; if that port is busy, add `--port 8877` (or another free port).
2. In Chrome, play just one camera named **CP-E25A**. Keep it selected.
3. In the monitor, expand **Review bridge script**. Check the code in [bridge.js](bridge.js) and the generated destination before running anything in a signed-in page. The receiver substitutes a new loopback URL for `URLHERE` on each launch.
4. If you understand and trust the script, use **Copy bridge script** and run it in the Console of the camera tab. Chrome may request local network access. Do not disable browser protections.
5. When the monitor shows **Live**, use **Copy Python / VLC URL** and open the result as a network stream in VLC. **Save frame** downloads a single JPEG.

Use **Stop local feed** on the camera tab to stop forwarding. Close the player to end playback. Press Ctrl+C in the receiver terminal to stop serving frames. Restarting the receiver invalidates its previous URL.

## How it works

```text
Camera → authenticated WebRTC player → canvas → loopback receiver → MJPEG client
```

The script draws the current video frame to a canvas. It sends at most eight JPEGs per second, waits for each upload to finish and backs off after failures. The receiver reuses HTTP connections. It serves the latest frame at the viewer-relative path `frame.jpg` and a multipart stream at `live.mjpg`. After three seconds without updates the snapshot returns HTTP 503.

### What we learned

- In a test session the selected WebRTC endpoints were on the same LAN. The browser received H.264 video and G.711 audio. A direct media path does not establish that a new session can start without the vendor service.
- The browser displayed 640 × 360 video while microSD recordings contained 1920 × 1080 H.264 video. The bridge can only reproduce the selected player resolution.
- Opening a new connection for every frame coincided with browser buffer errors. After adding connection reuse, rate limiting and retries, a short test delivered 169 distinct frames in 31 seconds. Background tabs may run more slowly.
- The integration depends on the vendor page layout and the selected device name. If playback restarts or the device changes, review and rerun the bridge with the correct camera selected.

## Privacy and testing

The receiver binds to loopback only. Treat both the generated URL and the copied script as private. Anyone on this computer with the URL can view the stream. Avoid sharing console logs, screenshots or browser history. Keep the receiver off public networks and do not expose it through a tunnel. The vendor web player retains its own network connections.

Run `python -m unittest -v` for local tests of access checks, stale frames and multipart output. Tests use synthetic bytes and require no camera.

Independent experiment. No affiliation with CP Plus or ezyKam+.

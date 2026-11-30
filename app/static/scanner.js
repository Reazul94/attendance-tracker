// Local camera QR scanner for AttendX (BarcodeDetector with jsQR fallback)
window.AttendXScanner = (() => {
  let stream = null;
  let rafId = null;

  function stop() {
    if (rafId) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
    if (stream) {
      stream.getTracks().forEach((t) => t.stop());
      stream = null;
    }
  }

  async function start(videoEl, onDetect, onError) {
    stop();
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      onError("Camera access requires localhost or HTTPS.");
      return;
    }
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "environment" },
      });
      videoEl.srcObject = stream;
      await videoEl.play();

      const hasNative = "BarcodeDetector" in window;
      const detector = hasNative ? new BarcodeDetector({ formats: ["qr_code"] }) : null;
      const canvas = document.createElement("canvas");
      const ctx = canvas.getContext("2d", { willReadFrequently: true });

      const tick = async () => {
        if (!stream) return;
        try {
          if (detector) {
            const codes = await detector.detect(videoEl);
            if (codes && codes.length > 0) {
              stop();
              onDetect(codes[0].rawValue || "");
              return;
            }
          } else if (typeof window.jsQR === "function" && videoEl.readyState >= 2) {
            canvas.width = videoEl.videoWidth;
            canvas.height = videoEl.videoHeight;
            ctx.drawImage(videoEl, 0, 0, canvas.width, canvas.height);
            const imgData = ctx.getImageData(0, 0, canvas.width, canvas.height);
            const code = window.jsQR(imgData.data, imgData.width, imgData.height);
            if (code && code.data) {
              stop();
              onDetect(code.data);
              return;
            }
          } else if (!hasNative && typeof window.jsQR !== "function") {
            stop();
            onError("No QR decoder available in this browser.");
            return;
          }
        } catch (err) {
          // ignore transient frame decode errors
        }
        rafId = requestAnimationFrame(tick);
      };
      rafId = requestAnimationFrame(tick);
    } catch (err) {
      stop();
      onError(err.message || String(err));
    }
  }

  return { start, stop };
})();

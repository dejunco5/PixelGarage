// Strips the solid (edge-connected) background from a cel-shaded sprite and
// returns a transparent PNG data URL. Uses a flood fill from the image borders
// so only the background that touches an edge is removed — the vehicle body is
// preserved even when it contains dark pixels (it's enclosed by the outline).
export function removeSpriteBackground(src, maxEdge = 320, tolerance = 34, tolHigh = 90, grow = 2) {
  return new Promise((resolve) => {
    const img = new Image();
    img.onload = () => {
      try {
        let w = img.width;
        let h = img.height;
        const scale = Math.min(1, maxEdge / Math.max(w, h));
        w = Math.round(w * scale);
        h = Math.round(h * scale);

        const canvas = document.createElement("canvas");
        canvas.width = w;
        canvas.height = h;
        const ctx = canvas.getContext("2d");
        ctx.drawImage(img, 0, 0, w, h);

        const imageData = ctx.getImageData(0, 0, w, h);
        const data = imageData.data;
        const idx = (x, y) => (y * w + x) * 4;

        // Background color = average of the four corners.
        let br = 0, bg = 0, bb = 0;
        for (const [x, y] of [[0, 0], [w - 1, 0], [0, h - 1], [w - 1, h - 1]]) {
          const i = idx(x, y);
          br += data[i];
          bg += data[i + 1];
          bb += data[i + 2];
        }
        br /= 4; bg /= 4; bb /= 4;
        const tol2 = tolerance * tolerance;

        const visited = new Uint8Array(w * h);
        const stack = [];
        const pushIf = (x, y) => {
          if (x < 0 || y < 0 || x >= w || y >= h) return;
          const p = y * w + x;
          if (visited[p]) return;
          visited[p] = 1;
          stack.push(p);
        };
        for (let x = 0; x < w; x++) {
          pushIf(x, 0);
          pushIf(x, h - 1);
        }
        for (let y = 0; y < h; y++) {
          pushIf(0, y);
          pushIf(w - 1, y);
        }

        while (stack.length) {
          const p = stack.pop();
          const i = p * 4;
          const dr = data[i] - br;
          const dg = data[i + 1] - bg;
          const db = data[i + 2] - bb;
          if (dr * dr + dg * dg + db * db <= tol2) {
            data[i + 3] = 0; // transparent
            const x = p % w;
            const y = (p - x) / w;
            pushIf(x + 1, y);
            pushIf(x - 1, y);
            pushIf(x, y + 1);
            pushIf(x, y - 1);
          }
        }

        // Hysteresis: clear the anti-aliased matte fringe up to `grow` px deep,
        // but only into pixels that are still near the background color. This
        // removes the grey halo without eroding the (differently colored) body.
        const th2 = tolHigh * tolHigh;
        const rowBytes = w * 4;
        for (let pass = 0; pass < grow; pass++) {
          const toClear = [];
          for (let y = 0; y < h; y++) {
            for (let x = 0; x < w; x++) {
              const i = (y * w + x) * 4;
              if (data[i + 3] === 0) continue;
              const adj =
                (x + 1 < w && data[i + 4 + 3] === 0) ||
                (x - 1 >= 0 && data[i - 4 + 3] === 0) ||
                (y + 1 < h && data[i + rowBytes + 3] === 0) ||
                (y - 1 >= 0 && data[i - rowBytes + 3] === 0);
              if (!adj) continue;
              const er = data[i] - br;
              const eg = data[i + 1] - bg;
              const eb = data[i + 2] - bb;
              if (er * er + eg * eg + eb * eb <= th2) toClear.push(i + 3);
            }
          }
          for (const a of toClear) data[a] = 0;
        }

        ctx.putImageData(imageData, 0, 0);
        resolve(canvas.toDataURL("image/png"));
      } catch {
        resolve(src);
      }
    };
    img.onerror = () => resolve(src);
    img.src = src;
  });
}

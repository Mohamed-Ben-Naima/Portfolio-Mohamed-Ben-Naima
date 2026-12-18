// Screenshot: node tests/shot.mjs <url> <out.png> [width] [height] [wait ms] [JavaScript to run first]
import { writeFileSync } from "node:fs";
import { open, sleep } from "./chrome.mjs";
const [url, out, w = "1440", h = "900", wait = "4000", js = ""] = process.argv.slice(2);
const { send, ev, close } = await open();
try {
  await send("Emulation.setDeviceMetricsOverride", { width: +w, height: +h, deviceScaleFactor: 2, mobile: +w < 800 });
  await send("Page.navigate", { url }); await sleep(+wait);
  if (js) { console.log("js:", await ev(js)); await sleep(1500); }
  writeFileSync(out, Buffer.from((await send("Page.captureScreenshot", { format: "png" })).result.data, "base64"));
  console.log("saved", out);
} finally { await close(); }

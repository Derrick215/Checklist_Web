// ★ 从 React 项目直接复制，纯 fetch + ArrayBuffer，无框架依赖
let fontBase64: string | null = null;
let loadingPromise: Promise<string | null> | null = null;

function arrayBufferToBase64(buffer: ArrayBuffer): string {
  const bytes = new Uint8Array(buffer);
  const chunks: string[] = [];
  const chunkSize = 0x8000;
  for (let i = 0; i < bytes.length; i += chunkSize) {
    chunks.push(String.fromCharCode(...bytes.subarray(i, i + chunkSize)));
  }
  return btoa(chunks.join(""));
}

export async function ensureChineseFont(): Promise<string | null> {
  if (fontBase64) return fontBase64;
  if (loadingPromise) return loadingPromise;

  loadingPromise = (async () => {
    const urls = [
      "/api/fonts/NotoSansSC-Regular.ttf",
      "https://fastly.jsdelivr.net/gh/notofonts/noto-cjk@main/Sans/OTF/SimplifiedChinese/NotoSansCJKsc-Regular.otf",
      "https://cdn.jsdelivr.net/gh/notofonts/noto-cjk@main/Sans/OTF/SimplifiedChinese/NotoSansCJKsc-Regular.otf",
    ];

    for (const url of urls) {
      try {
        const resp = await fetch(url);
        if (!resp.ok) continue;
        const buffer = await resp.arrayBuffer();
        fontBase64 = arrayBufferToBase64(buffer);
        console.log("Chinese font loaded from:", url);
        return fontBase64;
      } catch {
        continue;
      }
    }

    console.warn("Failed to load Chinese font from all sources. PDF may have garbled Chinese text.");
    return null;
  })();

  return loadingPromise;
}

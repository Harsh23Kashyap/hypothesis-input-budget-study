import { defineConfig, type Plugin } from "vite";

// SITE_BASE: the served base path. SITE_URL: the production origin with a trailing slash
// (proposed https://pbt-input-budgets.pages.dev/); it makes og:image and canonical absolute and writes sitemap.xml.
const siteUrl = (process.env.SITE_URL ?? "").replace(/\/?$/, "/");

function productionUrl(): Plugin {
  return {
    name: "production-url",
    transformIndexHtml(html, ctx) {
      if (siteUrl === "/" || !ctx.filename.endsWith("index.html")) return html;
      return html
        .replace('content="share.png"', `content="${siteUrl}share.png"`)
        .replace("</head>", `<link rel="canonical" href="${siteUrl}">\n</head>`);
    },
    generateBundle() {
      if (siteUrl === "/") return;
      this.emitFile({
        type: "asset",
        fileName: "sitemap.xml",
        source: `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n  <url><loc>${siteUrl}</loc></url>\n</urlset>\n`,
      });
    },
  };
}

export default defineConfig({
  base: process.env.SITE_BASE ?? "./",
  plugins: [productionUrl()],
  build: { outDir: "dist", emptyOutDir: true, assetsInlineLimit: 0, rollupOptions: { input: { main: "index.html", notfound: "404.html" } } },
});

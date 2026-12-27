import http from "node:http";
import fs from "node:fs";
const paragraph = "This fictional research note describes a small observatory in a garden. The team records weather, checks instruments and shares observations. No personal information or external resources are present. ";
function article(token) {
  return '<article><h1>Garden observatory field notes</h1><p>' + token + '</p>' +
    Array.from({length: 12}, (_, i) => '<p>Section ' + i + ': ' + paragraph.repeat(3) + '</p>').join("") +
    '</article>';
}
http.createServer((req, res) => {
  const url = new URL(req.url, "http://fixture:8080");
  if (url.pathname === "/health") { res.end("ok"); return; }
  if (url.pathname === "/lab.png" || url.pathname === "/lab.pdf") {
    res.setHeader("Content-Type", url.pathname.endsWith(".png") ? "image/png" : "application/pdf");
    res.end(fs.readFileSync("/fixtures" + url.pathname)); return;
  }
  if (!["/article", "/dynamic", "/batch"].includes(url.pathname)) {
    res.writeHead(404); res.end("not found"); return;
  }
  res.setHeader("Content-Type", "text/html; charset=utf-8");
  const index = (url.searchParams.get("id") || "0").replace(/[^0-9]/g,"");
  const token = url.pathname === "/dynamic" ? "quartzotterdynamic" :
    url.pathname === "/batch" ? "batchcedar" + index : "violetcopperstatic";
  const body = article(token);
  const content = url.pathname === "/dynamic"
    ? '<main id="content">Loading the fictional article</main><script>setTimeout(() => { document.getElementById("content").innerHTML = ' + JSON.stringify(body) + '; }, 400);</script>'
    : body;
  res.end('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Garden field notes</title><meta property="og:type" content="article"><meta name="author" content="Fictional Lab"></head><body>' + content + '</body></html>');
}).listen(8080, "0.0.0.0", () => console.log("Synthetic fixture ready"));

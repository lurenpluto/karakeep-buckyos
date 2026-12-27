import http from "node:http";
const server = http.createServer((req, res) => {
  const upstream = http.request({hostname: "web", port: 3000, method: req.method,
    path: req.url, headers: req.headers}, response => {
      res.writeHead(response.statusCode, response.headers);
      response.pipe(res);
    });
  upstream.on("error", () => {
    if (!res.headersSent) res.writeHead(502);
    res.end("Local lab upstream unavailable");
  });
  req.on("aborted", () => upstream.destroy());
  req.pipe(upstream);
});
server.listen(8081, "0.0.0.0");

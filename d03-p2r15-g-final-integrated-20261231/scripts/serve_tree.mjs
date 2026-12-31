// 테스트 전용: 지정한 트리의 api-server 를 loopback 포트에 띄운다.
//   기본: dist/app.mjs 를 createServer 로 바로 띄우고 READY 를 출력한다.
//   모드 "index": 실제 진입점 dist/index.mjs 를 띄워 기동 시 schema warm-up(ensureDisclosureDispatchSchema)까지 끝난 뒤
//                 "발송 상태 열 확인" 로그가 나오면 준비된 것으로 본다(HEAD 이전 코드의 운영 기동 경로 재현).
import { createServer } from "node:http";
import { pathToFileURL } from "node:url";

const [tree, portArg, modeArg] = process.argv.slice(2);
const port = Number(portArg);
if (modeArg === "index") {
  process.env.PORT = String(port);
  process.env.DART_BIND_HOST = "127.0.0.1";
  process.env.NODE_ENV = process.env.NODE_ENV || "test";
  await import(pathToFileURL(`${tree}/artifacts/api-server/dist/index.mjs`).href);
} else {
  const mod = await import(pathToFileURL(`${tree}/artifacts/api-server/dist/app.mjs`).href);
  const app = mod.default;
  const server = createServer(app);
  server.listen(port, "127.0.0.1", () => {
    process.stdout.write(`READY ${port}\n`);
  });
  const close = () => {
    try { if (typeof server.closeAllConnections === "function") server.closeAllConnections(); } catch {}
    server.close(() => process.exit(0));
    setTimeout(() => process.exit(0), 500);
  };
  process.on("SIGTERM", close);
  process.on("SIGINT", close);
}

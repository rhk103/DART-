const TREE="/workspace/.tmp/d03_r4g/dart";
const { FIXTURES } = await import("/workspace/downloads/dart-main-d03-v225-impl-20261226/tests/v225-mutation/fixtures.mjs");
const { analyzeDocumentSemantics } = await import(`file://${TREE}/artifacts/api-server/dist/dart-bot/dart-client.mjs`);
for (const k of ["M1","M18"]) {
  const sem = analyzeDocumentSemantics(FIXTURES[k].doc);
  const a = sem.attribution;
  console.log("==", k, "forbidden", JSON.stringify(a.forbiddenSpans));
  for (const t of a.tableAttributions||[]) console.log("   ", t.tableId, t.decision, JSON.stringify(t.reasonCodes), "role="+t.securityRole, "excluded="+t.excluded);
}

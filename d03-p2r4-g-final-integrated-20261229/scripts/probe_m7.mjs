const TREE="/workspace/.tmp/d03_r4g/dart";
const { FIXTURES } = await import("/workspace/downloads/dart-main-d03-v225-impl-20261226/tests/v225-mutation/fixtures.mjs");
const { parseReportDocumentHtml, analyzeDocumentSemantics } = await import(`file://${TREE}/artifacts/api-server/dist/dart-bot/dart-client.mjs`);
const f = FIXTURES.M7;
const s = parseReportDocumentHtml(f.doc, null).structured;
const sem = analyzeDocumentSemantics(f.doc);
console.log("M7 fundingAmount:", s.fundingAmount, "assert:", f.assert(s), "tables:", JSON.stringify((sem.attribution.tableAttributions||[]).map(t=>[t.tableId,t.decision,t.reasonCodes,t.securityRole])));

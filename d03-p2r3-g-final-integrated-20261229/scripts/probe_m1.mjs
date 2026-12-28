const TREE="/workspace/.tmp/d03_r3g/dart";
const { FIXTURES } = await import("/workspace/downloads/dart-main-d03-v225-impl-20261226/tests/v225-mutation/fixtures.mjs");
const lib = await import(`file://${TREE}/artifacts/api-server/dist/dart-bot/dart-client.mjs`);
for (const k of ["M1","M18"]) {
  const f = FIXTURES[k];
  const s = lib.parseReportDocumentHtml(f.doc, null).structured;
  console.log(k, "assert:", f.assert(s), JSON.stringify({fundingAmount:s.fundingAmount,currency:s.currency,exchangeRate:s.exchangeRate,foreignAmount:s.foreignAmount}));
}

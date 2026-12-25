/**
 * X06 합병보정 실제 오염 회귀 반례 + 부적격 숫자 역할 회귀 반례 (steering #166279 항목 1·2·3).
 *
 * - 실문서 3건: 20201014000275(합병보정 2·32), 20211215000387·20211224000411(228985·3625).
 *   문서 텍스트는 원문 zip 에서 `lib.parseDocumentZip` 으로 읽는다(읽기 전용).
 * - 합성 부적격 숫자 역할 회귀 반례 2종(SYN-1 원문 유사 문구 / SYN-2 중립 문구): 특정 주소·회사번호·수수료
 *   단어 예외 처리 없이도 같은 결과가 나와야 한다는 불변성(문구를 바꿔도 차단).
 * - 합성 양성 대조 1종(SYN-POS): 올바른 `[합병에 따른 전환조건 등의 변경내역]` 표제 + 5숫자 행 → 합병 보정 채택.
 */
import { readFileSync } from "node:fs";
import { mk, table, DEBT_TITLE, BOND_STRUCT, HOST_TAIL } from "./helpers.mjs";

export const X06_DOC_DIR = "/workspace/.tmp/seq8500/docs";
export const X06_REAL_RECEIPTS = [
  { rcept: "20201014000275", zip: `${X06_DOC_DIR}/20201014000275.zip` },
  { rcept: "20211215000387", zip: `${X06_DOC_DIR}/20211215000387.zip` },
  { rcept: "20211224000411", zip: `${X06_DOC_DIR}/20211224000411.zip` },
];

/** 실문서 텍스트 로딩(호출자가 dist lib 을 넘긴다 — parseDocumentZip 은 unzip+텍스트 정리만 수행) */
export function loadRealX06Docs(lib) {
  return X06_REAL_RECEIPTS.map(({ rcept, zip }) => ({
    id: `X06-REAL-${rcept}`,
    rcept,
    doc: lib.parseDocumentZip(readFileSync(zip), rcept),
    sourceZip: zip,
  }));
}

const brokerTable = ({ address, bizNo, feeWord }) => table([
  ["구분", "사업자등록번호", "소재지", "인수금액", "인수대가"],
  ["○○증권", bizNo, address, "60,000,000,000", `${feeWord} : 2 0,000,000 (정액)`],
]);
const historyTable = table([
  ["회차", "발행일", "만기일", "권면금액", "표면이자율", "만기보장이자율", "전환가액", "전환가능주식수"],
  ["제4회", "2019.06.28", "2022.06.28", "1,000,000", "0.0%", "0.0%", "31,354", "2022"],
  ["제5회", "2020.03.12", "2023.03.12", "819,000", "0.0%", "4.0%", "14,109", "2023"],
]);
const conversionAdjustTable = table([
  ["구분", "발행가액", "전환권조정"],
  ["1차 전환사채", "20,000,000", "(2,193,855)"],
  ["2차 전환사채", "819,000", "(57,423)"],
]);

function syntheticDoc({ address, bizNo, feeWord }) {
  return mk(`${DEBT_TITLE}${table([["사채의 종류", "제3회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "60,000,000,000"]])}
<P>2. 합병 등에 따른 전환가액 조정</P>
<P>합병 후 조정 전환가액은 아래와 같습니다.</P>
<P>제3회 무기명식 무보증 전환사채</P>
${brokerTable({ address, bizNo, feeWord })}
${historyTable}
${conversionAdjustTable}
${HOST_TAIL}`);
}

export function buildX06SyntheticInputs() {
  return [
    {
      id: "X06-SYN-1",
      title: "합성 부적격 숫자 역할 회귀 반례 1 — 인수인 표(사업자번호·주소숫자·수수료) + 이자율·날짜·전환권조정 행",
      doc: syntheticDoc({ address: "서울특별시 영등포구 국제금융로 8길 32", bizNo: "00115694", feeWord: "수수료" }),
      note: "실문서 20201014000275 와 같은 구조의 합성 반례. 특정 주소·회사번호·수수료 단어 예외 없이 차단되어야 한다.",
    },
    {
      id: "X06-SYN-2",
      title: "합성 부적격 숫자 역할 회귀 반례 2 — 중립 문구(다른 주소·번호·'보수') — 문구 불변성",
      doc: syntheticDoc({ address: "부산광역시 해운대구 센텀중앙로 8길 45", bizNo: "00998877", feeWord: "보수" }),
      note: "SYN-1 과 문구만 다르다. 같은 차단 결과여야 한다(단어 예외가 아니라 역할 기반 차단 증명).",
    },
    {
      id: "X06-SYN-POS",
      title: "합성 양성 대조 — 올바른 `[합병에 따른 전환조건 등의 변경내역]` 표제 + 제1회 5숫자 행",
      doc: mk(`${DEBT_TITLE}<P>주요사항보고서(전환사채 발행 결정)</P>${table([["사채의 종류", "제1회 무기명식 무보증 전환사채"], ["사채의 권면총액 (원)", "10,000,000,000"]])}<P>[합병에 따른 전환조건 등의 변경내역]</P><P>제1회 무기명식 무보증 전환사채 | 10,000 | 0.5 | 5,000 | 1,000,000 | 500,000</P>${HOST_TAIL}`),
      note: "진짜 합병 조정표(표제 정확·5숫자 행)는 정상 채택되어야 한다 — 차단이 정상 보정까지 막지 않는지 확인.",
    },
  ];
}

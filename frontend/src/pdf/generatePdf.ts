const A4_W = 210; // mm
const A4_H = 297; // mm
const MARGIN = 12; // mm
// jsPDF 이미지 압축 단계. 무손실이며 단계가 높을수록 작아지고 느려진다.
const IMAGE_COMPRESSION = "FAST" as const;

/**
 * 전용 PDF 레이아웃(root 내부의 [data-pdf-cover] + [data-pdf-section])을
 * A4 다중 페이지 PDF로 렌더링하고 파일로 저장한다.
 *
 * jspdf / html2canvas는 무겁기 때문에 동적 import로 코드 스플리팅한다.
 * (Download 클릭 시에만 로드)
 */
export async function generateExecutivePdf(
  root: HTMLElement,
  filename: string
): Promise<void> {
  const [{ default: jsPDF }, { default: html2canvas }] = await Promise.all([
    import("jspdf"),
    import("html2canvas"),
  ]);

  const rasterize = (el: HTMLElement) =>
    html2canvas(el, {
      scale: 2,
      backgroundColor: "#ffffff",
      useCORS: true,
      logging: false,
      windowWidth: el.scrollWidth,
      windowHeight: el.scrollHeight,
    });

  // 이미지 스트림을 Flate(무손실)로 압축한다. 압축하지 않으면 2배 해상도 캡처가 원시 RGB 로 들어가
  // 5쪽 보고서가 약 36MB 가 된다. 화질은 그대로다(PNG 픽셀 그대로, 손실 압축 아님).
  const pdf = new jsPDF({ orientation: "portrait", unit: "mm", format: "a4", compress: true });
  const contentW = A4_W - MARGIN * 2;

  const cover = root.querySelector<HTMLElement>("[data-pdf-cover]");
  const sections = Array.from(root.querySelectorAll<HTMLElement>("[data-pdf-section]"));

  let pageStarted = false;

  // ── Cover: 전면 페이지 ──
  if (cover) {
    const canvas = await rasterize(cover);
    const imgH = (canvas.height * A4_W) / canvas.width;
    pdf.addImage(canvas.toDataURL("image/png"), "PNG", 0, 0, A4_W, Math.min(imgH, A4_H), undefined, IMAGE_COMPRESSION);
    pageStarted = true;
  }

  // ── Sections: 흐름 배치 (넘치면 새 페이지) ──
  let cursorY = MARGIN;
  let firstSection = true;

  for (const section of sections) {
    const canvas = await rasterize(section);
    let drawW = contentW;
    let drawH = (canvas.height * drawW) / canvas.width;

    // 한 섹션이 페이지보다 크면 페이지 높이에 맞춰 축소
    const maxH = A4_H - MARGIN * 2;
    if (drawH > maxH) {
      drawH = maxH;
      drawW = (canvas.width * drawH) / canvas.height;
    }

    if (firstSection) {
      if (pageStarted) pdf.addPage();
      cursorY = MARGIN;
      firstSection = false;
    } else if (cursorY + drawH > A4_H - MARGIN) {
      pdf.addPage();
      cursorY = MARGIN;
    }

    const x = MARGIN + (contentW - drawW) / 2;
    pdf.addImage(canvas.toDataURL("image/png"), "PNG", x, cursorY, drawW, drawH, undefined, IMAGE_COMPRESSION);
    cursorY += drawH + 6;
  }

  pdf.save(filename);
}

export function buildPdfFilename(country: string, date: Date): string {
  const y = date.getFullYear();
  const m = `${date.getMonth() + 1}`.padStart(2, "0");
  const d = `${date.getDate()}`.padStart(2, "0");
  const safeCountry = country.replace(/[^A-Za-z0-9]+/g, "_").replace(/^_|_$/g, "");
  return `Export_Report_${safeCountry || "Report"}_${y}${m}${d}.pdf`;
}

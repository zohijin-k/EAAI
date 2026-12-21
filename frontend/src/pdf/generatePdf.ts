// Render the same fixed A4 layout for desktop and phone downloads.
export async function generateExecutivePdf(root: HTMLElement, filename: string): Promise<void> {
  const [{ default: jsPDF }, { default: html2canvas }] = await Promise.all([
    import("jspdf"),
    import("html2canvas"),
    document.fonts.ready,
  ]);
  const pages = root.querySelectorAll<HTMLElement>("[data-pdf-page]");
  if (!pages.length) throw new Error("보고서가 준비되지 않았습니다.");
  const pdf = new jsPDF({ orientation: "portrait", unit: "mm", format: "a4", compress: true });
  pdf.setProperties({ title: "EAAI · 수출 시장 분석 보고서", author: "EAAI" });
  for (const [index, page] of Array.from(pages).entries()) {
    if (index) pdf.addPage();
    const canvas = await html2canvas(page, {
      scale: 2.5,
      backgroundColor: "#ffffff",
      logging: false,
      windowWidth: 794,
      windowHeight: 1123,
    });
    // Longer product names and optional target rows must not clip or stretch.
    const scale = Math.min(210 / canvas.width, 297 / canvas.height);
    const width = canvas.width * scale;
    pdf.addImage(canvas, "PNG", (210 - width) / 2, 0, width, canvas.height * scale, undefined, "FAST");
    canvas.width = canvas.height = 0;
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

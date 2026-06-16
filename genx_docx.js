const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  AlignmentType, HeadingLevel, BorderStyle, WidthType, ShadingType,
  VerticalAlign, LevelFormat, PageNumber, Footer, Header,
  PageBreak, TabStopType, TabStopPosition,
} = require("docx");
const fs = require("fs");

const data   = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const outPath = process.argv[3];

const result   = data.result;
const fileName = data.file_name || "";
const summary  = result.summary  || {};
const s        = result.sentiments || {};
const themes   = result.themes   || [];
const features = result.features || [];
const pains    = result.painPoints || [];
const actions  = summary.actions || [];
const now      = new Date().toLocaleString("en-US", { dateStyle: "medium", timeStyle: "short" });

// ── Colours ─────────────────────────────────────────────────────────────────
const CLR = {
  heading:   "1E3A5F",
  accent:    "0EA5E9",
  positive:  "16A34A",
  negative:  "DC2626",
  neutral:   "D97706",
  critical:  "DC2626",
  high:      "EA580C",
  medium:    "D97706",
  low:       "16A34A",
  muted:     "64748B",
  body:      "1E293B",
  white:     "FFFFFF",
  lightBg:   "F0F9FF",
  borderClr: "CBD5E1",
};

// ── Helpers ──────────────────────────────────────────────────────────────────
const border = { style: BorderStyle.SINGLE, size: 1, color: CLR.borderClr };
const borders = { top: border, bottom: border, left: border, right: border };
const noBorder = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const noBorders = { top: noBorder, bottom: noBorder, left: noBorder, right: noBorder };

function sp(before = 0, after = 0) {
  return { spacing: { before, after } };
}

function heading1(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_1,
    children: [new TextRun({ text, bold: true, color: CLR.heading, font: "Arial", size: 28 })],
    ...sp(320, 160),
    border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: CLR.accent, space: 4 } },
  });
}

function heading2(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_2,
    children: [new TextRun({ text, bold: true, color: CLR.accent, font: "Arial", size: 22 })],
    ...sp(240, 80),
  });
}

function body(text, opts = {}) {
  return new Paragraph({
    children: [new TextRun({ text: String(text || ""), font: "Arial", size: 20,
      color: opts.color || CLR.body, bold: opts.bold || false, italics: opts.italic || false })],
    ...sp(opts.before || 0, opts.after || 60),
    alignment: opts.align || AlignmentType.LEFT,
  });
}

function label(text, color = CLR.muted) {
  return new Paragraph({
    children: [new TextRun({ text, font: "Arial", size: 16, color, allCaps: true, bold: true })],
    ...sp(0, 40),
  });
}

function rule() {
  return new Paragraph({
    children: [new TextRun({ text: "" })],
    border: { bottom: { style: BorderStyle.SINGLE, size: 2, color: CLR.borderClr, space: 2 } },
    ...sp(80, 80),
  });
}

function severityColor(sev) {
  return { critical: CLR.critical, high: CLR.high, medium: CLR.medium }[sev] || CLR.medium;
}
function sentimentColor(sent) {
  return { positive: CLR.positive, negative: CLR.negative, neutral: CLR.neutral }[sent] || CLR.muted;
}
function priorityColor(pri) {
  return { high: CLR.critical, medium: CLR.medium, low: CLR.low }[pri] || CLR.medium;
}

// ── Metrics table ─────────────────────────────────────────────────────────────
function metricsTable() {
  const cells = [
    { label: "Total Feedback", value: String(result.total || 0), color: CLR.body },
    { label: "Positive",       value: String(s.positive || 0),  color: CLR.positive },
    { label: "Negative",       value: String(s.negative || 0),  color: CLR.negative },
    { label: "Neutral",        value: String(s.neutral  || 0),  color: CLR.neutral  },
  ];
  return new Table({
    width: { size: 9360, type: WidthType.DXA },
    columnWidths: [2340, 2340, 2340, 2340],
    rows: [
      new TableRow({ children: cells.map(c => new TableCell({
        borders,
        width: { size: 2340, type: WidthType.DXA },
        shading: { fill: CLR.lightBg, type: ShadingType.CLEAR },
        margins: { top: 120, bottom: 120, left: 160, right: 160 },
        verticalAlign: VerticalAlign.CENTER,
        children: [
          new Paragraph({ alignment: AlignmentType.CENTER, children: [
            new TextRun({ text: c.value, bold: true, size: 52, color: c.color, font: "Arial" })
          ], ...sp(0, 40) }),
          new Paragraph({ alignment: AlignmentType.CENTER, children: [
            new TextRun({ text: c.label, size: 16, color: CLR.muted, allCaps: true, font: "Arial" })
          ]}),
        ],
      }))})
    ],
  });
}

// ── Pain points table ─────────────────────────────────────────────────────────
function painTable() {
  if (!pains.length) return body("No critical pain points detected.", { color: CLR.muted, italic: true });
  const rows = [
    new TableRow({ children: [
      new TableCell({ borders, shading: { fill: "1E3A5F", type: ShadingType.CLEAR },
        width: { size: 5760, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [new Paragraph({ children: [new TextRun({ text: "Issue", bold: true, color: CLR.white, font: "Arial", size: 18 })] })] }),
      new TableCell({ borders, shading: { fill: "1E3A5F", type: ShadingType.CLEAR },
        width: { size: 1800, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Severity", bold: true, color: CLR.white, font: "Arial", size: 18 })] })] }),
      new TableCell({ borders, shading: { fill: "1E3A5F", type: ShadingType.CLEAR },
        width: { size: 1800, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Reports", bold: true, color: CLR.white, font: "Arial", size: 18 })] })] }),
    ]}),
    ...pains.map((p, i) => new TableRow({ children: [
      new TableCell({ borders, width: { size: 5760, type: WidthType.DXA },
        shading: { fill: i % 2 === 0 ? "F8FAFC" : "FFFFFF", type: ShadingType.CLEAR },
        margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [new Paragraph({ children: [new TextRun({ text: String(p.issue || ""), font: "Arial", size: 18, color: CLR.body })] })] }),
      new TableCell({ borders, width: { size: 1800, type: WidthType.DXA },
        shading: { fill: i % 2 === 0 ? "F8FAFC" : "FFFFFF", type: ShadingType.CLEAR },
        margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
          new TextRun({ text: String(p.severity || "").toUpperCase(), bold: true, font: "Arial", size: 18,
            color: severityColor(p.severity) })] })] }),
      new TableCell({ borders, width: { size: 1800, type: WidthType.DXA },
        shading: { fill: i % 2 === 0 ? "F8FAFC" : "FFFFFF", type: ShadingType.CLEAR },
        margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
          new TextRun({ text: String(p.count || 0), font: "Arial", size: 18, color: CLR.body })] })] }),
    ]})),
  ];
  return new Table({ width: { size: 9360, type: WidthType.DXA }, columnWidths: [5760, 1800, 1800], rows });
}

// ── Themes table ──────────────────────────────────────────────────────────────
function themesTable() {
  if (!themes.length) return body("No themes detected.", { color: CLR.muted, italic: true });
  const rows = [
    new TableRow({ children: [
      new TableCell({ borders, shading: { fill: "1E3A5F", type: ShadingType.CLEAR },
        width: { size: 5200, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [new Paragraph({ children: [new TextRun({ text: "Theme", bold: true, color: CLR.white, font: "Arial", size: 18 })] })] }),
      new TableCell({ borders, shading: { fill: "1E3A5F", type: ShadingType.CLEAR },
        width: { size: 2160, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Sentiment", bold: true, color: CLR.white, font: "Arial", size: 18 })] })] }),
      new TableCell({ borders, shading: { fill: "1E3A5F", type: ShadingType.CLEAR },
        width: { size: 2000, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Mentions", bold: true, color: CLR.white, font: "Arial", size: 18 })] })] }),
    ]}),
    ...themes.map((t, i) => new TableRow({ children: [
      new TableCell({ borders, width: { size: 5200, type: WidthType.DXA },
        shading: { fill: i % 2 === 0 ? "F8FAFC" : "FFFFFF", type: ShadingType.CLEAR },
        margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [new Paragraph({ children: [
          new TextRun({ text: `${t.icon || ""}  `, font: "Arial", size: 18 }),
          new TextRun({ text: String(t.name || ""), bold: true, font: "Arial", size: 18, color: CLR.body }),
        ]})] }),
      new TableCell({ borders, width: { size: 2160, type: WidthType.DXA },
        shading: { fill: i % 2 === 0 ? "F8FAFC" : "FFFFFF", type: ShadingType.CLEAR },
        margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
          new TextRun({ text: String(t.sentiment || "").toUpperCase(), bold: true, font: "Arial", size: 18,
            color: sentimentColor(t.sentiment) })] })] }),
      new TableCell({ borders, width: { size: 2000, type: WidthType.DXA },
        shading: { fill: i % 2 === 0 ? "F8FAFC" : "FFFFFF", type: ShadingType.CLEAR },
        margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
          new TextRun({ text: String(t.count || 0), font: "Arial", size: 18, color: CLR.body })] })] }),
    ]})),
  ];
  return new Table({ width: { size: 9360, type: WidthType.DXA }, columnWidths: [5200, 2160, 2000], rows });
}

// ── Features table ────────────────────────────────────────────────────────────
function featuresTable() {
  if (!features.length) return body("No feature requests detected.", { color: CLR.muted, italic: true });
  const rows = [
    new TableRow({ children: [
      new TableCell({ borders, shading: { fill: "1E3A5F", type: ShadingType.CLEAR },
        width: { size: 600,  type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [new Paragraph({ children: [new TextRun({ text: "#", bold: true, color: CLR.white, font: "Arial", size: 18 })] })] }),
      new TableCell({ borders, shading: { fill: "1E3A5F", type: ShadingType.CLEAR },
        width: { size: 4560, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [new Paragraph({ children: [new TextRun({ text: "Feature", bold: true, color: CLR.white, font: "Arial", size: 18 })] })] }),
      new TableCell({ borders, shading: { fill: "1E3A5F", type: ShadingType.CLEAR },
        width: { size: 2200, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Priority", bold: true, color: CLR.white, font: "Arial", size: 18 })] })] }),
      new TableCell({ borders, shading: { fill: "1E3A5F", type: ShadingType.CLEAR },
        width: { size: 2000, type: WidthType.DXA }, margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Votes", bold: true, color: CLR.white, font: "Arial", size: 18 })] })] }),
    ]}),
    ...features.map((f, i) => new TableRow({ children: [
      new TableCell({ borders, width: { size: 600, type: WidthType.DXA },
        shading: { fill: i % 2 === 0 ? "F8FAFC" : "FFFFFF", type: ShadingType.CLEAR },
        margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [new Paragraph({ children: [new TextRun({ text: `#${f.rank || i+1}`, bold: true, font: "Arial", size: 18, color: CLR.accent })] })] }),
      new TableCell({ borders, width: { size: 4560, type: WidthType.DXA },
        shading: { fill: i % 2 === 0 ? "F8FAFC" : "FFFFFF", type: ShadingType.CLEAR },
        margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [
          new Paragraph({ children: [new TextRun({ text: String(f.name || ""), bold: true, font: "Arial", size: 18, color: CLR.body })] }),
          ...(f.example ? [new Paragraph({ children: [new TextRun({ text: `"${f.example}"`, font: "Arial", size: 16, italics: true, color: CLR.muted })] })] : []),
        ] }),
      new TableCell({ borders, width: { size: 2200, type: WidthType.DXA },
        shading: { fill: i % 2 === 0 ? "F8FAFC" : "FFFFFF", type: ShadingType.CLEAR },
        margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
          new TextRun({ text: String(f.priority || "").toUpperCase(), bold: true, font: "Arial", size: 18,
            color: priorityColor(f.priority) })] })] }),
      new TableCell({ borders, width: { size: 2000, type: WidthType.DXA },
        shading: { fill: i % 2 === 0 ? "F8FAFC" : "FFFFFF", type: ShadingType.CLEAR },
        margins: { top: 80, bottom: 80, left: 120, right: 120 },
        children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
          new TextRun({ text: String(f.votes || 0), font: "Arial", size: 18, color: CLR.body })] })] }),
    ]})),
  ];
  return new Table({ width: { size: 9360, type: WidthType.DXA }, columnWidths: [600, 4560, 2200, 2000], rows });
}

// ── Summary highlight boxes ───────────────────────────────────────────────────
function summaryBox(labelText, valueText) {
  return new Table({
    width: { size: 9360, type: WidthType.DXA },
    columnWidths: [9360],
    rows: [new TableRow({ children: [
      new TableCell({
        borders,
        width: { size: 9360, type: WidthType.DXA },
        shading: { fill: CLR.lightBg, type: ShadingType.CLEAR },
        margins: { top: 120, bottom: 120, left: 200, right: 200 },
        children: [
          new Paragraph({ children: [new TextRun({ text: labelText, bold: true, allCaps: true, size: 16, color: CLR.accent, font: "Arial" })], ...sp(0, 60) }),
          new Paragraph({ children: [new TextRun({ text: String(valueText || "—"), size: 20, color: CLR.body, font: "Arial" })] }),
        ],
      })
    ]})],
  });
}

// ── Document assembly ─────────────────────────────────────────────────────────
const children = [
  // Cover title
  new Paragraph({
    children: [new TextRun({ text: "Voice of Customer AI", bold: true, size: 56, color: CLR.heading, font: "Arial" })],
    alignment: AlignmentType.LEFT, ...sp(0, 80),
  }),
  new Paragraph({
    children: [new TextRun({ text: "Analysis Report", size: 32, color: CLR.muted, font: "Arial" })],
    ...sp(0, 80),
  }),
  new Paragraph({
    children: [new TextRun({ text: `Generated: ${now}   |   Source: ${fileName}   |   ${result.total || 0} entries analysed`,
      size: 18, color: CLR.muted, font: "Arial" })],
    ...sp(0, 0),
  }),
  rule(),

  // Metrics
  heading1("Metrics"),
  metricsTable(),
  new Paragraph({ children: [], ...sp(200, 0) }),

  // Executive Summary
  heading1("Executive Summary"),
  new Paragraph({
    children: [new TextRun({ text: String(summary.headline || ""), bold: true, size: 24, color: CLR.body, font: "Arial" })],
    ...sp(0, 160),
  }),
  summaryBox("Top Complaint",  summary.topComplaint),
  new Paragraph({ children: [], ...sp(80, 0) }),
  summaryBox("Top Request",    summary.topRequest),
  new Paragraph({ children: [], ...sp(80, 0) }),
  summaryBox("Friction Area",  summary.frustrationArea),
  new Paragraph({ children: [], ...sp(200, 0) }),

  // Recommended Actions
  heading1("Recommended Actions"),
  ...actions.map((a, i) => new Paragraph({
    numbering: { reference: "numbers", level: 0 },
    children: [new TextRun({ text: String(a), font: "Arial", size: 20, color: CLR.body })],
    ...sp(0, 60),
  })),
  new Paragraph({ children: [], ...sp(200, 0) }),

  // Critical Pain Points
  heading1("Critical Pain Points"),
  painTable(),
  new Paragraph({ children: [], ...sp(200, 0) }),

  // AI-Detected Themes
  heading1("AI-Detected Themes"),
  themesTable(),
  new Paragraph({ children: [], ...sp(200, 0) }),

  // Feature Request Mining
  heading1("Feature Request Mining"),
  featuresTable(),
  new Paragraph({ children: [], ...sp(80, 0) }),
];

const doc = new Document({
  numbering: {
    config: [{
      reference: "numbers",
      levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 720, hanging: 360 } } } }],
    }],
  },
  styles: {
    default: { document: { run: { font: "Arial", size: 20 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 28, bold: true, font: "Arial", color: CLR.heading },
        paragraph: { spacing: { before: 320, after: 160 }, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { size: 22, bold: true, font: "Arial", color: CLR.accent },
        paragraph: { spacing: { before: 240, after: 80 }, outlineLevel: 1 } },
    ],
  },
  sections: [{
    properties: {
      page: {
        size: { width: 12240, height: 15840 },
        margin: { top: 1440, right: 1440, bottom: 1440, left: 1440 },
      },
    },
    footers: {
      default: new Footer({ children: [
        new Paragraph({
          alignment: AlignmentType.CENTER,
          children: [
            new TextRun({ text: "Voice of Customer AI  |  Page ", font: "Arial", size: 16, color: CLR.muted }),
            new TextRun({ children: [PageNumber.CURRENT], font: "Arial", size: 16, color: CLR.muted }),
            new TextRun({ text: " of ", font: "Arial", size: 16, color: CLR.muted }),
            new TextRun({ children: [PageNumber.TOTAL_PAGES], font: "Arial", size: 16, color: CLR.muted }),
          ],
        }),
      ]}),
    },
    children,
  }],
});

Packer.toBuffer(doc).then(buf => {
  fs.writeFileSync(outPath, buf);
  console.log("ok");
}).catch(err => {
  console.error(err.message);
  process.exit(1);
});
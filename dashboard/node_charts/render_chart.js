#!/usr/bin/env node
const fs = require("fs");
const path = require("path");

const outPath = process.argv[2];
if (!outPath) {
  process.exit(1);
}

let rawInput = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", (chunk) => {
  rawInput += chunk;
});

process.stdin.on("end", () => {
  fs.mkdirSync(path.dirname(path.resolve(outPath)), { recursive: true });

  let spec = {};
  try {
    spec = JSON.parse(rawInput || "{}");
  } catch (_) {
    spec = {};
  }

  let createCanvas = null;
  try {
    ({ createCanvas } = require("canvas"));
  } catch (err) {
    console.error("Missing node 'canvas' module:", err.message);
    process.exit(2);
  }

  const width = Number(spec.width || 900);
  const height = Number(spec.height || 460);
  const canvas = createCanvas(width, height);
  let ctx = canvas.getContext("2d");

  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, width, height);

  const title = String(spec.title || "Chart");
  const xLabel = String(spec.xLabel || "");
  const yLabel = String(spec.yLabel || "");
  const labels = Array.isArray(spec.labels) ? spec.labels.map(String) : [];

  const padLeft = 72;
  const padRight = 32;
  const padTop = 64;
  const padBottom = 78;
  const plotW = Math.max(120, width - padLeft - padRight);
  const plotH = Math.max(120, height - padTop - padBottom);

  ctx.fillStyle = "#0f172a";
  ctx.font = "bold 18px sans-serif";
  ctx.fillText(title, padLeft, 34);

  ctx.strokeStyle = "#94a3b8";
  ctx.lineWidth = 1.25;
  ctx.beginPath();
  ctx.moveTo(padLeft, padTop);
  ctx.lineTo(padLeft, padTop + plotH);
  ctx.lineTo(padLeft + plotW, padTop + plotH);
  ctx.stroke();

  if (xLabel) {
    ctx.fillStyle = "#475569";
    ctx.font = "12px sans-serif";
    ctx.fillText(xLabel, padLeft + plotW / 2 - ctx.measureText(xLabel).width / 2, height - 18);
  }
  if (yLabel) {
    ctx.save();
    ctx.translate(18, padTop + plotH / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillStyle = "#475569";
    ctx.font = "12px sans-serif";
    ctx.fillText(yLabel, -ctx.measureText(yLabel).width / 2, 0);
    ctx.restore();
  }

  const palette = ["#0f766e", "#2563eb", "#d97706", "#dc2626", "#7c3aed", "#0891b2"];

  if (spec.type === "grouped_bar" && Array.isArray(spec.datasets) && spec.datasets.length > 0 && labels.length > 0) {
    const nGroups = labels.length;
    const nSeries = spec.datasets.length;
    const allVals = spec.datasets.flatMap((d) => (Array.isArray(d.data) ? d.data.map(Number).filter(Number.isFinite) : []));
    const maxVal = Math.max(0.5, ...(allVals.length ? allVals : [1]));
    const minVal = Math.min(0, ...(allVals.length ? allVals : [0]));
    const span = Math.max(1e-9, maxVal - minVal);
    const zeroY = padTop + plotH - ((0 - minVal) / span) * plotH;

    const groupW = plotW / nGroups;
    const barW = Math.max(4, (groupW * 0.72) / nSeries);

    spec.datasets.forEach((ds, sIdx) => {
      ctx.fillStyle = palette[sIdx % palette.length];
      ctx.font = "11px sans-serif";
      const legX = padLeft + sIdx * 125;
      ctx.fillRect(legX, 44, 12, 10);
      ctx.fillStyle = "#334155";
      ctx.fillText(String(ds.label || `Series ${sIdx + 1}`), legX + 16, 53);
    });

    labels.forEach((lbl, gIdx) => {
      const gx = padLeft + gIdx * groupW + groupW * 0.14;
      spec.datasets.forEach((ds, sIdx) => {
        const val = Number((Array.isArray(ds.data) ? ds.data[gIdx] : 0) || 0);
        const yVal = padTop + plotH - ((val - minVal) / span) * plotH;
        const top = Math.min(yVal, zeroY);
        const h = Math.abs(yVal - zeroY);
        ctx.fillStyle = palette[sIdx % palette.length];
        ctx.fillRect(gx + sIdx * barW, top, Math.max(2, barW - 2), Math.max(1, h));
      });
      ctx.fillStyle = "#1e293b";
      ctx.font = "11px sans-serif";
      const shortLbl = lbl.length > 16 ? lbl.slice(0, 15) + "…" : lbl;
      ctx.fillText(shortLbl, padLeft + gIdx * groupW + groupW / 2 - ctx.measureText(shortLbl).width / 2, padTop + plotH + 20);
    });
  } else if (labels.length > 0 && Array.isArray(spec.values) && spec.values.length > 0) {
    const vals = spec.values.map((v) => Number(v || 0));
    const maxVal = Math.max(...vals, 0);
    const minVal = Math.min(...vals, 0);
    const span = Math.max(1e-9, maxVal - minVal);
    const zeroY = padTop + plotH - ((0 - minVal) / span) * plotH;

    if (spec.type === "line") {
      ctx.strokeStyle = "#0f766e";
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      vals.forEach((v, i) => {
        const x = padLeft + (labels.length === 1 ? plotW / 2 : (i / (labels.length - 1)) * plotW);
        const y = padTop + plotH - ((v - minVal) / span) * plotH;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.stroke();

      vals.forEach((v, i) => {
        const x = padLeft + (labels.length === 1 ? plotW / 2 : (i / (labels.length - 1)) * plotW);
        const y = padTop + plotH - ((v - minVal) / span) * plotH;
        ctx.fillStyle = "#0f766e";
        ctx.beginPath();
        ctx.arc(x, y, 4, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = "#1e293b";
        ctx.font = "11px sans-serif";
        ctx.fillText(labels[i], x - ctx.measureText(labels[i]).width / 2, padTop + plotH + 20);
      });
    } else {
      const slotW = plotW / labels.length;
      const barW = Math.max(6, slotW * 0.58);
      vals.forEach((v, i) => {
        const x = padLeft + i * slotW + (slotW - barW) / 2;
        const yVal = padTop + plotH - ((v - minVal) / span) * plotH;
        const top = Math.min(yVal, zeroY);
        const h = Math.abs(yVal - zeroY);
        ctx.fillStyle = palette[i % palette.length];
        ctx.fillRect(x, top, barW, Math.max(1, h));
        ctx.fillStyle = "#1e293b";
        ctx.font = "11px sans-serif";
        const shortLbl = labels[i].length > 16 ? labels[i].slice(0, 15) + "…" : labels[i];
        ctx.fillText(shortLbl, x + barW / 2 - ctx.measureText(shortLbl).width / 2, padTop + plotH + 20);
      });
    }
  }

  fs.writeFileSync(outPath, canvas.toBuffer("image/png"));
});
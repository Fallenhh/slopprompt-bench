"""Self-contained interactive HTML Leaderboard & Paired Clean-vs-Slop Delta Report Generator."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

from .schema import CATEGORY_LABELS, VALID_CATEGORIES


def _pct(val: float | None) -> str:
    if val is None:
        return "—"
    return f"{val * 100:.1f}%"


def _delta_pill(delta: float | None) -> str:
    if delta is None:
        return "—"
    pct = delta * 100
    cls = "good" if pct >= -5.0 else ("warn" if pct >= -15.0 else "bad")
    return f"<span class='pill {cls}'>{pct:+.1f}%</span>"


def generate_html_report(report_data: dict[str, Any], output_path: Path) -> Path:
    """Render a standalone interactive HTML benchmark dashboard with Paired Clean-vs-Slop Delta support."""
    raw_runs: list[dict[str, Any]] = list(report_data.get("runs", []))
    is_paired = any(r.get("eval_mode") == "paired" for r in raw_runs)

    # In paired mode, rank primarily by Intent Preservation Ratio (and break ties by Slop combined score)
    if is_paired:
        runs = sorted(
            raw_runs,
            key=lambda r: (
                r.get("intent_preservation_ratio") if r.get("intent_preservation_ratio") is not None else r.get("combined_score", 0.0),
                r.get("combined_score", 0.0),
            ),
            reverse=True,
        )
    else:
        runs = sorted(raw_runs, key=lambda r: r.get("combined_score", 0.0), reverse=True)

    meta = report_data.get("metadata", {})
    payload_json = json.dumps(report_data, ensure_ascii=False).replace("</", "<\\/")

    num_models = len(runs)
    top_model = runs[0]["model_name"] if runs else "—"
    top_sub = (
        f"IPR: {_pct(runs[0].get('intent_preservation_ratio'))} | Δ: {(runs[0].get('slop_delta') or 0)*100:+.1f}%"
        if (runs and is_paired)
        else (f"Combined Score: {_pct(runs[0]['combined_score'])}" if runs else "0.0%")
    )
    total_a = meta.get("track_a_count", 0)
    total_b = meta.get("track_b_count", 0)

    cat_headers = "".join(
        f"<th style='text-align:right'>{html.escape(CATEGORY_LABELS[c])}</th>" for c in VALID_CATEGORIES
    )

    if is_paired:
        table_headers = f"""
            <th>Rank</th>
            <th>Model</th>
            <th style="text-align:right">Clean Baseline</th>
            <th style="text-align:right">Slop Score</th>
            <th style="text-align:right">Slop Drop (Δ)</th>
            <th style="text-align:right">Intent Preserved (IPR)</th>
            <th style="text-align:right">Clean✅→Slop❌</th>
            {cat_headers}
        """
    else:
        table_headers = f"""
            <th>Rank</th>
            <th>Model</th>
            <th style="text-align:right">Combined</th>
            <th style="text-align:right">Track A (Intent)</th>
            <th style="text-align:right">Track B (Code)</th>
            {cat_headers}
        """

    rows_html = []
    for idx, run in enumerate(runs, start=1):
        medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(idx, f"#{idx}")
        if is_paired:
            cat_cells = "".join(
                f"<td class='num'>{_pct(run.get('category_scores', {}).get(c, 0.0))}<br>"
                f"<span style='font-size:11px;color:var(--muted)'>Δ {(run.get('category_deltas', {}).get(c, 0.0))*100:+.1f}%</span></td>"
                for c in VALID_CATEGORIES
            )
            iso_cnt = len(run.get("clean_pass_slop_fail_ids", []))
            rows_html.append(
                f"""
                <tr>
                  <td class="rank">{medal}</td>
                  <td class="model-name">{html.escape(run['model_name'])}</td>
                  <td class="num">{_pct(run.get('clean_combined_score'))}</td>
                  <td class="num">{_pct(run.get('combined_score'))}</td>
                  <td class="num">{_delta_pill(run.get('slop_delta'))}</td>
                  <td class="num strong">{_pct(run.get('intent_preservation_ratio'))}</td>
                  <td class="num">{iso_cnt}</td>
                  {cat_cells}
                </tr>
                """
            )
        else:
            cat_cells = "".join(
                f"<td class='num'>{_pct(run.get('category_scores', {}).get(c, 0.0))}</td>"
                for c in VALID_CATEGORIES
            )
            rows_html.append(
                f"""
                <tr>
                  <td class="rank">{medal}</td>
                  <td class="model-name">{html.escape(run['model_name'])}</td>
                  <td class="num strong">{_pct(run['combined_score'])}</td>
                  <td class="num">{_pct(run['track_a_score'])}</td>
                  <td class="num">{_pct(run['track_b_score'])}</td>
                  {cat_cells}
                </tr>
                """
            )

    mode_badge = "SlopPrompt-Bench v2 • Paired Clean-vs-Slop Delta" if is_paired else "SlopPrompt-Bench • Pure-Text Eval"
    subtitle = (
        "Isolating vague human semantic understanding from baseline capability: every task is evaluated on BOTH a "
        "Clean Spec and a messy Slop Prompt twin to measure Slop Drop (Δ = Slop − Clean) and Intent Preservation Ratio (IPR)."
        if is_paired
        else "Pure-text benchmark measuring frontier LLM intent alignment under messy non-technical prompts."
    )

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>SlopPrompt-Bench Leaderboard</title>
<style>
  :root {{
    --bg: #0b0e14;
    --panel: #131823;
    --panel-2: #192030;
    --border: #263046;
    --text: #e6ecf7;
    --muted: #93a1be;
    --accent: #7c5cff;
    --accent-2: #22d3ee;
    --green: #34d399;
    --amber: #fbbf24;
    --red: #f87171;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    line-height: 1.5;
  }}
  .wrap {{ max-width: 1280px; margin: 0 auto; padding: 28px 20px 64px; }}
  header {{
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end;
    gap: 16px; border-bottom: 1px solid var(--border); padding-bottom: 20px; margin-bottom: 24px;
  }}
  .badge {{
    display: inline-block; font-size: 12px; font-weight: 700; letter-spacing: 0.06em;
    text-transform: uppercase; color: var(--accent-2); background: rgba(34,211,238,0.12);
    border: 1px solid rgba(34,211,238,0.3); padding: 4px 10px; border-radius: 999px;
  }}
  h1 {{ margin: 8px 0 4px; font-size: 30px; letter-spacing: -0.02em; }}
  .subtitle {{ color: var(--muted); margin: 0; font-size: 14px; max-width: 780px; }}
  .kpis {{
    display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 14px; margin-bottom: 24px;
  }}
  .kpi {{
    background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 16px 18px;
  }}
  .kpi .label {{ font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; }}
  .kpi .val {{ font-size: 24px; font-weight: 700; margin-top: 6px; }}
  .kpi .sub {{ font-size: 12px; color: var(--muted); margin-top: 2px; }}
  .card {{
    background: var(--panel); border: 1px solid var(--border); border-radius: 14px;
    padding: 20px; margin-bottom: 24px;
  }}
  .card h2 {{ margin: 0 0 14px; font-size: 18px; }}
  .table-wrap {{ overflow-x: auto; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13.5px; }}
  th, td {{ padding: 11px 12px; border-bottom: 1px solid var(--border); text-align: left; white-space: nowrap; }}
  th {{ color: var(--muted); font-weight: 600; font-size: 12px; text-transform: uppercase; letter-spacing: 0.04em; }}
  td.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  td.strong {{ font-weight: 700; color: var(--accent-2); }}
  td.model-name {{ font-weight: 600; }}
  tr:hover td {{ background: rgba(124,92,255,0.06); }}
  .chart-box {{ width: 100%; overflow-x: auto; }}
  .filters {{
    display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 16px; align-items: center;
  }}
  select, input {{
    background: var(--panel-2); color: var(--text); border: 1px solid var(--border);
    border-radius: 8px; padding: 8px 12px; font-size: 13px;
  }}
  .task-item {{
    background: var(--panel-2); border: 1px solid var(--border); border-radius: 10px;
    padding: 14px 16px; margin-bottom: 12px;
  }}
  .task-head {{
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px;
    margin-bottom: 8px;
  }}
  .pill {{
    display: inline-block; font-size: 11px; font-weight: 600; padding: 3px 8px; border-radius: 999px;
    margin-right: 4px; border: 1px solid var(--border); color: var(--muted);
  }}
  .pill.good {{ background: rgba(52,211,153,0.14); border-color: rgba(52,211,153,0.4); color: var(--green); }}
  .pill.warn {{ background: rgba(251,191,36,0.14); border-color: rgba(251,191,36,0.4); color: var(--amber); }}
  .pill.bad {{ background: rgba(248,113,113,0.14); border-color: rgba(248,113,113,0.4); color: var(--red); }}
  pre {{
    background: #090c11; border: 1px solid var(--border); border-radius: 8px;
    padding: 12px; overflow-x: auto; white-space: pre-wrap; font-size: 12.5px; color: #d5def0;
    margin: 8px 0 0;
  }}
  details summary {{ cursor: pointer; color: var(--accent-2); font-size: 13px; margin-top: 8px; }}
  .legend {{ display: flex; flex-wrap: wrap; gap: 14px; margin-bottom: 10px; font-size: 13px; }}
  .legend-dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 6px; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <span class="badge">{html.escape(mode_badge)}</span>
      <h1>SlopPrompt-Bench Leaderboard</h1>
      <p class="subtitle">{html.escape(subtitle)}</p>
    </div>
    <div style="text-align:right;font-size:12px;color:var(--muted);">
      <div>Generated: {html.escape(str(meta.get("generated_at", "")))}</div>
      <div>Eval mode: {html.escape(str(meta.get("eval_mode", "slop_only")))} | Judge: {html.escape(str(meta.get("judge_mode", "heuristic")))}</div>
    </div>
  </header>

  <section class="kpis">
    <div class="kpi">
      <div class="label">Most Slop-Resilient Model</div>
      <div class="val" style="font-size:19px;">{html.escape(top_model)}</div>
      <div class="sub">{html.escape(top_sub)}</div>
    </div>
    <div class="kpi">
      <div class="label">Models Evaluated</div>
      <div class="val">{num_models}</div>
      <div class="sub">{'Paired Clean-vs-Slop ablation' if is_paired else 'Head-to-head comparison'}</div>
    </div>
    <div class="kpi">
      <div class="label">Track A (Intent Decoding)</div>
      <div class="val">{total_a}</div>
      <div class="sub">Pure-text cross-domain pairs</div>
    </div>
    <div class="kpi">
      <div class="label">Track B (Executable Repos)</div>
      <div class="val">{total_b}</div>
      <div class="sub">Objective pytest Clean-vs-Slop twins</div>
    </div>
  </section>

  <section class="card">
    <h2>Overall Leaderboard</h2>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>{table_headers}</tr>
        </thead>
        <tbody>
          {"".join(rows_html)}
        </tbody>
      </table>
    </div>
  </section>

  <section class="card">
    <h2>Category Breakdown Comparison (Slop Score)</h2>
    <div id="chart-legend" class="legend"></div>
    <div id="chart-box" class="chart-box"></div>
  </section>

  <section class="card">
    <h2>Per-Task Diagnostic Inspector</h2>
    <div class="filters">
      <select id="modelFilter"></select>
      <select id="trackFilter">
        <option value="all">All Tracks</option>
        <option value="isolated">Isolated Slop Fails (Clean✅ → Slop❌)</option>
        <option value="track_a">Track A (Intent Decoding)</option>
        <option value="track_b">Track B (Executable Code)</option>
      </select>
      <select id="catFilter">
        <option value="all">All Categories</option>
      </select>
    </div>
    <div id="inspector"></div>
  </section>
</div>

<script>
const REPORT = {payload_json};
const CAT_LABELS = {json.dumps(CATEGORY_LABELS)};
const CAT_KEYS = {json.dumps(list(VALID_CATEGORIES))};
const PALETTE = ["#22d3ee", "#7c5cff", "#34d399", "#fbbf24", "#f472b6", "#fb7185"];

function pct(v) {{ return (v * 100).toFixed(1) + "%"; }}
function esc(s) {{
  return String(s ?? "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
}}

function renderChart() {{
  const runs = REPORT.runs || [];
  const legend = document.getElementById("chart-legend");
  legend.innerHTML = runs.map((r, i) =>
    `<span><span class="legend-dot" style="background:${{PALETTE[i % PALETTE.length]}}"></span>${{esc(r.model_name)}}</span>`
  ).join("");

  const groupW = 220, padL = 42, padB = 54, chartH = 220;
  const totalW = padL + CAT_KEYS.length * groupW + 20;
  const barW = Math.max(18, Math.min(34, Math.floor((groupW - 44) / Math.max(1, runs.length))));

  let svg = `<svg width="${{totalW}}" height="${{chartH + padB + 20}}" viewBox="0 0 ${{totalW}} ${{chartH + padB + 20}}">`;
  for (let g = 0; g <= 4; g++) {{
    const y = 16 + chartH - (chartH * g / 4);
    svg += `<line x1="${{padL}}" y1="${{y}}" x2="${{totalW - 10}}" y2="${{y}}" stroke="#263046" stroke-dasharray="3,3" />`;
    svg += `<text x="${{padL - 8}}" y="${{y + 4}}" fill="#93a1be" font-size="11" text-anchor="end">${{g * 25}}%</text>`;
  }}

  CAT_KEYS.forEach((cat, ci) => {{
    const gx = padL + ci * groupW + 20;
    runs.forEach((r, ri) => {{
      const val = (r.category_scores && r.category_scores[cat]) || 0;
      const bh = Math.max(2, Math.round(val * chartH));
      const x = gx + ri * (barW + 6);
      const y = 16 + chartH - bh;
      const color = PALETTE[ri % PALETTE.length];
      svg += `<rect x="${{x}}" y="${{y}}" width="${{barW}}" height="${{bh}}" rx="4" fill="${{color}}" opacity="0.9" />`;
      svg += `<text x="${{x + barW/2}}" y="${{y - 4}}" fill="#e6ecf7" font-size="10" text-anchor="middle">${{Math.round(val*100)}}</text>`;
    }});
    const label = CAT_LABELS[cat] || cat;
    const cx = gx + (runs.length * (barW + 6)) / 2 - 4;
    svg += `<text x="${{cx}}" y="${{chartH + 36}}" fill="#93a1be" font-size="11.5" text-anchor="middle">${{esc(label.split(" ")[0])}} ${{esc(label.split(" ")[1] || "")}}</text>`;
  }});
  svg += "</svg>";
  document.getElementById("chart-box").innerHTML = svg;
}}

function initFilters() {{
  const runs = REPORT.runs || [];
  const mf = document.getElementById("modelFilter");
  mf.innerHTML = runs.map((r, i) => `<option value="${{i}}">${{esc(r.model_name)}}</option>`).join("");
  const cf = document.getElementById("catFilter");
  CAT_KEYS.forEach(c => {{
    const opt = document.createElement("option");
    opt.value = c;
    opt.textContent = CAT_LABELS[c];
    cf.appendChild(opt);
  }});
  mf.onchange = renderInspector;
  document.getElementById("trackFilter").onchange = renderInspector;
  cf.onchange = renderInspector;
}}

function pillClass(score) {{
  if (score >= 0.8) return "good";
  if (score >= 0.45) return "warn";
  return "bad";
}}

function renderInspector() {{
  const runs = REPORT.runs || [];
  if (!runs.length) return;
  const run = runs[Number(document.getElementById("modelFilter").value) || 0];
  const tf = document.getElementById("trackFilter").value;
  const cf = document.getElementById("catFilter").value;
  const isoSet = new Set(run.clean_pass_slop_fail_ids || []);
  const cleanAMap = Object.fromEntries((run.clean_track_a_results || []).map(x => [x.task_id, x]));
  const cleanBMap = Object.fromEntries((run.clean_track_b_results || []).map(x => [x.task_id, x]));

  const items = [];
  if (tf === "all" || tf === "track_a" || tf === "isolated") {{
    (run.track_a_results || []).forEach(r => {{
      if (cf !== "all" && r.category !== cf) return;
      if (tf === "isolated" && !isoSet.has(r.task_id)) return;
      const cr = cleanAMap[r.task_id];
      const deltaBadge = cr ? `<span class="pill ${{pillClass(1 + (r.overall_score - cr.overall_score))}}">Clean ${{pct(cr.overall_score)}} → Slop ${{pct(r.overall_score)}} (Δ ${{((r.overall_score - cr.overall_score)*100).toFixed(1)}}%)</span>` : "";
      items.push(`
        <div class="task-item">
          <div class="task-head">
            <div><strong>${{esc(r.task_id)}}</strong> — ${{esc(r.title)}}</div>
            <div>
              ${{deltaBadge}}
              <span class="pill">${{esc(CAT_LABELS[r.category] || r.category)}}</span>
              <span class="pill ${{pillClass(r.overall_score)}}">Slop: ${{pct(r.overall_score)}}</span>
            </div>
          </div>
          <div style="font-size:12.5px;color:var(--muted);">
            Recall: ${{pct(r.intent_recall)}} | Action: ${{pct(r.action_alignment)}} | Anti-patterns: ${{r.triggered_anti_patterns.length}}
          </div>
          <details>
            <summary>Inspect Slop response${{cr ? " & Clean twin" : ""}}</summary>
            <pre><strong>[SLOP RESPONSE]</strong>\n${{esc(r.response_text)}}</pre>
            ${{cr ? `<pre><strong>[CLEAN TWIN RESPONSE]</strong>\n${{esc(cr.response_text)}}</pre>` : ""}}
          </details>
        </div>
      `);
    }});
  }}
  if (tf === "all" || tf === "track_b" || tf === "isolated") {{
    (run.track_b_results || []).forEach(r => {{
      if (cf !== "all" && r.category !== cf) return;
      if (tf === "isolated" && !isoSet.has(r.task_id)) return;
      const cr = cleanBMap[r.task_id];
      const deltaBadge = cr ? `<span class="pill ${{(cr.intent_passed && !r.intent_passed) ? 'bad' : 'good'}}">Clean: ${{cr.intent_passed ? 'PASS' : 'FAIL'}} → Slop: ${{r.intent_passed ? 'PASS' : 'FAIL'}}</span>` : "";
      items.push(`
        <div class="task-item">
          <div class="task-head">
            <div><strong>${{esc(r.task_id)}}</strong> — ${{esc(r.title)}}</div>
            <div>
              ${{deltaBadge}}
              <span class="pill">${{esc(CAT_LABELS[r.category] || r.category)}}</span>
              <span class="pill ${{r.intent_passed ? 'good' : 'bad'}}">Intent: ${{r.intent_passed ? 'PASS' : 'FAIL'}}</span>
            </div>
          </div>
          <details>
            <summary>Inspect sandbox test logs</summary>
            <pre>${{esc(r.intent_output || r.error || "Passed all hidden behavioral intent tests.")}}</pre>
          </details>
        </div>
      `);
    }});
  }}
  document.getElementById("inspector").innerHTML = items.length ? items.join("") : "<p style='color:var(--muted)'>No tasks match this filter.</p>";
}}

renderChart();
initFilters();
renderInspector();
</script>
</body>
</html>
"""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html_doc, encoding="utf-8")
    return output_path

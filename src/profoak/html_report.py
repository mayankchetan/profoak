"""Self-contained, interactive HTML report template (inline CSS + JS only).

report.py computes the rollups/phases/text; this module only turns that data
into a single HTML string. Nothing here talks to the filesystem.
"""
import json
from html import escape

from .folded import FoldedProfile
from .rollup import Rollup

_PALETTE = ["#d97b4a", "#d9a04a", "#c9b458", "#8faa5b", "#5b8dd6", "#9a6fb8"]


def _embed_json(data) -> str:
    """json.dumps, safe to embed inside a <script> block."""
    return json.dumps(data).replace("</", "<\\/")


def _build_trie_json(profile: FoldedProfile) -> dict:
    """Trie of {name, value, children:[...]} sorted alphabetically per level,
    matching flamegraph.render_svg's determinism.
    """
    root: dict = {"name": "root", "value": 0, "children": {}}
    for stack, count in profile.items():
        root["value"] += count
        node = root
        for frame in stack:
            node = node["children"].setdefault(frame, {"name": frame, "value": 0,
                                                          "children": {}})
            node["value"] += count

    def freeze(node: dict) -> dict:
        return {
            "name": node["name"],
            "value": node["value"],
            "children": [freeze(node["children"][k]) for k in sorted(node["children"])],
        }

    return freeze(root)


def _module_rows(rollup: Rollup, top_n: int) -> str:
    """Sortable / expandable module table for one phase."""
    total = rollup.total_samples or 1
    rows = []
    for idx, (name, entry) in enumerate(rollup.sorted_modules()):
        pct = 100 * entry.self_samples / total
        rows.append(
            f'<tr class="mod-row" data-target="detail-{idx}" data-pct="{pct:.4f}">'
            f'<td class="mod-name"><span class="twisty">&#9656;</span> {escape(name)}</td>'
            f'<td class="bar-cell"><div class="bar"><div class="bar-fill" '
            f'style="width:{pct:.2f}%"></div></div></td>'
            f'<td class="num">{pct:5.1f}%</td>'
            f'<td class="num">{entry.self_samples}</td>'
            "</tr>"
        )
        sub_parts = []
        for lib, n in sorted(entry.libraries.items(), key=lambda kv: -kv[1]):
            sub_parts.append(
                f'<tr><td class="sub-label">of which: {escape(lib)}</td>'
                f'<td></td><td class="num">{100 * n / total:.1f}%</td>'
                f'<td class="num">{n}</td></tr>'
            )
        top = sorted(entry.routines.items(), key=lambda kv: -kv[1])[:top_n]
        for routine, n in top:
            sub_parts.append(
                f'<tr><td class="sub-label">{escape(routine)}</td>'
                f'<td></td><td class="num">{100 * n / total:.1f}%</td>'
                f'<td class="num">{n}</td></tr>'
            )
        if name == "Other":
            rest = sorted(
                ((sym, n) for sym, n in entry.routines.items() if (sym, n) not in top),
                key=lambda kv: -kv[1],
            )
            for sym, n in rest:
                sub_parts.append(
                    f'<tr><td class="sub-label">{escape(sym)}</td>'
                    f'<td></td><td class="num">{100 * n / total:.1f}%</td>'
                    f'<td class="num">{n}</td></tr>'
                )
        if not sub_parts:
            sub_parts.append(
                '<tr><td class="sub-label"><em>no routine breakdown</em></td>'
                "<td></td><td></td><td></td></tr>"
            )
        rows.append(
            f'<tr class="detail-row" id="detail-{idx}" style="display:none">'
            f'<td colspan="4"><table class="sub-table">{"".join(sub_parts)}'
            "</table></td></tr>"
        )
    return "".join(rows)


def _module_table(title: str, rollup: Rollup, top_n: int) -> str:
    if rollup.total_samples == 0:
        return (
            f'<section class="phase"><h2>{escape(title)}</h2>'
            '<p class="empty-note">no samples captured for this phase</p></section>'
        )
    return (
        f'<section class="phase"><h2>{escape(title)}</h2>'
        '<table class="mod-table" data-sortable="1">'
        '<thead><tr>'
        '<th>Module</th><th>Share</th>'
        '<th class="sortable" data-key="pct">% &#8645;</th><th>Samples</th>'
        "</tr></thead><tbody>"
        f"{_module_rows(rollup, top_n)}"
        "</tbody></table></section>"
    )


def _flamegraph_section(phase_key: str, title: str, profile: FoldedProfile,
                         caveat: str | None = None) -> str:
    if caveat:
        return (
            f'<section class="phase"><h2>{escape(title)} flamegraph</h2>'
            f'<p class="empty-note">{escape(caveat)}</p></section>'
        )
    trie = _build_trie_json(profile)
    return (
        f'<section class="phase"><h2>{escape(title)} flamegraph</h2>'
        f'<div class="flame-wrap" data-phase="{phase_key}">'
        f'<div class="flame-toolbar">'
        f'<button class="flame-reset" data-phase="{phase_key}">&#8635; reset zoom</button>'
        f'<span class="flame-breadcrumb" id="crumb-{phase_key}">root</span>'
        "</div>"
        f'<div class="flame-canvas" id="flame-{phase_key}"></div>'
        f'<div class="flame-tooltip" id="tip-{phase_key}">hover a frame for details</div>'
        "</div>"
        f'<script type="application/json" id="trie-{phase_key}">'
        f"{_embed_json(trie)}</script>"
        "</section>"
    )


_CSS = """
:root { color-scheme: light; }
* { box-sizing: border-box; }
body {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
  background: #f5f6f8; color: #1b1f24; margin: 0; padding: 32px 16px;
}
.wrap { max-width: 1100px; margin: 0 auto; }
h1 { font-size: 1.5rem; margin: 0 0 4px 0; }
h2 { font-size: 1.15rem; margin: 0 0 12px 0; color: #2a2f36; }
.card {
  background: #fff; border: 1px solid #e1e4e8; border-radius: 8px;
  padding: 20px 24px; margin-bottom: 20px; box-shadow: 0 1px 2px rgba(0,0,0,0.04);
}
.meta-grid {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 8px 20px; margin-top: 12px; font-size: 0.9rem;
}
.meta-grid dt { color: #6a737d; font-weight: 600; }
.meta-grid dd { margin: 0; }
.banner {
  background: #fdecea; border: 1px solid #f5c2c0; color: #86181d;
  border-radius: 6px; padding: 10px 14px; font-weight: 600; margin-top: 14px;
}
.chips { margin-top: 12px; display: flex; flex-wrap: wrap; gap: 6px; }
.chip {
  background: #eef1f4; color: #444c56; border-radius: 999px;
  padding: 3px 10px; font-size: 0.8rem;
}
.phase { margin-bottom: 26px; }
.mod-table { width: 100%; border-collapse: collapse; background: #fff;
  border: 1px solid #e1e4e8; border-radius: 8px; overflow: hidden; }
.mod-table th, .mod-table td { padding: 8px 12px; text-align: left; font-size: 0.88rem; }
.mod-table thead th { background: #f0f2f5; border-bottom: 1px solid #e1e4e8;
  font-weight: 600; color: #444c56; }
.mod-table th.sortable { cursor: pointer; user-select: none; }
.mod-table th.sortable:hover { color: #0969da; }
.mod-row { cursor: pointer; border-top: 1px solid #eef0f2; }
.mod-row:hover { background: #f6f8fa; }
.mod-row.expanded .twisty { transform: rotate(90deg); display: inline-block; }
.twisty { display: inline-block; transition: transform 0.1s ease; width: 10px; }
.num { text-align: right; font-variant-numeric: tabular-nums; }
.bar-cell { width: 200px; }
.bar { background: #eef0f2; border-radius: 4px; height: 10px; overflow: hidden; }
.bar-fill { background: #5b8dd6; height: 100%; }
.detail-row td { background: #fafbfc; padding: 4px 12px 10px 32px; }
.sub-table { width: 100%; border-collapse: collapse; font-size: 0.82rem; color: #444c56; }
.sub-table td { padding: 3px 8px; }
.sub-label { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
.empty-note { color: #6a737d; font-style: italic; }
.flame-wrap { background: #fff; border: 1px solid #e1e4e8; border-radius: 8px;
  padding: 12px; }
.flame-toolbar { display: flex; align-items: center; gap: 12px; margin-bottom: 8px; }
.flame-reset { border: 1px solid #d0d7de; background: #f6f8fa; border-radius: 6px;
  padding: 4px 10px; font-size: 0.82rem; cursor: pointer; }
.flame-reset:hover { background: #eef1f4; }
.flame-breadcrumb { font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 0.82rem; color: #57606a; word-break: break-all; }
.flame-canvas { position: relative; height: 360px; overflow: hidden; }
.flame-frame { position: absolute; box-sizing: border-box; border-right: 1px solid #fff;
  font-size: 11px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  color: #1b1f24; overflow: hidden; white-space: nowrap; cursor: pointer; }
.flame-frame span { padding-left: 3px; line-height: 18px; }
.flame-tooltip { margin-top: 8px; font-size: 0.82rem; color: #24292f;
  background: #f6f8fa; border: 1px solid #e1e4e8; border-radius: 6px; padding: 6px 10px;
  min-height: 1.2em; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
footer { color: #8a8f98; font-size: 0.78rem; margin-top: 24px; }
"""

_JS_TEMPLATE = """
(function () {
  "use strict";
  var PALETTE = __PALETTE__;
  var ROW_H = 18;

  // --- module table: expand/collapse + click-to-sort by % -----------------
  document.querySelectorAll(".mod-row").forEach(function (row) {
    row.addEventListener("click", function () {
      var target = document.getElementById(row.getAttribute("data-target"));
      if (!target) return;
      var show = target.style.display === "none";
      target.style.display = show ? "table-row" : "none";
      row.classList.toggle("expanded", show);
    });
  });

  document.querySelectorAll("th.sortable").forEach(function (th) {
    var asc = false;
    th.addEventListener("click", function () {
      var table = th.closest("table");
      var tbody = table.querySelector("tbody");
      var groups = [];
      var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr"));
      rows.forEach(function (r) {
        if (r.classList.contains("mod-row")) {
          groups.push({ head: r, detail: r.nextElementSibling,
                        pct: parseFloat(r.getAttribute("data-pct")) || 0 });
        }
      });
      asc = !asc;
      groups.sort(function (a, b) { return asc ? a.pct - b.pct : b.pct - a.pct; });
      groups.forEach(function (g) {
        tbody.appendChild(g.head);
        if (g.detail) tbody.appendChild(g.detail);
      });
    });
  });

  // --- flamegraphs ----------------------------------------------------------
  function buildFlame(phase) {
    var dataEl = document.getElementById("trie-" + phase);
    if (!dataEl) return;
    var root = JSON.parse(dataEl.textContent);
    var canvas = document.getElementById("flame-" + phase);
    var tip = document.getElementById("tip-" + phase);
    var crumb = document.getElementById("crumb-" + phase);
    var zoomed = root;
    var path = ["root"];

    function render() {
      canvas.innerHTML = "";
      var total = zoomed.value || 1;
      var maxDepth = 0;
      (function measure(node, depth) {
        maxDepth = Math.max(maxDepth, depth);
        node.children.forEach(function (c) { measure(c, depth + 1); });
      })(zoomed, 0);
      var height = (maxDepth + 1) * ROW_H;
      canvas.style.height = height + "px";
      var width = canvas.clientWidth || 1000;

      function place(node, x, w, depth) {
        var y = height - (depth + 1) * ROW_H;
        var el = document.createElement("div");
        el.className = "flame-frame";
        el.style.left = x + "px";
        el.style.top = y + "px";
        el.style.width = Math.max(w, 1) + "px";
        el.style.height = (ROW_H - 1) + "px";
        el.style.background = PALETTE[depth % PALETTE.length];
        if (w >= 40) {
          var label = document.createElement("span");
          label.textContent = node.name;
          el.appendChild(label);
        }
        var pct = 100 * node.value / total;
        el.addEventListener("mouseenter", function () {
          tip.textContent = node.name + " - " + node.value + " samples, " +
                             pct.toFixed(1) + "%";
        });
        el.addEventListener("click", function (ev) {
          ev.stopPropagation();
          zoomed = node;
          path.push(node.name);
          crumb.textContent = path.join(" / ");
          render();
        });
        canvas.appendChild(el);
        var cursor = x;
        node.children.forEach(function (child) {
          var cw = w * child.value / (node.value || 1);
          place(child, cursor, cw, depth + 1);
          cursor += cw;
        });
      }
      place(zoomed, 0, width, 0);
    }

    document.querySelectorAll('.flame-reset[data-phase="' + phase + '"]').forEach(
      function (btn) {
        btn.addEventListener("click", function () {
          zoomed = root;
          path = ["root"];
          crumb.textContent = "root";
          render();
        });
      }
    );
    crumb.textContent = "root";
    render();
    window.addEventListener("resize", render);
  }

  document.querySelectorAll(".flame-canvas").forEach(function (el) {
    buildFlame(el.id.replace(/^flame-/, ""));
  });
})();
"""


def render_html(meta, march: Rollup, init_rollup: Rollup, run_total: int,
                 march_profile: FoldedProfile, init_profile: FoldedProfile,
                 low_sample_threshold: int, top_n: int) -> str:
    banner = ""
    if meta.sample_count < low_sample_threshold:
        banner = (
            '<div class="banner">LOW CONFIDENCE: only '
            f"{meta.sample_count} samples (&lt; {low_sample_threshold}); "
            "consider a longer TMax</div>"
        )
    chips = "".join(f'<span class="chip">{escape(n)}</span>' for n in meta.notes)
    chips_html = f'<div class="chips">{chips}</div>' if chips else ""

    init_total = init_rollup.total_samples
    init_caveat = None
    if init_total == 0:
        init_caveat = ("Init phase: no samples captured (attach-based collectors "
                        "do not see initialization)")
        init_summary = f"<p>{escape(init_caveat)}</p>"
    else:
        init_summary = (
            f"<p>{init_total} samples "
            f"({100 * init_total / (run_total or 1):.1f}% of run)</p>"
        )

    head = (
        "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        f"<title>profoak - {escape(meta.case_name)}</title>"
        f"<style>{_CSS}</style></head><body><div class='wrap'>"
    )

    header_card = (
        "<div class='card'>"
        f"<h1>profoak report - {escape(meta.case_name)}</h1>"
        "<dl class='meta-grid'>"
        f"<div><dt>Collector</dt><dd>{escape(meta.collector)}</dd></div>"
        f"<div><dt>Platform</dt><dd>{escape(meta.platform)}</dd></div>"
        f"<div><dt>Wall time</dt><dd>{meta.wall_time_s:.1f}s</dd></div>"
        f"<div><dt>Samples</dt><dd>{meta.sample_count}</dd></div>"
        f"<div><dt>Timestamp</dt><dd>{escape(meta.timestamp)}</dd></div>"
        "</dl>"
        f"{banner}{chips_html}"
        "</div>"
    )

    march_section = _module_table("Time-marching phase (default rollup)", march, top_n)
    init_section = (
        f"<section class='phase'><h2>Init phase</h2>{init_summary}"
        + (_module_table("", init_rollup, top_n) if init_total else "")
        + "</section>"
    ) if init_total else (
        f"<section class='phase'><h2>Init phase</h2>{init_summary}</section>"
    )

    march_flame = _flamegraph_section("march", "Time-marching", march_profile)
    init_flame = _flamegraph_section("init", "Init", init_profile, caveat=init_caveat)

    js = _JS_TEMPLATE.replace("__PALETTE__", _embed_json(_PALETTE))
    script = f"<script>{js}</script>"

    tail = (
        "<footer>generated by profoak</footer>"
        "</div>" + script + "</body></html>"
    )

    return (
        head + header_card + march_section + init_section
        + march_flame + init_flame + tail
    )

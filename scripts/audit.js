/* dynamic-article 版面与动效审计。由 check.py 注入到页面副本中运行，结果以 JSON 写入页面末尾的 pre#__audit。
   不依赖 requestAnimationFrame：直接调用 window.seek(t)。 */
function __auditRun() {
  const out = { errors: [], warnings: [], info: {} };
  const E = (m) => out.errors.push(m), W = (m) => out.warnings.push(m);
  const page = document.getElementById("page");
  function finish() {
    const pre = document.createElement("pre");
    pre.id = "__audit";
    pre.textContent = JSON.stringify(out);
    document.body.appendChild(pre);
    document.title = "AUDIT_DONE";
  }
  try {
    if (!page) { E("找不到 #page"); return finish(); }
    if (page.offsetWidth !== 1080 || page.offsetHeight !== 1440) E(`#page 尺寸应为 1080×1440，实际 ${page.offsetWidth}×${page.offsetHeight}`);
    if (typeof window.seek !== "function") E("缺少 window.seek(t)：动效无法确定性定位");
    const TL = window.TIMELINE;
    if (!TL || !Array.isArray(TL.steps)) E("缺少 window.TIMELINE.steps（讲解步）");

    // 去掉缩放，按页面坐标测量
    const prevT = page.style.transform;
    page.style.transform = "none";
    const pr = page.getBoundingClientRect();
    const rel = (r) => ({ l: r.left - pr.left, t: r.top - pr.top, r: r.right - pr.left, b: r.bottom - pr.top, w: r.width, h: r.height });
    const label = (el) => {
      let s = el.tagName.toLowerCase();
      if (el.id) s += "#" + el.id;
      else if (el.classList && el.classList.length) s += "." + [...el.classList].join(".");
      const txt = (el.textContent || "").trim().replace(/\s+/g, " ").slice(0, 24);
      return txt ? `${s}「${txt}」` : s;
    };

    // 1. 越界：内容超出纸面（竖排出处除外）
    const cs = getComputedStyle(page);
    const pad = { l: parseFloat(cs.paddingLeft), r: parseFloat(cs.paddingRight), t: parseFloat(cs.paddingTop), b: parseFloat(cs.paddingBottom) };
    const blocks = page.querySelectorAll("header, h1, p, section, table, .fig-panel, .algo, footer, .col, .figs-row, .abs-row, .body");
    let overflowCount = 0;
    blocks.forEach((el) => {
      if (el.closest(".margin-note")) return;
      const r = rel(el.getBoundingClientRect());
      if (r.w === 0 && r.h === 0) return;
      if (r.r > 1080 - pad.r + 1.5 || r.l < pad.l - 1.5 || r.b > 1440 - pad.b + 1.5 || r.t < pad.t - 1.5) {
        if (overflowCount++ < 8) E(`越界：${label(el)} 位于 [${r.l.toFixed(0)},${r.t.toFixed(0)}]-[${r.r.toFixed(0)},${r.b.toFixed(0)}]，超出纸面内容区`);
      }
    });
    // 栏内溢出
    page.querySelectorAll(".col").forEach((col, i) => {
      if (col.scrollHeight > col.clientHeight + 2) E(`第 ${i + 1} 栏内容溢出 ${col.scrollHeight - col.clientHeight}px（正文太长或图太高）`);
    });
    const footer = page.querySelector("footer");
    if (footer) {
      const fr = rel(footer.getBoundingClientRect());
      if (fr.b > 1440 - pad.b + 1.5) E(`页脚被挤出纸面（底边 ${fr.b.toFixed(0)}px）`);
    } else W("没有页脚");

    // 2. 留白：栏内子元素之间或栏底的大块空白
    page.querySelectorAll(".col").forEach((col, ci) => {
      const kids = [...col.children].filter((k) => k.offsetHeight > 0);
      const cr = rel(col.getBoundingClientRect());
      let prev = cr.t;
      kids.forEach((k) => {
        const r = rel(k.getBoundingClientRect());
        if (r.t - prev > 26) W(`第 ${ci + 1} 栏 ${label(k)} 上方空白 ${Math.round(r.t - prev)}px（原片栏内几乎没有大空白）`);
        prev = Math.max(prev, r.b);
      });
      const tail = cr.b - prev;
      if (tail > 26) W(`第 ${ci + 1} 栏底部空白 ${Math.round(tail)}px：补正文或放大末尾图，让两栏同时到底`);
      out.info[`col${ci + 1}_bottom_gap`] = Math.round(tail);
    });

    // 3. SVG 文本：超出 viewBox / 相互重叠
    const svgs = page.querySelectorAll("svg");
    let svgOverlap = 0;
    svgs.forEach((svg, si) => {
      const vb = svg.viewBox && svg.viewBox.baseVal;
      if (!vb || !vb.width) return;
      const owner = svg.closest("[id]");
      const name = owner ? "#" + owner.id : `svg[${si}]`;
      const texts = [...svg.querySelectorAll("text")].filter((t) => t.getComputedTextLength && t.getComputedTextLength() > 0);
      const boxes = texts.map((t) => {
        let b; try { b = t.getBBox(); } catch (e) { return null; }
        // 处理祖先 transform（只考虑平移/旋转后的包围盒）
        const m = t.getCTM && t.getCTM(), sm = svg.getCTM && svg.getCTM();
        if (m && sm) {
          const inv = sm.inverse().multiply(m);
          const pts = [[b.x, b.y], [b.x + b.width, b.y], [b.x, b.y + b.height], [b.x + b.width, b.y + b.height]].map(([x, y]) => ({ x: inv.a * x + inv.c * y + inv.e, y: inv.b * x + inv.d * y + inv.f }));
          const xs = pts.map((p) => p.x), ys = pts.map((p) => p.y);
          b = { x: Math.min(...xs), y: Math.min(...ys), width: Math.max(...xs) - Math.min(...xs), height: Math.max(...ys) - Math.min(...ys) };
        }
        return { t, b };
      }).filter(Boolean);
      boxes.forEach(({ t, b }) => {
        if (b.x < vb.x - 1 || b.y < vb.y - 1 || b.x + b.width > vb.x + vb.width + 1 || b.y + b.height > vb.y + vb.height + 1)
          E(`${name} 中文字「${t.textContent.trim().slice(0, 16)}」超出 viewBox（会被裁切或压到相邻元素）`);
      });
      for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
        const a = boxes[i].b, b = boxes[j].b;
        const ix = Math.min(a.x + a.width, b.x + b.width) - Math.max(a.x, b.x);
        const iy = Math.min(a.y + a.height, b.y + b.height) - Math.max(a.y, b.y);
        if (ix > 1 && iy > 1) {
          const area = ix * iy, small = Math.min(a.width * a.height, b.width * b.height);
          if (small > 0 && area / small > 0.25 && svgOverlap++ < 10)
            W(`${name} 文字重叠：「${boxes[i].t.textContent.trim().slice(0, 12)}」与「${boxes[j].t.textContent.trim().slice(0, 12)}」`);
        }
      }
      if (svg.querySelector("sub, sup")) E(`${name} 的 SVG 里出现 HTML <sub>/<sup>：改用 <tspan baseline-shift>`);
    });

    // 4. 播放条不得遮挡纸面（按真实窗口与真实缩放）
    page.style.transform = prevT;
    const chrome = document.querySelector("#chrome .bar");
    if (chrome && getComputedStyle(document.querySelector("#chrome")).display !== "none") {
      const a = chrome.getBoundingClientRect(), p = page.getBoundingClientRect();
      const ov = Math.min(a.bottom, p.bottom) - Math.max(a.top, p.top);
      const ox = Math.min(a.right, p.right) - Math.max(a.left, p.left);
      if (ov > 0 && ox > 0) E(`播放条与纸面重叠 ${ov.toFixed(0)}px（窗口 ${innerWidth}×${innerHeight}）：fit() 要为底部控制条留空`);
    }

    // 5. 动效：确定性、讲解步覆盖、首帧可读
    if (typeof window.seek === "function" && TL) {
      const animSel = "[data-step],[data-seq],[data-hit],[data-ride],[data-appear]";
      const anim = [...page.querySelectorAll(animSel)];
      out.info.animated_elements = anim.length;
      const snap = () => anim.map((el) => (el.getAttribute("style") || "") + "|" + (el.getAttribute("transform") || "") + "|" + el.className.baseVal + el.className).join("\n");
      const probes = [0, 2.7, 7.9, 13.3, 21.1];
      let nondet = 0;
      probes.forEach((t) => {
        window.seek(t); const a = snap();
        window.seek(t + 5.3); window.seek(t + 11.1);
        window.seek(t); const b = snap();
        if (a !== b) nondet++;
      });
      if (nondet) E(`seek 不确定：${nondet}/${probes.length} 个时刻重复定位结果不同`);
      // CSS transition/animation 会让 ?t= 截图落在过渡中途
      let trans = 0;
      anim.concat(anim.flatMap((el) => [...el.querySelectorAll("*")]).slice(0, 400)).forEach((el) => {
        const s = getComputedStyle(el);
        const td = s.transitionDuration.split(",").some((v) => parseFloat(v) > 0);
        const ad = s.animationName && s.animationName !== "none";
        if (td || ad) trans++;
      });
      if (trans) E(`${trans} 个动效元素带 CSS transition/animation：截图会落在过渡中途，状态应由 seek(t) 直接算出`);
      if (anim.length < 12) W(`动效元素只有 ${anim.length} 个：原片是多路并行局部动效`);

      // 讲解步：每步都要同时点亮正文和图
      const isFig = (el) => !!el.closest("svg");
      TL.steps.forEach((s) => {
        const ts = anim.filter((el) => el.dataset.step && el.dataset.step.trim().split(/[\s,]+/).map(Number).includes(s.id));
        const nText = ts.filter((el) => !isFig(el)).length, nFig = ts.filter(isFig).length;
        if (!ts.length) E(`讲解步 ${s.id}（${s.label || ""}）没有任何 data-step 目标`);
        else if (!nText) W(`讲解步 ${s.id}（${s.label || ""}）没有正文目标：正文与图应同时亮`);
        else if (!nFig) W(`讲解步 ${s.id}（${s.label || ""}）没有图目标：正文与图应同时亮`);
      });
      const steps = [...TL.steps].sort((a, b) => a.from - b.from);
      for (let i = 1; i < steps.length; i++) if (steps[i].from < steps[i - 1].to - 0.01) W(`讲解步 ${steps[i - 1].id} 与 ${steps[i].id} 时间重叠`);
      const covered = steps.reduce((acc, s) => acc + (s.to - s.from), 0);
      out.info.steps = steps.length;
      out.info.step_coverage = +(covered / TL.duration).toFixed(2);
      if (covered / TL.duration < 0.7) W(`讲解步只覆盖了 ${(covered / TL.duration * 100).toFixed(0)}% 的时长：中间会有大段「没人在讲」`);

      // 同一时刻有多少路在动（多路重叠，不是幻灯片）
      const lanes = (t) => {
        window.seek(t);
        const on = new Set();
        anim.forEach((el) => {
          const k = parseFloat(el.style.getPropertyValue("--k") || el.style.opacity || "0");
          if (el.dataset.ride) { if (parseFloat(el.style.opacity || "1") > 0.5) on.add("ride:" + el.dataset.ride); return; }
          if (k > 0.5 && !el.dataset.appear) on.add(el.dataset.step ? "step" : el.dataset.seq ? "seq:" + el.dataset.seq.split(":")[0] : el.dataset.hit ? "hit" : "x");
        });
        return on.size;
      };
      const laneCounts = [1, 5, 9, 13, 17, 21].map(lanes);
      out.info.parallel_lanes = laneCounts;
      if (Math.min(...laneCounts) < 2) W(`有时刻只有 ${Math.min(...laneCounts)} 路在动：原片任何时刻都有多路局部动效`);

      // 算法框游标：原片一次只亮一行
      const algoLines = [...page.querySelectorAll(".algo .ln, .algo [data-seq], .algo [data-step]")].filter((el, i, arr) => arr.indexOf(el) === i);
      if (algoLines.length) {
        let maxLit = 0, at = 0;
        for (let t = 0.5; t < TL.duration; t += 1) {
          window.seek(t);
          const n = algoLines.filter((el) => parseFloat(el.style.getPropertyValue("--k") || "0") > 0.5).length;
          if (n > maxLit) { maxLit = n; at = t; }
        }
        out.info.algo_max_lit_lines = maxLit;
        if (maxLit > 1) W(`算法框在 t≈${at}s 同时亮 ${maxLit} 行：游标应一次只亮一行（讲解步要强调多行时，用 data-step 点亮旁边的注释或图，不要整段铺亮）`);
      }

      // 首帧可读：t=0 图里不能大面积透明 / 柱子为零高
      window.seek(0);
      const figAnim = anim.filter(isFig).filter((el) => !el.dataset.ride && !el.classList.contains("hl-on"));
      const faint = figAnim.filter((el) => parseFloat(getComputedStyle(el).opacity) < 0.35).length;
      if (figAnim.length && faint / figAnim.length > 0.4) W(`t=0 时 ${faint}/${figAnim.length} 个图元近乎透明：起始帧就应看得懂`);
      const zeroBars = [...page.querySelectorAll("svg rect")].filter((r) => r.getAttribute("height") === "0" || parseFloat(r.getAttribute("height")) < 0.5).length;
      if (zeroBars > 2) W(`t=0 时有 ${zeroBars} 个零高度矩形（柱子从 0 长起？）：柱子应常驻，只做强调`);
    }

    // 6. 自包含、外链、品牌
    const ext = [...document.querySelectorAll("[src],[href],link[rel=stylesheet]")].filter((el) => {
      const v = el.getAttribute("src") || el.getAttribute("href") || "";
      return /^(https?:)?\/\//.test(v) && el.tagName !== "A";
    });
    if (ext.length) E(`引用了 ${ext.length} 个外部资源（${ext.map((e) => e.getAttribute("src") || e.getAttribute("href")).slice(0, 3).join(", ")}）：必须自包含`);
    const css = [...document.querySelectorAll("style")].map((s) => s.textContent).join("\n");
    if (/@import|url\(\s*['"]?https?:/.test(css)) E("CSS 里有 @import 或远程 url()：必须自包含");
    const brandArea = (page.querySelector("header") || page).textContent;
    const marks = brandArea.match(/Google|DeepMind|OpenAI|Anthropic|Microsoft|Meta AI/g);
    if (marks) W(`页眉出现第三方品牌「${[...new Set(marks)].join("、")}」：未经授权不要放商标`);
    const markEl = page.querySelector(".mark");
    if (!markEl) W("页眉没有 .mark 作者图标");
    else {
      out.info.author_mark = markEl.dataset.harness || "neutral";
      if (!markEl.dataset.harness) W("作者图标仍是模板里的中性印章：运行 scripts/mark.py apply 嵌入当前 harness 的图标（识别不出时在交付说明里写明）");
      const img = markEl.querySelector("img");
      if (img && !/^data:/.test(img.getAttribute("src") || "")) E("作者图标不是内嵌 data URI");
    }

    // 7. 字体：正文应为宋体系
    const p = page.querySelector(".abstract p, .col p");
    if (p) {
      const fam = getComputedStyle(p).fontFamily;
      out.info.body_font = fam.split(",")[0];
      if (!/serif|Song|宋|Ming|Serif/i.test(fam) || /^\s*"?(PingFang|Noto Sans|Source Han Sans|Microsoft YaHei|Hiragino Sans)/i.test(fam)) W(`正文字体是「${fam.split(",")[0]}」：原片正文是宋体（衬线）`);
      const fs = parseFloat(getComputedStyle(p).fontSize);
      out.info.body_px = fs;
      if (fs < 10.8 || fs > 12.6) W(`正文字号 ${fs}px：原片约 11.6px（太大像幻灯片，太小读不清）`);
    }

    // 8. 文字量（密度）
    const chars = (page.innerText || "").replace(/\s/g, "").length;
    out.info.chars = chars;
    if (chars < 1800) W(`页面只有 ${chars} 字：原片是密排一页纸（约 2500 字以上）`);
  } catch (err) {
    E("审计脚本异常：" + (err && err.stack || err));
  }
  finish();
}
window.addEventListener("load", function () {
  (document.fonts ? document.fonts.ready : Promise.resolve()).then(function () { setTimeout(__auditRun, 50); });
});

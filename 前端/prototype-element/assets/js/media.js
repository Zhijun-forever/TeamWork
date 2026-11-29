/* =========================================================
   非遗资源包 · 前端展示层
   依赖 window.FEIYI_MEDIA（由 assets/js/media-data.js 生成）
   目标：双击即可离线展示，不发起网络请求
   ========================================================= */
(function () {
  "use strict";

  var DATA = window.FEIYI_MEDIA;
  if (!DATA) return;

  var TYPE_LABEL = {
    project: "项目",
    inheritor: "传承人",
    "region-photo": "地区影像",
    "region-summary": "地区概览",
    gallery: "图集"
  };
  var TYPE_CLASS = {
    project: "primary",
    inheritor: "success",
    "region-photo": "warning",
    "region-summary": "info",
    gallery: "warning"
  };
  var DEFAULT_PROJECT_ID = (function () {
    var preferred = ["Ⅱ-28", "Ⅷ-7", "Ⅳ-1", "Ⅷ-9"];
    for (var i = 0; i < preferred.length; i++) {
      if (DATA.projects[preferred[i]]) return preferred[i];
    }
    for (var id in DATA.projects) return id;
    return "";
  })();

  function esc(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function norm(value) {
    return String(value || "")
      .replace(/\s+/g, "")
      .replace(/[（）()【】\[\]·、，,。.\-—_/]/g, "")
      .toLowerCase();
  }

  function baseName(value) {
    return String(value || "").split(/[（(]/)[0];
  }

  function mediaFile(m) {
    return m && m.file ? "../" + m.file : "";
  }

  function mediaById(id) {
    return DATA.media && DATA.media[id] ? DATA.media[id] : null;
  }

  function typeLabel(type) {
    return TYPE_LABEL[type] || "资源";
  }

  function typeTagClass(type) {
    return "el-tag--" + (TYPE_CLASS[type] || "info");
  }

  function roleNote(role) {
    var map = {
      "region-context": "地区语境",
      "related-culture": "相关文化",
      "related-project": "相关项目",
      region: "地区影像",
      commons: "Commons 图"
    };
    return map[role] ? " · " + map[role] : "";
  }

  function roleNotice(role) {
    if (role === "region-context") return "说明：该图片为同地区/同类非遗影像，并非该项目直接照片。";
    if (role === "related-culture") return "说明：该图片为相关文化影像，并非该项目或地区的直接照片。";
    if (role === "related-project") return "说明：该图片为相关项目影像，并非传承人肖像或地区专属照片。";
    if (role === "commons") return "说明：图片来自 Wikimedia Commons，按页面标注的作者与许可使用。";
    return "";
  }

  function truncate(text, length) {
    var s = String(text || "").replace(/\s+/g, " ").trim();
    return s.length > length ? s.slice(0, length) + "…" : s;
  }

  function hydrateIcons(root) {
    (root || document).querySelectorAll("[data-icon]").forEach(function (el) {
      if (el.getAttribute("data-icon-hydrated") === "1") return;
      if (window.FeiyiUI && window.FeiyiUI.icon) {
        el.innerHTML = window.FeiyiUI.icon(el.getAttribute("data-icon"));
        el.classList.add("icon-host");
        el.setAttribute("data-icon-hydrated", "1");
      }
    });
  }

  var projectList = [];
  for (var pid in DATA.projects) {
    if (Object.prototype.hasOwnProperty.call(DATA.projects, pid)) {
      projectList.push(DATA.projects[pid]);
    }
  }

  function findProject(title) {
    var t = norm(title);
    if (!t) return null;
    var base = norm(baseName(title));
    var exact = null;
    var baseMatch = null;
    var contains = null;
    for (var i = 0; i < projectList.length; i++) {
      var p = projectList[i];
      var n = norm(p.title);
      if (n === t) {
        exact = p;
        break;
      }
      if (!baseMatch && base && norm(baseName(p.title)) === base) baseMatch = p;
      if (!contains && n.indexOf(t) >= 0) contains = p;
    }
    return exact || baseMatch || contains;
  }

  function setCover(el, resource) {
    if (!el || !resource || !resource.cover) return false;
    el.style.backgroundImage = 'url("' + mediaFile({ file: resource.cover }) + '")';
    el.classList.add("has-media");
    el.setAttribute("role", "img");
    el.setAttribute("aria-label", resource.title + " 图片");
    if (resource.cover_caption) el.setAttribute("title", resource.cover_caption);
    if (!el.querySelector(".p-card__credit")) {
      var credit = document.createElement("span");
      credit.className = "p-card__credit";
      credit.textContent = "图源：中国非遗网";
      el.appendChild(credit);
    }
    return true;
  }

  /* ---------- 公共项目卡片：按标题挂图 ---------- */
  function applyProjectCards(root) {
    (root || document).querySelectorAll(".p-card").forEach(function (card) {
      if (card.classList.contains("res-card")) return;
      var titleEl = card.querySelector(".p-card__title a");
      if (!titleEl) return;
      var project = findProject(titleEl.textContent);
      if (!project) return;
      var cover = card.querySelector(".p-card__cover");
      setCover(cover, project);
      if (location.pathname.indexOf("/site/") >= 0) {
        card.querySelectorAll('a[href="project.html"], a[href="../site/project.html"]').forEach(function (a) {
          a.href = "project.html?id=" + encodeURIComponent(project.entity_id);
        });
      }
    });
  }

  /* ---------- 项目库筛选标签：与资源库统一为 el-tag ---------- */
  function initProjectFilterTags() {
    var host = document.querySelector(".active-filters");
    var region = document.getElementById("region");
    var category = document.getElementById("category");
    var tag = document.getElementById("tag");
    var q = document.getElementById("q");
    if (!host || !region) return;

    function render() {
      var rows = [];
      if (region.value && region.value !== "全部地区") rows.push(["region", "地区：" + region.value]);
      if (category.value && category.value !== "全部门类") rows.push(["category", "门类：" + category.value]);
      if (tag.value && tag.value !== "全部标签") rows.push(["tag", "标签：" + tag.value]);
      if (q.value.trim()) rows.push(["q", "关键词：" + q.value.trim()]);
      host.innerHTML = rows.length
        ? '<span>当前筛选：</span>' + rows.map(function (x) {
            return '<span class="el-tag">' + esc(x[1]) + '<span class="close" data-clear="' + x[0] + '" role="button" aria-label="移除">✕</span></span>';
          }).join("") + '<button class="el-button el-button--text el-button--small" type="button" data-clear-all>清除全部</button>'
        : "当前显示全部项目";
      host.querySelectorAll("[data-clear]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          var key = btn.getAttribute("data-clear");
          if (key === "region") region.value = "全部地区";
          if (key === "category") category.value = "全部门类";
          if (key === "tag") tag.value = "全部标签";
          if (key === "q") q.value = "";
          render();
        });
      });
      var all = host.querySelector("[data-clear-all]");
      if (all) {
        all.addEventListener("click", function () {
          region.value = "全部地区";
          category.value = "全部门类";
          tag.value = "全部标签";
          q.value = "";
          render();
        });
      }
    }

    [region, category, tag].forEach(function (el) { el.addEventListener("change", render); });
    q.addEventListener("input", render);
    render();
  }

  /* ---------- 首页统计 / 门类 / 地区 ---------- */
  function setText(selector, text) {
    var el = document.querySelector(selector);
    if (el) el.textContent = text;
  }

  function initHome() {
    if (!document.querySelector(".hero-stats")) return;
    var stats = DATA.stats;
    document.querySelectorAll(".hero-stat").forEach(function (stat) {
      var label = stat.querySelector(".hero-stat__label");
      var value = stat.querySelector(".hero-stat__value");
      if (!label || !value) return;
      if (label.textContent.indexOf("公开项目") >= 0) value.innerHTML = stats.projects + "<small>个</small>";
      if (label.textContent.indexOf("非遗门类") >= 0) value.innerHTML = stats.categories + "<small>类</small>";
      if (label.textContent.indexOf("覆盖地区") >= 0) value.innerHTML = stats.regions + "<small>个</small>";
    });
    document.querySelectorAll(".hero__meta span").forEach(function (span) {
      if (span.textContent.indexOf("个公开项目") >= 0) {
        span.innerHTML = '<i data-icon="check-circle"></i> ' + stats.projects + " 个公开项目";
      }
    });
    document.querySelectorAll(".metric").forEach(function (metric) {
      var label = metric.querySelector(".metric__label");
      var value = metric.querySelector(".metric__value");
      if (!label || !value) return;
      if (label.textContent.indexOf("收录公开项目") >= 0) value.textContent = stats.projects;
      if (label.textContent.indexOf("国家级非遗门类") >= 0) value.textContent = stats.categories;
      if (label.textContent.indexOf("省 / 市地区") >= 0) value.textContent = stats.regions;
    });
    document.querySelectorAll(".category-card").forEach(function (card) {
      var name = card.querySelector(".category-card__name");
      var count = card.querySelector(".category-card__count");
      if (!name || !count) return;
      var row = (stats.category_stats || []).filter(function (x) {
        return x.name === name.textContent.trim();
      })[0];
      if (row) count.textContent = row.project_count + " 个项目";
    });

    var regionList = document.querySelector(".region-list");
    if (regionList) {
      var rows = (stats.provinces || []).filter(function (x) {
        return x.name !== "中央直属" && x.name !== "台湾省" && x.name !== "全国";
      }).slice(0, 12);
      regionList.innerHTML = rows.map(function (x) {
        return '<a class="region-chip" href="resources.html?province=' + encodeURIComponent(x.name) + '">' +
          esc(x.name) + " <span>" + x.project_count + "</span></a>";
      }).join("");
      var section = regionList.closest(".section");
      var head = section ? section.querySelector(".section__head") : null;
      if (head && !head.querySelector(".section__more")) {
        var more = document.createElement("a");
        more.className = "section__more";
        more.href = "resources.html";
        more.innerHTML = '全部资源 <i data-icon="arrow-right"></i>';
        head.appendChild(more);
      }
      // 地区影像条：取有图的地区，最多 6 个。
      var withMedia = (stats.provinces || []).filter(function (x) {
        return x.image_count > 0 && x.name !== "中央直属" && x.name !== "台湾省" && x.name !== "全国";
      }).slice(0, 6);
      if (withMedia.length && !section.querySelector(".region-media-grid")) {
        var grid = document.createElement("div");
        grid.className = "region-media-grid";
        grid.innerHTML = withMedia.map(function (x) {
          var photos = (DATA.provinceMedia[x.name] || []).filter(function (r) { return r.cover; });
          var photo = photos[0];
          if (!photo) return "";
          return '<a class="region-media-card" href="resources.html?province=' + encodeURIComponent(x.name) + '">' +
            '<span class="region-media-card__img" style="background-image:url(\'' + mediaFile({ file: photo.cover }) + '\')"></span>' +
            '<span class="region-media-card__body"><strong>' + esc(x.name) + "</strong><small>" +
            x.project_count + " 个项目 · " + x.image_count + " 张影像</small></span></a>";
        }).join("");
        regionList.parentNode.insertBefore(grid, regionList.nextSibling);
      }
    }
    hydrateIcons(document);
  }

  /* ---------- 资源库页面 ---------- */
  function initResourcesPage() {
    var grid = document.getElementById("resource-grid");
    if (!grid) return;
    var state = {
      q: "",
      province: "全部地区",
      type: "全部类型",
      category: "全部门类",
      sort: "default",
      visible: 12
    };
    var params = new URLSearchParams(location.search);
    if (params.get("q")) state.q = params.get("q");
    if (params.get("province")) state.province = params.get("province");
    if (params.get("type")) state.type = params.get("type");

    var qInput = document.getElementById("res-q");
    var provinceSelect = document.getElementById("res-province");
    var typeSelect = document.getElementById("res-type");
    var categorySelect = document.getElementById("res-category");
    var sortSelect = document.getElementById("res-sort");
    var countEl = document.getElementById("res-count");
    var moreBtn = document.getElementById("res-more");
    var emptyEl = document.getElementById("res-empty");
    var activeEl = document.getElementById("res-active");

    var statMap = [
      ["#res-stat-projects", DATA.stats.projects],
      ["#res-stat-inheritors", DATA.stats.inheritors],
      ["#res-stat-resources", DATA.stats.resources],
      ["#res-stat-images", DATA.stats.images]
    ];
    statMap.forEach(function (pair) {
      var el = document.querySelector(pair[0]);
      if (el) el.textContent = pair[1];
    });
    if (qInput) qInput.value = state.q;
    if (provinceSelect) {
      var provinces = (DATA.stats.provinces || []).filter(function (x) { return x.project_count > 0 || x.image_count > 0; });
      provinceSelect.innerHTML = '<option>全部地区</option>' + provinces.map(function (x) {
        return '<option>' + esc(x.name) + "</option>";
      }).join("");
      provinceSelect.value = state.province;
    }
    if (categorySelect) {
      var cats = DATA.stats.category_stats || [];
      categorySelect.innerHTML = '<option>全部门类</option>' + cats.map(function (x) {
        return '<option>' + esc(x.name) + "</option>";
      }).join("");
    }
    if (typeSelect) typeSelect.value = state.type;

    function filtered() {
      var q = norm(state.q);
      return DATA.resources.filter(function (r) {
        if (state.province !== "全部地区" && r.province !== state.province) return false;
        if (state.type !== "全部类型" && typeLabel(r.type) !== state.type) return false;
        if (state.category !== "全部门类" && r.category !== state.category) return false;
        if (q) {
          var hay = norm([r.title, r.summary, r.description, r.province, r.category, r.batch, r.work_unit].join(" "));
          if (hay.indexOf(q) < 0) return false;
        }
        return true;
      }).sort(function (a, b) {
        if (state.sort === "images") return (b.image_count || 0) - (a.image_count || 0) || a.title.localeCompare(b.title, "zh");
        if (state.sort === "title") return a.title.localeCompare(b.title, "zh");
        var order = { project: 0, inheritor: 1, "region-photo": 2, gallery: 3, "region-summary": 4 };
        var oa = order[a.type] == null ? 9 : order[a.type];
        var ob = order[b.type] == null ? 9 : order[b.type];
        var ha = a.image_count > 0 ? 0 : 1;
        var hb = b.image_count > 0 ? 0 : 1;
        return ha - hb || oa - ob || a.province.localeCompare(b.province, "zh") || a.title.localeCompare(b.title, "zh");
      });
    }

    function cardHtml(r) {
      var cover = r.cover
        ? '<div class="p-card__cover has-media res-card__cover" style="background-image:url(\'' + mediaFile({ file: r.cover }) + '\')">' +
          '<span class="p-card__cover-tag">' + esc(typeLabel(r.type)) + "</span>" +
          '<span class="p-card__credit">图源：中国非遗网</span></div>'
        : '<div class="p-card__cover p-card__cover--gray res-card__cover"><span class="p-card__char">' +
          esc((r.title || "文").slice(0, 1)) + '</span><span class="p-card__cover-tag">' + esc(typeLabel(r.type)) + "</span></div>";
      var meta = [];
      if (r.province) meta.push('<span class="el-tag el-tag--plain">' + esc(r.province) + "</span>");
      if (r.category) meta.push('<span class="el-tag el-tag--plain">' + esc(r.category) + "</span>");
      if (r.batch) meta.push('<span class="el-tag el-tag--plain">' + esc(r.batch.replace(/\(.*\)/, "")) + "</span>");
      return '<article class="p-card res-card" data-resource-id="' + esc(r.id) + '" tabindex="0">' +
        cover +
        '<div class="p-card__body">' +
        '<div class="p-card__meta-top">' + meta.join("") + "</div>" +
        '<h3 class="p-card__title"><a href="javascript:;">' + esc(r.title) + "</a></h3>" +
        '<p class="p-card__desc">' + esc(truncate(r.summary || r.description, 96)) + "</p>" +
        '<div class="p-card__foot"><span><i data-icon="image"></i> ' + (r.image_count || 0) + " 张" + esc(roleNote(r.image_role)) + "</span>" +
        "<span>" + esc(r.cover_source_name || (r.source && r.source.name ? r.source.name.replace("中国非物质文化遗产网·中国非物质文化遗产数字博物馆", "中国非遗网") : "平台整理")) + "</span></div>" +
        "</div></article>";
    }

    function render() {
      var rows = filtered();
      var visible = rows.slice(0, state.visible);
      grid.innerHTML = visible.map(cardHtml).join("");
      if (countEl) countEl.textContent = "共 " + rows.length + " 条资源，当前显示 " + visible.length + " 条";
      if (emptyEl) emptyEl.hidden = rows.length > 0;
      if (moreBtn) {
        moreBtn.hidden = rows.length <= state.visible;
        moreBtn.textContent = "加载更多（剩余 " + Math.max(0, rows.length - state.visible) + " 条）";
      }
      if (activeEl) {
        var chipRows = [
          ["province", "地区：" + state.province, state.province !== "全部地区"],
          ["type", "类型：" + state.type, state.type !== "全部类型"],
          ["category", "门类：" + state.category, state.category !== "全部门类"],
          ["q", "关键词：" + state.q, !!state.q]
        ];
        var chips = chipRows.filter(function (x) { return x[2]; }).map(function (x) {
          return '<span class="el-tag">' + esc(x[1]) + '<span class="close" data-clear="' + x[0] + '" role="button" aria-label="移除">✕</span></span>';
        });
        activeEl.innerHTML = chips.length
          ? '<span>当前筛选：</span>' + chips.join("") + '<button class="el-button el-button--text el-button--small" type="button" data-clear-all>清除全部</button>'
          : "当前显示全部资源";
        activeEl.querySelectorAll("[data-clear]").forEach(function (btn) {
          btn.addEventListener("click", function () {
            var key = btn.getAttribute("data-clear");
            if (key === "province") {
              state.province = "全部地区";
              if (provinceSelect) provinceSelect.value = "全部地区";
            } else if (key === "type") {
              state.type = "全部类型";
              if (typeSelect) typeSelect.value = "全部类型";
            } else if (key === "category") {
              state.category = "全部门类";
              if (categorySelect) categorySelect.value = "全部门类";
            } else if (key === "q") {
              state.q = "";
              if (qInput) qInput.value = "";
            }
            resetAndRender();
          });
        });
        var clearAll = activeEl.querySelector("[data-clear-all]");
        if (clearAll) clearAll.addEventListener("click", resetAll);
      }
      grid.querySelectorAll(".res-card").forEach(function (card) {
        card.addEventListener("click", function () {
          var r = DATA.resources.filter(function (x) { return x.id === card.getAttribute("data-resource-id"); })[0];
          if (r) openDialog(r);
        });
        card.addEventListener("keydown", function (event) {
          if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            card.click();
          }
        });
      });
      hydrateIcons(grid);
    }

    function resetAndRender() {
      state.visible = 12;
      render();
    }

    if (qInput) qInput.addEventListener("input", function () { state.q = qInput.value.trim(); resetAndRender(); });
    if (provinceSelect) provinceSelect.addEventListener("change", function () { state.province = provinceSelect.value; resetAndRender(); });
    if (typeSelect) typeSelect.addEventListener("change", function () { state.type = typeSelect.value; resetAndRender(); });
    if (categorySelect) categorySelect.addEventListener("change", function () { state.category = categorySelect.value; resetAndRender(); });
    if (sortSelect) sortSelect.addEventListener("change", function () { state.sort = sortSelect.value; resetAndRender(); });
    if (moreBtn) moreBtn.addEventListener("click", function () { state.visible += 12; render(); });

    function resetAll() {
      state.q = "";
      state.province = "全部地区";
      state.type = "全部类型";
      state.category = "全部门类";
      state.sort = "default";
      if (qInput) qInput.value = "";
      if (provinceSelect) provinceSelect.value = "全部地区";
      if (typeSelect) typeSelect.value = "全部类型";
      if (categorySelect) categorySelect.value = "全部门类";
      if (sortSelect) sortSelect.value = "default";
      state.visible = 12;
      render();
    }

    var resetBtn = document.getElementById("res-reset");
    if (resetBtn) resetBtn.addEventListener("click", resetAll);

    render();
  }

  /* ---------- 资源详情弹窗 ---------- */
  function openDialog(r) {
    var dialog = document.getElementById("res-dialog");
    if (!dialog) return;
    var media = (r.media_ids || []).map(mediaById).filter(Boolean);
    var imagesHtml = media.length
      ? '<div class="res-dialog__images">' + media.map(function (m) {
          return '<figure class="res-dialog__figure"><img src="' + mediaFile(m) + '" alt="' + esc(m.caption || r.title) + '" loading="lazy">' +
            (m.caption ? "<figcaption>" + esc(m.caption) + "</figcaption>" : "") + "</figure>";
        }).join("") + "</div>"
      : '<div class="res-dialog__noimg">该条目暂无可用图片，仅提供文字记载与来源。</div>';
    var meta = [];
    if (r.province) meta.push(r.province);
    if (r.category) meta.push(r.category);
    if (r.batch) meta.push(r.batch);
    if (r.work_unit) meta.push(r.work_unit);
    var sourceUrl = (r.source && r.source.url) || r.cover_source_url || "";
    dialog.innerHTML =
      '<div class="res-dialog__mask" data-close></div>' +
      '<div class="res-dialog__panel" role="dialog" aria-modal="true" aria-label="' + esc(r.title) + '">' +
      '<button class="res-dialog__close" type="button" data-close aria-label="关闭">×</button>' +
      imagesHtml +
      '<div class="res-dialog__body">' +
      '<div class="res-dialog__eyebrow"><span class="el-tag ' + typeTagClass(r.type) + '">' + esc(typeLabel(r.type)) + "</span>" +
      (meta.length ? " · " + esc(meta.join(" · ")) : "") + "</div>" +
      "<h2>" + esc(r.title) + "</h2>" +
      (roleNotice(r.image_role) ? '<p class="res-dialog__notice">' + esc(roleNotice(r.image_role)) + "</p>" : "") +
      '<div class="res-dialog__text">' + esc(r.description || r.summary).replace(/\n+/g, "</p><p>").replace(/^/, "<p>") + "</p></div>" +
      '<div class="res-dialog__source">来源：' +
      (sourceUrl ? '<a href="' + esc(sourceUrl) + '" target="_blank" rel="noopener">' + esc((r.source && r.source.name) || "来源页面") + "</a>" : esc((r.source && r.source.name) || "平台整理")) +
      (r.cover_source_url && r.cover_source_url !== sourceUrl ? '<br>图片来源：<a href="' + esc(r.cover_source_url) + '" target="_blank" rel="noopener">' + esc(r.cover_source_name || "原始图集页") + "</a>" : "") +
      "<br><span>" + esc(r.cover_license || r.license || "") + "</span></div>" +
      (r.type === "project" ? '<a class="el-button el-button--primary mt-16" href="project.html?id=' + encodeURIComponent(r.entity_id) + '">查看完整项目页</a>' : "") +
      "</div></div>";
    dialog.hidden = false;
    dialog.querySelectorAll("[data-close]").forEach(function (el) {
      el.addEventListener("click", function () { dialog.hidden = true; });
    });
    document.addEventListener("keydown", function escClose(event) {
      if (event.key === "Escape") {
        dialog.hidden = true;
        document.removeEventListener("keydown", escClose);
      }
    });
  }

  /* ---------- 项目详情页（真实数据） ---------- */
  function paragraphs(text) {
    return String(text || "")
      .split(/\n+/)
      .map(function (x) { return x.trim(); })
      .filter(Boolean)
      .map(function (x) { return "<p>" + esc(x) + "</p>"; })
      .join("");
  }

  function initDetailPage() {
    var cover = document.querySelector(".detail-cover");
    if (!cover) return;
    var params = new URLSearchParams(location.search);
    var id = params.get("id") || DEFAULT_PROJECT_ID;
    var r = DATA.projects[id];
    if (!r) return;

    document.title = r.title + " · 非遗数字化管理平台";
    var crumb = document.querySelector(".el-breadcrumb__item.is-last");
    if (crumb) crumb.textContent = r.title;
    var crumbLinks = document.querySelectorAll(".el-breadcrumb__item a");
    if (crumbLinks.length) crumbLinks[crumbLinks.length - 1].textContent = r.category || "项目";
    var titleEl = document.querySelector(".detail-title");
    if (titleEl) titleEl.textContent = r.title;
    var labelEl = cover.querySelector(".detail-cover__label");
    if (labelEl) labelEl.textContent = ["国家级非物质文化遗产", r.category, r.batch, r.province].filter(Boolean).join(" · ");
    var coverTitle = cover.querySelector(".detail-cover__title");
    if (coverTitle) coverTitle.textContent = r.title;
    setCover(cover, r);

    var tagRow = document.querySelector(".detail-card .flex.flex-wrap.gap-8");
    if (tagRow) {
      tagRow.innerHTML = '<span class="el-tag el-tag--success"><span class="dot"></span>已收录</span>' +
        '<span class="el-tag el-tag--plain">国家级</span>' +
        (r.category ? '<span class="el-tag el-tag--plain">' + esc(r.category) + "</span>" : "") +
        (r.project_type ? '<span class="el-tag el-tag--plain">' + esc(r.project_type) + "</span>" : "");
    }
    var metaEl = document.querySelector(".detail-meta");
    if (metaEl) {
      metaEl.innerHTML = "<span><i data-icon=\"map-pin\"></i> " + esc(r.region || r.province) + "</span>" +
        "<span><i data-icon=\"calendar\"></i> " + esc(r.batch) + "</span>" +
        "<span><i data-icon=\"image\"></i> " + (r.image_count || 0) + " 张影像</span>" +
        "<span><i data-icon=\"link\"></i> <a href=\"" + esc((r.source && r.source.url) || "#") + "\" target=\"_blank\" rel=\"noopener\">官方来源</a></span>";
    }

    var overview = document.querySelector('[data-tab-panel="overview"]');
    if (overview) {
      var body = overview.querySelector(".detail-body-text");
      if (body) body.innerHTML = paragraphs(r.description || r.summary);
      var quote = overview.querySelector(".detail-quote");
      if (quote) {
        quote.innerHTML = "“" + esc(truncate(r.summary || r.description, 120)) + "”";
      }
      var figure = overview.querySelector(".detail-figure");
      if (figure) {
        var imgs = (r.media_ids || []).map(mediaById).filter(Boolean);
        figure.innerHTML = imgs.length
          ? imgs.map(function (m) {
              return '<figure class="detail-figure__media"><img src="' + mediaFile(m) + '" alt="' + esc(m.caption || r.title) + '" loading="lazy">' +
                (m.caption ? "<figcaption>" + esc(m.caption) + "</figcaption>" : "") + "</figure>";
            }).join("")
          : '<div class="detail-figure__item">暂无可用影像</div>';
      }
      var alertDesc = overview.querySelector(".el-alert__desc");
      if (alertDesc) {
        alertDesc.textContent = "资料来自中国非物质文化遗产网（文化和旅游部主管）；图片版权归原作者及原网站所有，仅用于教学、研究与原型演示。";
      }
    }

    var history = document.querySelector('[data-tab-panel="history"]');
    if (history) {
      var hbody = history.querySelector(".detail-body-text");
      if (hbody) hbody.innerHTML = "<p>该项目于 " + esc(r.batch) + " 公布为国家级非物质文化遗产代表性项目，所属门类为" + esc(r.category) + "，申报地区或单位为" + esc(r.region || r.province) + "。</p><p>本资源包以官方名录与公开资料为基础整理，历史渊源与保护活动的完整记述以保护单位公开材料为准。</p>";
      var timeline = history.querySelector(".el-timeline");
      if (timeline) {
        timeline.innerHTML =
          '<div class="el-timeline-item"><span class="el-timeline-item__dot el-timeline-item__dot--primary"></span><div class="el-timeline-item__time">' + esc(r.batch) + '</div><div class="el-timeline-item__title">列入国家级非遗代表性项目名录</div><div class="el-timeline-item__content">' + esc(r.project_type || "国家级项目") + "，" + esc(r.category) + "。</div></div>" +
          '<div class="el-timeline-item"><span class="el-timeline-item__dot"></span><div class="el-timeline-item__time">保护单位</div><div class="el-timeline-item__title">' + esc((r.source && r.source.publisher) || "文化和旅游部") + '</div><div class="el-timeline-item__content">申报地区或单位：' + esc(r.region || r.province) + "。</div></div>" +
          '<div class="el-timeline-item"><span class="el-timeline-item__dot el-timeline-item__dot--success"></span><div class="el-timeline-item__time">2026-11-26</div><div class="el-timeline-item__title">纳入本平台资源包</div><div class="el-timeline-item__content">补充项目文字、地区影像与来源说明。</div></div>';
      }
    }

    var protection = document.querySelector('[data-tab-panel="protection"]');
    if (protection) {
      var pbody = protection.querySelector(".detail-body-text");
      if (pbody) pbody.innerHTML = "<p>保护单位为" + esc(r.protection_unit || "未标注") + "；申报地区或单位为" + esc(r.region || r.province) + "。</p><p>下列信息来自公开名录，具体保护规划、传承活动与经费安排以保护单位正式公开材料为准。</p>";
      var tbody = protection.querySelector("tbody");
      if (tbody) {
        tbody.innerHTML =
          "<tr><td class=\"cell-title\">项目编号</td><td>" + esc(r.entity_id) + "</td><td><span class=\"el-tag el-tag--success\">已收录</span></td><td>2026-11-26</td></tr>" +
          "<tr><td class=\"cell-title\">所属门类</td><td>" + esc(r.category) + "</td><td><span class=\"el-tag el-tag--plain\">名录口径</span></td><td>2026-11-26</td></tr>" +
          "<tr><td class=\"cell-title\">公布批次</td><td>" + esc(r.batch) + "</td><td><span class=\"el-tag el-tag--plain\">官方公布</span></td><td>2026-11-26</td></tr>";
      }
      var pfigure = protection.querySelector(".detail-figure");
      if (pfigure) pfigure.innerHTML = '<div class="detail-figure__item">官方来源页</div><div class="detail-figure__item">地区影像</div><div class="detail-figure__item">传承人小传</div>';
    }

    var mediaPanel = document.querySelector('[data-tab-panel="media"]');
    if (mediaPanel) {
      var mfigure = mediaPanel.querySelector(".detail-figure");
      var mediaRows = (r.media_ids || []).map(mediaById).filter(Boolean);
      if (mfigure) {
        mfigure.innerHTML = mediaRows.length
          ? mediaRows.map(function (m) {
              return '<figure class="detail-figure__media"><img src="' + mediaFile(m) + '" alt="' + esc(m.caption || r.title) + '" loading="lazy">' +
                "<figcaption>" + esc(m.caption || m.gallery_title) + "</figcaption></figure>";
            }).join("")
          : '<div class="detail-figure__item">暂无可用影像</div>';
      }
      var note = mediaPanel.querySelector(".muted-note");
      if (note) note.textContent = "图片来自中国非物质文化遗产网图集，版权归原作者及原网站所有；仅用于教学、研究与原型演示。";
    }

    var sideMeta = document.querySelector(".detail-side-meta");
    if (sideMeta) {
      sideMeta.innerHTML =
        '<div class="detail-side-meta__row"><span class="detail-side-meta__label">项目编号</span><span class="detail-side-meta__value">' + esc(r.entity_id) + "</span></div>" +
        '<div class="detail-side-meta__row"><span class="detail-side-meta__label">所属门类</span><span class="detail-side-meta__value">' + esc(r.category) + "</span></div>" +
        '<div class="detail-side-meta__row"><span class="detail-side-meta__label">名录级别</span><span class="detail-side-meta__value">国家级</span></div>' +
        '<div class="detail-side-meta__row"><span class="detail-side-meta__label">所在地区</span><span class="detail-side-meta__value">' + esc(r.region || r.province) + "</span></div>" +
        '<div class="detail-side-meta__row"><span class="detail-side-meta__label">保护单位</span><span class="detail-side-meta__value">' + esc(r.protection_unit || "未标注") + "</span></div>" +
        '<div class="detail-side-meta__row"><span class="detail-side-meta__label">公布批次</span><span class="detail-side-meta__value">' + esc(r.batch) + "</span></div>" +
        '<div class="detail-side-meta__row"><span class="detail-side-meta__label">图片数量</span><span class="detail-side-meta__value">' + (r.image_count || 0) + " 张</span></div>";
    }
    var sideTags = document.querySelector(".detail-tag-list");
    if (sideTags) {
      sideTags.innerHTML = (r.tags || []).map(function (t) { return '<span class="el-tag">' + esc(t) + "</span>"; }).join("");
    }
    // 把静态“审核记录”替换为真实资料来源，避免展示虚构审核信息。
    document.querySelectorAll(".detail-side-card").forEach(function (card) {
      var head = card.querySelector(".el-card__title");
      if (!head || head.textContent.indexOf("审核记录") < 0) return;
      head.textContent = "资料来源";
      var body = card.querySelector(".el-card__body");
      if (body) {
        var srcUrl = (r.source && r.source.url) || "#";
        body.innerHTML =
          '<div class="el-timeline">' +
          '<div class="el-timeline-item"><span class="el-timeline-item__dot el-timeline-item__dot--success"></span><div class="el-timeline-item__time">2026-11-26</div><div class="el-timeline-item__title">纳入本平台资源包</div><div class="el-timeline-item__content"><a href="' + esc(srcUrl) + '" target="_blank" rel="noopener">中国非物质文化遗产网</a></div></div>' +
          '<div class="el-timeline-item"><span class="el-timeline-item__dot"></span><div class="el-timeline-item__time">使用说明</div><div class="el-timeline-item__title">文字与图片</div><div class="el-timeline-item__content">版权归原作者及原网站所有；仅用于教学、研究与原型演示。</div></div>' +
          "</div>";
      }
    });
    var warning = document.querySelector(".el-alert--warning .el-alert__desc");
    if (warning) warning.textContent = "本页资料来自公开名录与中国非物质文化遗产网，图片版权归原作者及原网站所有；引用请注明来源。";

    // 相关项目：同门类或同地区，最多 4 个。
    var relatedGrid = document.querySelector(".project-grid--four");
    if (relatedGrid) {
      var related = Object.keys(DATA.projects).map(function (k) { return DATA.projects[k]; }).filter(function (x) {
        return x.entity_id !== r.entity_id && (x.category === r.category || x.province === r.province);
      }).slice(0, 4);
      relatedGrid.innerHTML = related.map(function (x) {
        return '<article class="p-card">' +
          '<a href="project.html?id=' + encodeURIComponent(x.entity_id) + '" aria-label="' + esc(x.title) + '">' +
          '<div class="p-card__cover' + (x.cover ? " has-media" : " p-card__cover--green") + '"' + (x.cover ? ' style="background-image:url(\'' + mediaFile({ file: x.cover }) + '\')"' : "") + ">" +
          (x.cover ? '<span class="p-card__credit">图源：中国非遗网</span>' : '<span class="p-card__char">' + esc((x.title || "项").slice(0, 1)) + "</span>") +
          '<span class="p-card__cover-tag">' + esc(x.category || "项目") + "</span></div></a>" +
          '<div class="p-card__body"><h3 class="p-card__title"><a href="project.html?id=' + encodeURIComponent(x.entity_id) + '">' + esc(x.title) + "</a></h3>" +
          '<div class="p-card__foot" style="margin-top:8px;padding-top:10px;"><span><i data-icon="map-pin"></i> ' + esc(x.province) + "</span><span>" + (x.image_count || 0) + " 张</span></div></div></article>";
      }).join("");
      hydrateIcons(relatedGrid);
    }
    hydrateIcons(document);
  }

  /* ---------- 初始化 ---------- */
  function init() {
    initHome();
    initResourcesPage();
    initProjectFilterTags();
    initDetailPage();
    applyProjectCards(document);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
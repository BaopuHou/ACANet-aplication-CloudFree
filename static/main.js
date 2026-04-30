// ── 全局状态 ────────────────────────────────────────
const phaseFiles = { t1: null, t2: null, t3: null };
const uploadedFilenames = [];

// ── 初始化 ──────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
    setupMultiPhaseUpload();
    initScrollAnimations();
    initNavigation();
    checkModelStatus();
});

// ── 上传区设置 ──────────────────────────────────────
function setupMultiPhaseUpload() {
    ["t1", "t2", "t3"].forEach((phase) => {
        const zone = document.getElementById(`uploadZone${phase.toUpperCase()}`);
        const input = document.getElementById(`fileInput${phase.toUpperCase()}`);
        if (!zone || !input) return;

        zone.addEventListener("click", () => input.click());

        zone.addEventListener("dragover", (e) => { e.preventDefault(); zone.classList.add("dragover"); });
        zone.addEventListener("dragleave", () => zone.classList.remove("dragover"));
        zone.addEventListener("drop", (e) => {
            e.preventDefault();
            zone.classList.remove("dragover");
            handlePhaseFile(phase, e.dataTransfer.files[0]);
        });
        input.addEventListener("change", (e) => handlePhaseFile(phase, e.target.files[0]));
    });

    // 首页快速上传区
    const quickZone = document.getElementById("uploadZone");
    const quickInput = document.getElementById("fileInput");
    if (quickZone && quickInput) {
        quickZone.addEventListener("click", () => quickInput.click());
        quickZone.addEventListener("dragover", (e) => { e.preventDefault(); quickZone.classList.add("dragover"); });
        quickZone.addEventListener("dragleave", () => quickZone.classList.remove("dragover"));
        quickZone.addEventListener("drop", (e) => {
            e.preventDefault();
            quickZone.classList.remove("dragover");
            handleQuickFiles(e.dataTransfer.files);
        });
        quickInput.addEventListener("change", (e) => handleQuickFiles(e.target.files));
    }
}

function handlePhaseFile(phase, file) {
    if (!file) return;
    if (!file.type.startsWith("image/")) { alert("请选择图像文件"); return; }
    if (file.size > 50 * 1024 * 1024) { alert("文件大小不能超过 50MB"); return; }

    phaseFiles[phase] = file;
    updatePhaseUI(phase);
    updateProcessButton();
}

function handleQuickFiles(files) {
    if (!files || files.length === 0) return;
    const fileList = document.getElementById("fileList");
    const fileItems = document.getElementById("fileItems");
    if (!fileList || !fileItems) return;

    fileList.classList.remove("hidden");
    fileItems.innerHTML = "";
    Array.from(files).forEach((f, i) => {
        const div = document.createElement("div");
        div.className = "flex items-center justify-between bg-slate-700 rounded-lg p-3";
        div.innerHTML = `
            <span class="text-sm truncate flex-1">${f.name}</span>
            <span class="text-xs text-slate-400 ml-3">${(f.size / 1024 / 1024).toFixed(1)} MB</span>`;
        fileItems.appendChild(div);
    });

    // 把首页快速上传的文件存起来，跳转到处理页时可用
    window._quickFiles = Array.from(files);
}

function updatePhaseUI(phase) {
    const statusEl = document.getElementById(`${phase}-status`);
    const zone = document.getElementById(`uploadZone${phase.toUpperCase()}`);
    const file = phaseFiles[phase];

    if (file) {
        if (statusEl) { statusEl.textContent = file.name; statusEl.className = "text-xs text-green-400"; }
        if (zone) {
            zone.innerHTML = `
                <div class="space-y-2">
                    <div class="mx-auto w-8 h-8 bg-green-600 rounded-full flex items-center justify-center">
                        <svg class="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path>
                        </svg>
                    </div>
                    <p class="text-sm text-green-400 truncate px-2">${file.name}</p>
                    <p class="text-xs text-slate-400">${(file.size / 1024 / 1024).toFixed(2)} MB</p>
                </div>`;
        }
    }
}

function updateProcessButton() {
    const hasAny = Object.values(phaseFiles).some((f) => f !== null);
    const btn = document.querySelector("button[onclick='startProcessing()']");
    if (!btn) return;
    if (hasAny) {
        btn.style.opacity = "1";
        btn.disabled = false;
        const count = Object.values(phaseFiles).filter((f) => f !== null).length;
        btn.textContent = `开始处理 (${count}个时相)`;
    }
}

// ── 模型状态检测 ────────────────────────────────────
async function checkModelStatus() {
    try {
        const res = await fetch("/api/model/status");
        const data = await res.json();
        const statusEl = document.getElementById("modelStatus");
        const deviceEl = document.getElementById("deviceInfo");
        if (statusEl) {
            statusEl.textContent = data.loaded ? "已加载" : "演示模式";
            statusEl.className = data.loaded ? "text-green-400" : "text-yellow-400";
        }
        if (deviceEl) {
            deviceEl.textContent = data.gpu_available ? `GPU (${data.device})` : "CPU 模式";
            deviceEl.className = data.gpu_available ? "text-green-400" : "text-yellow-400";
        }
    } catch (e) {
        console.error("状态检测失败:", e);
    }
}

// ── 滚动动画 / 导航 ─────────────────────────────────
function initScrollAnimations() {
    const observer = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
            if (entry.isIntersecting) {
                entry.target.style.opacity = "1";
                entry.target.style.transform = "translateY(0)";
            }
        });
    }, { threshold: 0.1 });

    document.querySelectorAll(".feature-card, .tech-card").forEach((el) => {
        el.style.opacity = "0";
        el.style.transform = "translateY(20px)";
        el.style.transition = "opacity 0.6s ease, transform 0.6s ease";
        observer.observe(el);
    });
}

function initNavigation() {
    document.querySelectorAll("a[href^='#']").forEach((a) => {
        a.addEventListener("click", function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute("href"));
            if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
        });
    });
}

// ── 图像处理流程 ────────────────────────────────────
function startProcessing() {
    const fileGroup = ["t1", "t2", "t3"]
        .filter((p) => phaseFiles[p])
        .map((p) => ({ file: phaseFiles[p], phase: p.toUpperCase() }));

    if (fileGroup.length === 0) {
        alert("请至少上传一个时相的文件");
        return;
    }

    document.getElementById("processingStatus").classList.remove("hidden");
    const sample = document.getElementById("sampleResults");
    if (sample) sample.style.display = "none";

    processGroup(fileGroup);
}

async function processGroup(fileGroup) {
    const mainFile = fileGroup[0].file;
    updateProgress(mainFile.name, 5, "准备上传...");

    try {
        // 逐文件上传
        const filenames = [];
        for (let i = 0; i < fileGroup.length; i++) {
            const { file, phase } = fileGroup[i];
            updateProgress(mainFile.name, 10 + i * 20, `上传时相 ${phase}: ${file.name}`);

            const fd = new FormData();
            fd.append("file", file);
            const upRes = await fetch("/api/upload", { method: "POST", body: fd });
            if (!upRes.ok) {
                const err = await upRes.json();
                throw new Error(err.error || "上传失败");
            }
            const upData = await upRes.json();
            filenames.push(upData.filename);
        }

        // 调处理接口
        updateProgress(mainFile.name, 70, "AI 模型处理中...");

        const procRes = await fetch("/api/process", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ filenames }),
        });
        if (!procRes.ok) {
            const err = await procRes.json();
            throw new Error(err.error || "处理失败");
        }
        const result = await procRes.json();

        updateProgress(mainFile.name, 100, "处理完成");
        renderResults(fileGroup, result);
    } catch (e) {
        console.error("处理失败:", e);
        alert("处理失败: " + e.message);
    }
}

function updateProgress(filename, pct, step) {
    const el = (id) => document.getElementById(id);
    const cf = el("currentFile");
    const pb = el("progressBar");
    const pt = el("progressText");
    const pp = el("progressPercent");
    const ps = el("processingStep");

    if (cf) cf.textContent = filename;
    if (pb) pb.style.width = `${pct}%`;
    if (pp) pp.textContent = `${Math.round(pct)}%`;
    if (pt && pct < 100) pt.textContent = `处理中... ${Math.round(pct)}%`;
    if (ps) ps.textContent = step;
}

// ── 结果渲染 (含交互式前后对比滑块) ──────────────────
function renderResults(fileGroup, result) {
    const resultsGrid = document.getElementById("resultsGrid");
    const resultsSection = document.getElementById("resultsSection");
    const resultStats = document.getElementById("resultStats");

    if (!resultsGrid || !resultsSection) return;

    resultsSection.classList.remove("hidden");
    resultsGrid.innerHTML = "";

    // 统计信息
    if (resultStats) {
        resultStats.classList.remove("hidden");
        document.getElementById("originalCount").textContent = result.original_count || fileGroup.length;
        document.getElementById("totalPhases").textContent = result.total_phases || result.processed_images.length;
        document.getElementById("avgPsnr").textContent = result.avg_psnr ? `${result.avg_psnr.toFixed(2)} dB` : "-";
        document.getElementById("avgSsim").textContent = result.avg_ssim ? result.avg_ssim.toFixed(4) : "-";
    }

    const mainFile = fileGroup[0].file;
    const originalCount = result.original_count || fileGroup.length;
    const phaseNames = ["T1", "T2", "T3"];
    const phaseColors = ["cyan", "amber", "green"];
    const safeFilenames = result.result_filenames || [];

    // 按时相渲染
    let phasesHtml = "";

    result.processed_images.forEach((procB64, idx) => {
        const isOriginal = idx < originalCount;
        const isBest = idx === (result.best_phase_index || 0);
        const origB64 = isOriginal && result.original_images && idx < result.original_images.length
            ? result.original_images[idx] : null;
        const psnr = result.psnr_values?.[idx] ?? 0;
        const ssim = result.ssim_values?.[idx] ?? 0;

        // 每个时相独立的卡片 + 对比滑块
        const compId = `compare-${Date.now()}-${idx}`;
        phasesHtml += `
        <div class="phase-card glass-effect rounded-xl p-6 border-2 ${isBest ? "border-green-500 best-result" : "border-slate-600"} mb-6">
            <div class="flex items-center justify-between mb-4">
                <h3 class="text-xl font-bold flex items-center gap-3">
                    <span class="w-8 h-8 bg-${phaseColors[idx]}-600 rounded-full flex items-center justify-center text-sm font-bold">${phaseNames[idx]}</span>
                    第${idx + 1}时相
                    ${isBest ? '<span class="text-green-400 text-sm bg-green-600/20 px-2 py-1 rounded">最佳效果</span>' : ""}
                    ${!isOriginal ? '<span class="text-yellow-400 text-sm bg-yellow-600/20 px-2 py-1 rounded">自动填充</span>' : ""}
                </h3>
            </div>

            <!-- 交互式对比滑块 -->
            <div class="mb-4 relative">
                <div style="font-size:12px;color:#94a3b8;margin-bottom:6px;">
                    <span>← 拖拽滑块对比原图与处理结果 →</span>
                </div>
                <div class="compare-slider-wrapper" style="position:relative;width:100%;overflow:hidden;border-radius:10px;cursor:ew-resize;background:#1e293b;min-height:300px;">
                    <!-- 处理后图像 (底层) -->
                    <img src="${procB64}" style="display:block;width:100%;height:auto;" alt="处理后">
                    <!-- 原始图像 (上层, 裁剪显示) -->
                    <div class="compare-original" data-cid="${compId}" style="position:absolute;top:0;left:0;width:50%;height:100%;overflow:hidden;border-right:2px solid #f59e0b;">
                        ${origB64 ? `<img src="${origB64}" style="display:block;width:100%;height:100%;object-fit:cover;position:absolute;top:0;left:0;min-width:100%;" alt="原始">` : '<div class="flex items-center justify-center h-full text-slate-400">无原图</div>'}
                    </div>
                    <!-- 拖拽手柄 -->
                    <div class="compare-handle" data-cid="${compId}" style="position:absolute;top:0;left:50%;width:40px;height:100%;transform:translateX(-50%);display:flex;align-items:center;justify-content:center;pointer-events:none;">
                        <div style="width:4px;height:100%;background:#f59e0b;"></div>
                        <div style="position:absolute;width:32px;height:32px;background:#f59e0b;border-radius:50%;display:flex;align-items:center;justify-content:center;color:white;font-size:14px;box-shadow:0 2px 8px rgba(0,0,0,0.3);">
                            ⟷
                        </div>
                    </div>
                    <!-- 标签 -->
                    <div style="position:absolute;top:8px;left:8px;background:rgba(0,0,0,0.7);color:white;padding:3px 8px;border-radius:4px;font-size:11px;pointer-events:none;">原始</div>
                    <div style="position:absolute;top:8px;right:8px;background:rgba(0,0,0,0.7);color:white;padding:3px 8px;border-radius:4px;font-size:11px;pointer-events:none;">处理后</div>
                </div>
            </div>

            <!-- 指标面板 -->
            <div class="grid grid-cols-4 gap-3 text-center text-sm">
                <div><div class="text-cyan-400 font-semibold">PSNR</div><div class="text-slate-300">${psnr.toFixed(2)} dB</div></div>
                <div><div class="text-cyan-400 font-semibold">SSIM</div><div class="text-slate-300">${ssim.toFixed(4)}</div></div>
                <div><div class="text-cyan-400 font-semibold">时相</div><div class="text-slate-300">${isOriginal ? phaseNames[idx] + " (原始)" : phaseNames[idx] + " (填充)"}</div></div>
                <div><div class="text-green-400 font-semibold">状态</div><div class="text-green-400">完成</div></div>
            </div>
        </div>`;
    });

    resultsGrid.innerHTML = `
        <div class="bg-slate-800 rounded-xl p-6 border border-cyan-500/30 mb-6">
            <div class="flex items-center justify-between mb-3">
                <h3 class="text-xl font-bold truncate">${mainFile.name}</h3>
                <span class="text-sm bg-cyan-600/20 text-cyan-300 px-3 py-1 rounded whitespace-nowrap">${result.mode || "未知"}模式</span>
            </div>
            <div class="text-xs text-slate-400 p-3 bg-slate-700 rounded-lg">
                <span class="font-medium">处理耗时:</span> ${result.processing_time?.toFixed(1) || "-"} 秒 &nbsp;|&nbsp;
                <span class="font-medium">时相:</span> ${originalCount} 个原始 → ${result.total_phases || result.processed_images.length} 个结果
            </div>
        </div>
        ${phasesHtml}
        <div class="flex gap-3 mt-6">
            <button id="btnDownloadAll" class="flex-1 bg-gradient-to-r from-green-600 to-green-700 hover:from-green-700 hover:to-green-600 text-white py-2 px-4 rounded-lg text-sm transition-colors">
                下载全部结果 (${safeFilenames.length}个)
            </button>
            <button onclick="clearResults()" class="flex-1 bg-slate-600 hover:bg-slate-700 text-white py-2 px-4 rounded-lg text-sm transition-colors">
                清空结果
            </button>
        </div>`;

    resultsSection.scrollIntoView({ behavior: "smooth", block: "start" });

    // 绑定下载按钮 — 用事件委托避免 JSON.stringify 注入
    const btnDl = document.getElementById("btnDownloadAll");
    if (btnDl) {
        btnDl.addEventListener("click", () => batchDownload(safeFilenames));
    }

    // 初始化对比滑块交互
    initCompareSliders();
}

// ── 交互式对比滑块 ──────────────────────────────────
function initCompareSliders() {
    document.querySelectorAll(".compare-slider-wrapper").forEach((wrapper) => {
        const original = wrapper.querySelector(".compare-original");
        const handle = wrapper.querySelector(".compare-handle");
        if (!original || !handle) return;

        let dragging = false;

        const onMove = (e) => {
            if (!dragging) return;
            e.preventDefault();
            const rect = wrapper.getBoundingClientRect();
            let pct = ((e.clientX - rect.left) / rect.width) * 100;
            pct = Math.max(5, Math.min(95, pct));
            original.style.width = `${pct}%`;
            handle.style.left = `${pct}%`;
        };

        wrapper.addEventListener("mousedown", (e) => { dragging = true; onMove(e); });
        window.addEventListener("mousemove", onMove);
        window.addEventListener("mouseup", () => { dragging = false; });

        wrapper.addEventListener("touchstart", (e) => { dragging = true; onMove(e.touches[0]); }, { passive: false });
        window.addEventListener("touchmove", (e) => { if (dragging) onMove(e.touches[0]); }, { passive: false });
        window.addEventListener("touchend", () => { dragging = false; });
    });
}

// ── 批量下载 ────────────────────────────────────────
function batchDownload(filenames) {
    if (!filenames || filenames.length === 0) { alert("没有可下载的文件"); return; }
    filenames.forEach((fn, i) => {
        setTimeout(() => {
            const a = document.createElement("a");
            a.href = `/api/download/${encodeURIComponent(fn)}`;
            a.download = fn;
            a.style.display = "none";
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
        }, i * 400);
    });
}

function clearResults() {
    const grid = document.getElementById("resultsGrid");
    const section = document.getElementById("resultsSection");
    const stats = document.getElementById("resultStats");
    if (grid) grid.innerHTML = "";
    if (section) section.classList.add("hidden");
    if (stats) stats.classList.add("hidden");

    // 清理 object URL
    grid?.querySelectorAll("img").forEach((img) => {
        if (img.src.startsWith("blob:")) URL.revokeObjectURL(img.src);
    });
}

// ── 首页粒子背景 ────────────────────────────────────
window.initParticleBackground = function () {
    const canvas = document.getElementById("particleCanvas");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    let w, h, particles = [];

    function resize() {
        w = canvas.width = canvas.offsetWidth;
        h = canvas.height = canvas.offsetHeight;
    }
    resize();
    window.addEventListener("resize", resize);

    for (let i = 0; i < 80; i++) {
        particles.push({
            x: Math.random() * w, y: Math.random() * h,
            vx: (Math.random() - 0.5) * 0.5, vy: (Math.random() - 0.5) * 0.5,
            r: Math.random() * 2 + 0.5,
            color: Math.random() > 0.5 ? "rgba(8,145,178,0.6)" : "rgba(245,158,11,0.6)",
        });
    }

    function draw() {
        ctx.clearRect(0, 0, w, h);
        particles.forEach((p) => {
            p.x += p.vx; p.y += p.vy;
            if (p.x < 0) p.x = w; if (p.x > w) p.x = 0;
            if (p.y < 0) p.y = h; if (p.y > h) p.y = 0;
            ctx.beginPath();
            ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
            ctx.fillStyle = p.color;
            ctx.fill();
        });
        // 连线近距离粒子
        for (let i = 0; i < particles.length; i++) {
            for (let j = i + 1; j < particles.length; j++) {
                const dx = particles[i].x - particles[j].x,
                      dy = particles[i].y - particles[j].y,
                      dist = Math.sqrt(dx * dx + dy * dy);
                if (dist < 100) {
                    ctx.beginPath();
                    ctx.moveTo(particles[i].x, particles[i].y);
                    ctx.lineTo(particles[j].x, particles[j].y);
                    ctx.strokeStyle = `rgba(8,145,178,${0.15 * (1 - dist / 100)})`;
                    ctx.lineWidth = 0.5;
                    ctx.stroke();
                }
            }
        }
        requestAnimationFrame(draw);
    }
    draw();
};

// ── 首页跳转到上传区 ────────────────────────────────
window.scrollToUpload = function () {
    const el = document.getElementById("quick-upload");
    if (el) el.scrollIntoView({ behavior: "smooth" });
};

// ── 首页批量处理 (跳转到 process.html) ──────────────
window.processFiles = function () {
    if (window._quickFiles && window._quickFiles.length > 0) {
        // 把文件暂存到 sessionStorage (不能存 File 对象, 提示用户到处理页)
        alert("请前往「图像处理」页面上传这三个时相的文件以获得最佳效果。");
    }
    window.location.href = "/process.html";
};

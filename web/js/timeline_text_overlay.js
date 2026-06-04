import { app } from "../../../scripts/app.js";
import { api } from "../../../scripts/api.js";

const TEXT_OVERLAY_NODES = new Set([
	"TimelineTextOverlayDynamic",
	"TimelineTextOverlayAutogrow",
	"VideoAddTimelineText",
]);

const PREVIEW_STYLE_ID = "timeline-ffmpeg-text-overlay-styles";
const loadedFontFaces = new Set();

let fontsCache = null;

async function fetchFonts() {
	if (fontsCache) {
		return fontsCache;
	}
	try {
		const res = await api.fetchApi("/timeline_ffmpeg/fonts");
		if (!res.ok) {
			return [];
		}
		const data = await res.json();
		fontsCache = data.fonts || [];
		return fontsCache;
	} catch {
		return [];
	}
}

function ensureStyles() {
	if (document.getElementById(PREVIEW_STYLE_ID)) {
		return;
	}
	const style = document.createElement("style");
	style.id = PREVIEW_STYLE_ID;
	style.textContent = `
.timeline-ffmpeg-text-preview {
	margin-top: 6px;
	padding: 10px 8px;
	min-height: 48px;
	border: 1px dashed #666;
	border-radius: 4px;
	background: #1e1e1e;
	color: #fff;
	word-break: break-word;
	line-height: 1.25;
}
`;
	document.head.appendChild(style);
}

async function loadFontFace(name, path) {
	const key = `${name}::${path}`;
	if (loadedFontFaces.has(key)) {
		return loadedFontFaces.get(key);
	}
	const family = `TimelineFFmpeg_${name.replace(/[^a-zA-Z0-9]/g, "_")}`;
	const face = new FontFace(
		family,
		`url(/timeline_ffmpeg/fontfile?path=${encodeURIComponent(path)})`,
	);
	await face.load();
	document.fonts.add(face);
	loadedFontFaces.set(key, family);
	return family;
}

function widgetByName(node, name) {
	return node.widgets?.find((w) => w.name === name);
}

function looksLikeFontPath(value) {
	if (!value) {
		return false;
	}
	const v = String(value).trim();
	return /\.(ttf|otf|ttc)$/i.test(v) || v.includes("/") || v.includes("\\");
}

function findFont(fonts, node) {
	const pathWidget = widgetByName(node, "font_path");
	const nameWidget = widgetByName(node, "font_name");
	const pathValue = pathWidget?.value || "";

	if (looksLikeFontPath(pathValue)) {
		const normalized = String(pathValue).replace(/\\/g, "/").toLowerCase();
		return (
			fonts.find((f) => String(f.path).replace(/\\/g, "/").toLowerCase() === normalized) ||
			null
		);
	}

	const name = String(pathValue || nameWidget?.value || "").trim().toLowerCase();
	if (!name) {
		return fonts[0] || null;
	}
	return fonts.find((f) => String(f.name).toLowerCase() === name) || fonts[0] || null;
}

function normalizeHexColor(value, fallback) {
	const raw = String(value ?? "").trim();
	if (!raw) {
		return fallback;
	}
	if (raw.startsWith("#")) {
		return raw.length >= 4 ? raw : fallback;
	}
	return raw;
}

function readPreviewState(node, fonts) {
	const previewWidget = widgetByName(node, "preview_text");
	const boldWidget = widgetByName(node, "bold");
	const italicWidget = widgetByName(node, "italic");
	const underlineWidget = widgetByName(node, "underline");
	const sizeWidget = widgetByName(node, "default_fontsize");
	const fillWidget = widgetByName(node, "default_fontcolor");
	const strokeWidthWidget = widgetByName(node, "default_stroke_width");
	const strokeColorWidget = widgetByName(node, "default_stroke_color");

	return {
		font: findFont(fonts, node),
		previewText: previewWidget?.value || "The quick brown fox",
		bold: !!boldWidget?.value,
		italic: !!italicWidget?.value,
		underline: !!underlineWidget?.value,
		fontSize: sizeWidget?.value || 48,
		fillColor: normalizeHexColor(fillWidget?.value, "#FFFFFF"),
		strokeWidth: Math.max(0, Number(strokeWidthWidget?.value) || 0),
		strokeColor: normalizeHexColor(strokeColorWidget?.value, "#000000"),
	};
}

async function updateTextPreview(node, previewEl, fonts) {
	const state = readPreviewState(node, fonts);
	const entry = state.font;
	let family = "sans-serif";
	if (entry?.path) {
		try {
			family = await loadFontFace(entry.name, entry.path);
		} catch {
			family = entry.name;
		}
	} else if (entry?.name) {
		family = entry.name;
	}

	previewEl.textContent = state.previewText;
	previewEl.style.fontFamily = family;
	previewEl.style.fontSize = `${Math.min(72, Math.max(12, Number(state.fontSize) || 48))}px`;
	previewEl.style.fontWeight = state.bold ? "700" : "400";
	previewEl.style.fontStyle = state.italic ? "italic" : "normal";
	previewEl.style.textDecoration = state.underline ? "underline" : "none";
	previewEl.style.color = state.fillColor;
	if (state.strokeWidth > 0) {
		previewEl.style.webkitTextStroke = `${state.strokeWidth}px ${state.strokeColor}`;
		previewEl.style.paintOrder = "stroke fill";
	} else {
		previewEl.style.webkitTextStroke = "";
		previewEl.style.paintOrder = "";
	}
}

function hookWidgetCallbacks(node, fonts, previewEl) {
	const refresh = () => updateTextPreview(node, previewEl, fonts);
	for (const wname of [
		"font_path",
		"font_name",
		"preview_text",
		"bold",
		"italic",
		"underline",
		"default_fontsize",
		"default_fontcolor",
		"default_stroke_width",
		"default_stroke_color",
	]) {
		const w = widgetByName(node, wname);
		if (!w || w.timelineFFmpegPreviewHooked) {
			continue;
		}
		w.timelineFFmpegPreviewHooked = true;
		const orig = w.callback;
		w.callback = function () {
			if (orig) {
				orig.apply(this, arguments);
			}
			refresh();
		};
	}
	refresh();
}

function setupTextOverlayNode(node, fonts) {
	if (node.timelineFFmpegUiReady) {
		return;
	}
	node.timelineFFmpegUiReady = true;
	ensureStyles();

	const previewEl = document.createElement("div");
	previewEl.className = "timeline-ffmpeg-text-preview";
	previewEl.title = "Live preview (UI only)";

	node.addDOMWidget("text_style_preview", "preview", previewEl, {
		serialize: false,
	});

	// font_path uses native IO.Combo on V3 nodes; only add live preview here.
	const tryHook = () => hookWidgetCallbacks(node, fonts, previewEl);

	tryHook();
	requestAnimationFrame(tryHook);
	setTimeout(tryHook, 250);
	setTimeout(tryHook, 1000);

	node.setSize(node.computeSize());
}

app.registerExtension({
	name: "ComfyUI.TimelineFFmpeg.TextOverlayUI",

	async beforeRegisterNodeDef(nodeType, nodeData) {
		if (!TEXT_OVERLAY_NODES.has(nodeData.name)) {
			return;
		}

		const fonts = await fetchFonts();
		const onNodeCreated = nodeType.prototype.onNodeCreated;
		nodeType.prototype.onNodeCreated = function () {
			const result = onNodeCreated?.apply(this, arguments);
			setupTextOverlayNode(this, fonts);
			return result;
		};

		const onConfigure = nodeType.prototype.onConfigure;
		nodeType.prototype.onConfigure = function () {
			const result = onConfigure?.apply(this, arguments);
			if (this.timelineFFmpegUiReady) {
				const previewEl = this.widgets?.find((w) => w.name === "text_style_preview")?.element;
				if (previewEl) {
					hookWidgetCallbacks(this, fonts, previewEl);
				}
			}
			return result;
		};
	},
});

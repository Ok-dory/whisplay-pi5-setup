"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.llmFuncMap = exports.llmToolsForGemini = exports.llmTools = void 0;
const type_1 = require("../type");
const lodash_1 = require("lodash");
const utils_1 = require("../utils");
const image_generation_1 = require("./image-generation");
const vision_1 = require("./vision");
const web_search_1 = require("./web-search");
const local_memory_1 = require("./local-memory");
const mempalace_1 = require("./mempalace");
const hardness_command_1 = require("./hardness-command");
const plugin_1 = require("../plugin");
// ── Collect tools from all llm-tools plugins ────────────────
const pluginTools = [];
const wakeWordEnabled = (process.env.WAKE_WORD_ENABLED || "").toLowerCase() === "true";
if (wakeWordEnabled) {
    pluginTools.push({
        type: "function",
        function: {
            name: "endConversation",
            description: "Mark the current wakeword conversation to end after your next reply. Call this when the user clearly wants to stop, end, or wrap up the conversation. Do not mention the function name.",
            parameters: {},
        },
        func: async () => {
            return `${type_1.ToolReturnTag.Success}This conversation will end after your reply.`;
        },
    });
}
const activated = plugin_1.pluginRegistry.activateAllPluginsSync("llm-tools");
for (const { name, provider } of activated) {
    try {
        const tools = provider.getTools();
        pluginTools.push(...tools);
        console.log(`[LLM-Tools] Loaded ${tools.length} tool(s) from llm-tools plugin: ${name}`);
    }
    catch (e) {
        console.error(`[LLM-Tools] Failed to get tools from ${name}:`, e.message);
    }
}
// ── Add image-generation, vision & web search tools ──────────
(0, image_generation_1.addImageGenerationTools)(pluginTools);
(0, vision_1.addVisionTools)(pluginTools);
(0, web_search_1.addWebSearchTools)(pluginTools);
(0, local_memory_1.addLocalMemoryTools)(pluginTools);
(0, mempalace_1.addMemPalaceTools)(pluginTools);
(0, hardness_command_1.addHardnessCommandTools)(pluginTools);
// ── custom: Coral vision tool ───────────────────────────────
if ((process.env.CORAL_VISION_TOOL || "").toLowerCase() === "true") {
    const __http = require("http");
    pluginTools.push({
        type: "function",
        function: {
            name: "getVision",
            description: "카메라로 지금 눈앞에 보이는 사물 목록을 가져온다. 무엇이 보이는지 물으면 이 도구를 사용한다.",
            parameters: { type: "object", properties: {} },
        },
        func: async () => new Promise((resolve) => {
            const req = __http.get("http://127.0.0.1:8890/latest", (res) => {
                let b = "";
                res.on("data", (d) => (b += d));
                res.on("end", () => {
                    console.log("[getVision] raw:", b);
                    try {
                        const j = JSON.parse(b);
                        const KO = {person:"사람",bicycle:"자전거",car:"자동차",motorcycle:"오토바이",
                            airplane:"비행기",bus:"버스",train:"기차",truck:"트럭",boat:"보트",
                            bench:"벤치",bird:"새",cat:"고양이",dog:"개",bottle:"병",
                            "wine glass":"와인잔",cup:"컵",fork:"포크",knife:"칼",spoon:"숟가락",
                            bowl:"그릇",banana:"바나나",apple:"사과",orange:"오렌지",chair:"의자",
                            couch:"소파","potted plant":"화분",bed:"침대","dining table":"식탁",
                            tv:"텔레비전",laptop:"노트북",mouse:"마우스",remote:"리모컨",
                            keyboard:"키보드","cell phone":"휴대폰",microwave:"전자레인지",
                            oven:"오븐",sink:"싱크대",refrigerator:"냉장고",book:"책",
                            clock:"시계",vase:"꽃병",scissors:"가위","teddy bear":"곰인형",
                            toothbrush:"칫솔",backpack:"배낭",umbrella:"우산",handbag:"핸드백",
                            tie:"넥타이",suitcase:"여행가방"};
                        const names = [...new Set((j.objects || []).map((o) => KO[o.label] || o.label))];
                        resolve(names.length
                            ? "카메라에 지금 보이는 것: " + names.join(", ")
                            : "카메라에 인식되는 사물이 없습니다.");
                    } catch (e) { resolve("비전 서비스 응답 해석 실패"); }
                });
            });
            req.on("error", () => resolve("비전 서비스에 연결할 수 없습니다."));
            req.setTimeout(3000, () => { req.destroy(); resolve("비전 서비스 응답 시간 초과"); });
        }),
    });
    console.log("[LLM-Tools] Added getVision (Coral) tool");
}
// ── Exported aggregated tool lists ──────────────────────────
exports.llmTools = [...pluginTools];
exports.llmToolsForGemini = (process.env.LLM_SERVER || "").toLowerCase() === "gemini"
    ? pluginTools.map((tool) => {
        const newTool = (0, lodash_1.cloneDeep)(tool);
        if (newTool.function && newTool.function.parameters) {
            newTool.function.parameters = (0, utils_1.transformToGeminiType)(newTool.function.parameters);
        }
        return newTool;
    })
    : [];
exports.llmFuncMap = exports.llmTools.reduce((acc, tool) => {
    acc[tool.function.name] = tool.func;
    return acc;
}, {});

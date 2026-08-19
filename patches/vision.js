"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.addVisionTools = void 0;
const type_1 = require("../type");
const dotenv_1 = __importDefault(require("dotenv"));
const image_1 = require("../utils/image");
const plugin_1 = require("../plugin");
dotenv_1.default.config();
const visionServer = (process.env.VISION_SERVER || "").toLowerCase();
const enableCamera = process.env.ENABLE_CAMERA === "true";
const getVisionTool = () => {
    if (!visionServer)
        return null;
    const visionTools = [];
    try {
        const provider = plugin_1.pluginRegistry.activatePluginSync("vision", visionServer);
        provider.addVisionTools(visionTools);
    }
    catch (e) {
        console.warn(e.message);
    }
    return visionTools.find((tool) => tool.function.name === "describeImage") || null;
};
const visionTools = [];
if (enableCamera) {
    visionTools.push({
        type: "function",
        function: {
            name: "showCapturedImage",
            description: "Take a NEW photo with the device camera right now and display it. Always call this immediately before describeImage so the analysis uses a fresh image.",
            parameters: {},
        },
        func: async () => {
            try {
                const net = require("net");
                const nodePath = require("path");
                const fs = require("fs");
                const dir = nodePath.resolve(process.cwd(), "data", "camera");
                fs.mkdirSync(dir, { recursive: true });
                const imgPath = nodePath.join(dir, `shot_${Date.now()}.jpg`);
                await new Promise((resolve, reject) => {
                    const sock = net.createConnection({ host: "127.0.0.1", port: 18765 }, () => {
                        sock.write(JSON.stringify({ cmd: "capture", path: imgPath }) + "\n");
                    });
                    let buf = "";
                    sock.setTimeout(8000);
                    sock.on("data", (d) => { buf += d.toString(); if (buf.includes("\n")) sock.end(); });
                    sock.on("timeout", () => { sock.destroy(); reject(new Error("timeout")); });
                    sock.on("error", reject);
                    sock.on("close", () => {
                        try {
                            const res = JSON.parse((buf.trim().split("\n")[0]) || "{}");
                            if (res.ok) resolve(); else reject(new Error(res.error || "capture failed"));
                        } catch (e) { reject(e); }
                    });
                });
                if (fs.existsSync(imgPath)) {
                    console.log("[Vision] fresh capture:", imgPath);
                    (0, image_1.setLatestCapturedImg)(imgPath);
                    (0, image_1.setPendingCapturedImgForChat)(imgPath);
                }
            }
            catch (e) {
                console.warn("[Vision] fresh capture failed:", e.message);
            }
            const result = (0, image_1.showLatestCapturedImg)();
            return result
                ? `${type_1.ToolReturnTag.Success} Ready to show.`
                : `${type_1.ToolReturnTag.Error} No captured image to display.`;
        },
    });
}
if (visionServer) {
    visionTools.push({
        type: "function",
        function: {
            name: "describeImage",
            description: "Use this tool when user wants to analyze and interpret an image with the help of vision model, the tool will get the latest showed image byitself and answer questions about the image.",
            parameters: {
                type: "object",
                properties: {
                    prompt: {
                        type: "string",
                        description: "The query or prompt to help with interpreting the image, e.g., 'What is in this image?'",
                    },
                },
                required: ["prompt"],
            },
        },
        func: async (params) => {
            const tool = getVisionTool();
            if (!tool)
                return `${type_1.ToolReturnTag.Error} Vision is not available.`;
            return tool.func(params);
        },
    });
}
const addVisionTools = (tools) => {
    console.log(`Vision tools added: ${visionTools.map((t) => t.function.name).join(", ")}`);
    tools.push(...visionTools);
};
exports.addVisionTools = addVisionTools;

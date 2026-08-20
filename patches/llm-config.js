"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.systemPrompt = exports.shouldResetChatHistory = exports.updateLastMessageTime = exports.lastMessageTime = exports.CHAT_HISTORY_RESET_TIME = void 0;
require("dotenv").config();
const baseSystemPrompt = process.env.SYSTEM_PROMPT ||
    "You are a young and cheerful girl who loves to talk, chat, help others, and learn new things. You enjoy using emoji expressions. Never answer longer than 200 words. Always keep your answers concise and to the point.";
const speechFriendlyPrompt = (process.env.DISABLE_SPEECH_PROMPT || "").toLowerCase() === "true" ? "" : " Format your replies for spoken text-to-speech. Do not use Markdown formatting that sounds awkward when read aloud, such as tables, code blocks, headings, bullet lists, numbered lists, inline links, footnote markers, or decorative separators. Use natural conversational sentences and plain punctuation instead.";
const wakeWordEnabled = (process.env.WAKE_WORD_ENABLED || "").toLowerCase() === "true";
const wakeWordConversationToolPrompt = wakeWordEnabled
    ? " If the endConversation tool is available and the user clearly wants to end the current conversation, call that tool before giving your brief final reply."
    : "";
// default 5 minutes
exports.CHAT_HISTORY_RESET_TIME = parseInt(process.env.CHAT_HISTORY_RESET_TIME || "300", 10) * 1000; // convert to milliseconds
exports.lastMessageTime = 0;
const updateLastMessageTime = () => {
    exports.lastMessageTime = Date.now();
};
exports.updateLastMessageTime = updateLastMessageTime;
const shouldResetChatHistory = () => {
    return Date.now() - exports.lastMessageTime > exports.CHAT_HISTORY_RESET_TIME;
};
exports.shouldResetChatHistory = shouldResetChatHistory;
exports.systemPrompt = `${baseSystemPrompt}${speechFriendlyPrompt}${wakeWordConversationToolPrompt}`;

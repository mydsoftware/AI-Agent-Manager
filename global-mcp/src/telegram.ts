export interface TelegramAgentEnv {
  GITHUB_TOKEN: string;
  GITHUB_OWNER: string;
  AUTONOMOUS_AGENT_REPO: string;
  TELEGRAM_BOT_TOKEN: string;
  TELEGRAM_WEBHOOK_SECRET: string;
  TELEGRAM_ALLOWED_CHAT_ID: string;
}
type Json = Record<string, any>;
const AGENT_DEFAULT = "mydsoftware/GitHub-Autonomous-Agent";
function response(body: Json, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json; charset=utf-8" } });
}
function equalSecret(a: string, b: string): boolean {
  if (!a || a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}
function agentRepository(env: TelegramAgentEnv): string {
  const value = (env.AUTONOMOUS_AGENT_REPO || "").trim();
  return value ? (value.includes("/") ? value : env.GITHUB_OWNER + "/" + value) : AGENT_DEFAULT;
}
function toBase64(value: string): string {
  const bytes = new TextEncoder().encode(value);
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary);
}
function fromBase64(value: string): string {
  const binary = atob(value.replace(/\s/g, ""));
  return new TextDecoder().decode(Uint8Array.from(binary, c => c.charCodeAt(0)));
}
async function github(env: TelegramAgentEnv, path: string, init: RequestInit = {}): Promise<any> {
  const res = await fetch("https://api.github.com" + path, {
    ...init,
    headers: {
      accept: "application/vnd.github+json",
      authorization: "Bearer " + env.GITHUB_TOKEN,
      "x-github-api-version": "2022-11-28",
      "user-agent": "AI-Agent-Manager-Telegram",
      ...(init.headers || {}),
    },
  });
  const raw = await res.text();
  let data: any = raw;
  try { data = JSON.parse(raw); } catch {}
  if (!res.ok) throw new Error("GitHub API " + res.status + ": " + (data?.message || String(data).slice(0, 300)));
  return data;
}
async function telegram(env: TelegramAgentEnv, method: string, payload: Json): Promise<any> {
  const res = await fetch("https://api.telegram.org/bot" + env.TELEGRAM_BOT_TOKEN + "/" + method, {
    method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(payload),
  });
  const data: any = await res.json();
  if (!res.ok || !data.ok) throw new Error("Telegram API request failed: " + method);
  return data.result;
}
async function send(env: TelegramAgentEnv, chatId: string, text: string): Promise<void> {
  await telegram(env, "sendMessage", { chat_id: chatId, text: text.slice(0, 3900), disable_web_page_preview: true });
}
function slug(value: string): string {
  return value.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 35) || "ai-project";
}
function validRepo(value: string): string {
  const repo = value.trim();
  if (!/^[a-zA-Z0-9_.-]+\/[a-zA-Z0-9_.-]+$/.test(repo)) throw new Error("نام مخزن باید owner/repository باشد.");
  return repo;
}
async function putFile(env: TelegramAgentEnv, repo: string, path: string, content: string, branch: string, message: string): Promise<void> {
  const payload: Json = { message, content: toBase64(content), branch };
  try {
    const current = await github(env, "/repos/" + repo + "/contents/" + path + "?ref=" + encodeURIComponent(branch));
    if (current?.sha) payload.sha = current.sha;
  } catch (error) {
    if (!String(error).includes("GitHub API 404")) throw error;
  }
  await github(env, "/repos/" + repo + "/contents/" + path, {
    method: "PUT", headers: { "content-type": "application/json" }, body: JSON.stringify(payload),
  });
}
async function readFile(env: TelegramAgentEnv, repo: string, path: string): Promise<string> {
  const file = await github(env, "/repos/" + repo + "/contents/" + path);
  if (!file?.content) throw new Error("فایل " + path + " پیدا نشد.");
  return fromBase64(file.content);
}
async function dispatch(env: TelegramAgentEnv, repo: string, branch: string, request: string): Promise<void> {
  const target = agentRepository(env).split("/");
  await github(env, "/repos/" + target[0] + "/" + target[1] + "/dispatches", {
    method: "POST", headers: { "content-type": "application/json" },
    body: JSON.stringify({ event_type: "telegram-project", client_payload: {
      target_repository: repo, target_branch: branch, request, source: "telegram",
    }}),
  });
}
async function newProject(env: TelegramAgentEnv, chatId: string, raw: string, updateId: number): Promise<void> {
  const input = raw.replace(/^\s*\/new(?:@\w+)?\s*/i, "").trim();
  if (!input) {
    await send(env, chatId, "ساخت پروژه:\n/new نام-مخزن | شرح کامل پروژه\n\nیا فقط شرح پروژه را ارسال کن تا نام خودکار ساخته شود.");
    return;
  }
  const split = input.indexOf("|");
  const explicitName = split >= 0 ? input.slice(0, split).trim() : "";
  const request = (split >= 0 ? input.slice(split + 1) : input).trim();
  if (!request) throw new Error("شرح پروژه خالی است.");
  const name = (explicitName ? slug(explicitName) : "ai-project") + "-" + String(updateId).slice(-8);
  const created = await github(env, "/user/repos", {
    method: "POST", headers: { "content-type": "application/json" },
    body: JSON.stringify({
      name, description: "پروژه عمومی ساخته‌شده توسط عامل خودمختار تلگرامی",
      private: false, auto_init: true, has_issues: true, has_projects: false, has_wiki: false,
    }),
  });
  const repo = String(created.full_name);
  const branch = String(created.default_branch || "main");
  const project = {
    source: "AI-Agent-Manager Telegram",
    request, project_name: explicitName || name, project_type: "software",
    visibility: "public", status: "queued", created_at: new Date().toISOString(),
  };
  await putFile(env, repo, "PROJECT_REQUEST.json", JSON.stringify(project, null, 2) + "\n", branch, "ثبت درخواست پروژه");
  await putFile(env, repo, "agent/state.json", JSON.stringify({
    status: "queued", phase: "waiting_for_runner", iteration: 0,
    updated_at: new Date().toISOString(), message: "درخواست در صف اجرا قرار گرفت.",
  }, null, 2) + "\n", branch, "ثبت وضعیت اولیه عامل");
  await putFile(env, repo, "README.md",
    "# " + (explicitName || name) + "\n\nاین پروژه از طریق ربات تلگرام ساخته شده است.\n\n## درخواست اولیه\n\n" + request + "\n\nوضعیت اجرا در فایل agent/state.json ثبت می‌شود.\n",
    branch, "افزودن راهنمای اولیه پروژه");
  await dispatch(env, repo, branch, request);
  await send(env, chatId, "پروژه ساخته شد و اجرای ابری شروع شد.\n\nمخزن عمومی:\nhttps://github.com/" + repo +
    "\n\nپیگیری:\n/status " + repo + "\nتوقف:\n/stop " + repo + "\nادامه:\n/resume " + repo);
}
async function status(env: TelegramAgentEnv, chatId: string, input: string): Promise<void> {
  const repo = validRepo(input);
  const state = JSON.parse(await readFile(env, repo, "agent/state.json"));
  const lines = [
    "پروژه: " + repo,
    "وضعیت: " + (state.status || "نامشخص"),
    "مرحله: " + (state.phase || "نامشخص"),
    "تکرار: " + (state.iteration ?? 0),
    state.last_summary ? "گزارش: " + state.last_summary : "",
    state.last_error ? "خطا: " + state.last_error : "",
    state.updated_at ? "به‌روزرسانی: " + state.updated_at : "",
    "https://github.com/" + repo,
  ].filter(Boolean);
  await send(env, chatId, lines.join("\n"));
}
async function resume(env: TelegramAgentEnv, chatId: string, input: string): Promise<void> {
  const repo = validRepo(input);
  const project = JSON.parse(await readFile(env, repo, "PROJECT_REQUEST.json"));
  const metadata = await github(env, "/repos/" + repo);
  const branch = String(metadata.default_branch || "main");
  await putFile(env, repo, "agent/state.json", JSON.stringify({
    status: "queued", phase: "resuming", updated_at: new Date().toISOString(),
    message: "درخواست از تلگرام از سر گرفته شد.",
  }, null, 2) + "\n", branch, "ازسرگیری اجرای عامل");
  await dispatch(env, repo, branch, String(project.request || ""));
  await send(env, chatId, "اجرای پروژه از سر گرفته شد:\nhttps://github.com/" + repo);
}
async function stop(env: TelegramAgentEnv, chatId: string, input: string): Promise<void> {
  const repo = validRepo(input);
  const agent = agentRepository(env).split("/");
  const runs = await github(env, "/repos/" + agent[0] + "/" + agent[1] + "/actions/runs?per_page=50");
  const active = (runs.workflow_runs || []).filter((run: Json) =>
    run.status === "in_progress" && String(run.display_title || run.name || "").includes(repo));
  if (!active.length) {
    await send(env, chatId, "اجرای فعالی برای این پروژه پیدا نشد. برای مشاهده وضعیت /status را اجرا کن.");
    return;
  }
  for (const run of active) {
    await github(env, "/repos/" + agent[0] + "/" + agent[1] + "/actions/runs/" + run.id + "/cancel", { method: "POST" });
  }
  const metadata = await github(env, "/repos/" + repo);
  await putFile(env, repo, "agent/state.json", JSON.stringify({
    status: "stopped", phase: "user_requested_stop", updated_at: new Date().toISOString(),
  }, null, 2) + "\n", String(metadata.default_branch || "main"), "توقف اجرای عامل");
  await send(env, chatId, "اجرای فعال پروژه متوقف شد:\nhttps://github.com/" + repo);
}
async function message(env: TelegramAgentEnv, data: Json, updateId: number): Promise<void> {
  const chatId = String(data.chat?.id ?? "");
  if (!chatId || chatId !== String(env.TELEGRAM_ALLOWED_CHAT_ID || "")) return;
  const text = String(data.text || "").trim();
  if (!text) return;
  if (/^\/(start|help)(?:@\w+)?$/i.test(text)) {
    await send(env, chatId,
      "ربات برنامه‌نویس آماده است.\n\n/new نام-مخزن | شرح پروژه\n/status owner/repository\n/stop owner/repository\n/resume owner/repository\n\nهمه مخزن‌ها عمومی‌اند؛ رمز و کلید API ارسال نکن.");
  } else if (/^\/status(?:@\w+)?\s+/i.test(text)) {
    await status(env, chatId, text.replace(/^\/status(?:@\w+)?\s+/i, ""));
  } else if (/^\/resume(?:@\w+)?\s+/i.test(text)) {
    await resume(env, chatId, text.replace(/^\/resume(?:@\w+)?\s+/i, ""));
  } else if (/^\/stop(?:@\w+)?\s+/i.test(text)) {
    await stop(env, chatId, text.replace(/^\/stop(?:@\w+)?\s+/i, ""));
  } else if (/^\/new(?:@\w+)?(?:\s|$)/i.test(text)) {
    await newProject(env, chatId, text, updateId);
  } else if (text.startsWith("/")) {
    await send(env, chatId, "دستور ناشناخته است. /help را بفرست.");
  } else {
    await newProject(env, chatId, text, updateId);
  }
}
export async function handleTelegramWebhook(request: Request, env: TelegramAgentEnv): Promise<Response> {
  if (request.method !== "POST") return response({ ok: false, error: "method_not_allowed" }, 405);
  const supplied = request.headers.get("x-telegram-bot-api-secret-token") || "";
  if (!equalSecret(supplied, env.TELEGRAM_WEBHOOK_SECRET || "")) return response({ ok: false, error: "unauthorized" }, 401);
  if (!env.TELEGRAM_BOT_TOKEN || !env.GITHUB_TOKEN || !env.TELEGRAM_ALLOWED_CHAT_ID) {
    return response({ ok: false, error: "service_not_configured" }, 503);
  }
  let update: Json;
  try { update = await request.json() as Json; } catch { return response({ ok: false, error: "invalid_json" }, 400); }
  try {
    if (update.message) await message(env, update.message, Number(update.update_id || 0));
  } catch (error) {
    const chatId = String(update.message?.chat?.id ?? "");
    if (chatId && chatId === String(env.TELEGRAM_ALLOWED_CHAT_ID)) {
      try { await send(env, chatId, "خطا در اجرای درخواست: " + String(error).slice(0, 700)); } catch {}
    }
  }
  return response({ ok: true });
}

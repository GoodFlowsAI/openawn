// The widget's look, from docs/design.md ("The chat widget"). Always light: it sits
// on the customer's site. Inside a Shadow DOM, so the site's CSS can't reach it.

export const styles = `
:host { all: initial; }
.oa { --ink: #17201B; --muted: #56615B; --line: #E2E7E4; --bot: #F0F3F1;
  position: fixed; bottom: 20px; right: 20px; z-index: 2147483000;
  font: 14px/1.45 Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
  color: var(--ink); -webkit-font-smoothing: antialiased; }
.oa[data-position="left"] { right: auto; left: 20px; }
.oa *, .oa *::before, .oa *::after { box-sizing: border-box; }
button, input { font: inherit; color: inherit; }
button { cursor: pointer; }
:focus-visible { outline: 2px solid var(--ink); outline-offset: 2px; }

.launcher { display: flex; align-items: center; gap: 8px; height: 52px; max-width: 260px;
  padding: 0 20px; border: 0; border-radius: 999px; background: var(--color); color: var(--on-color);
  font-weight: 600; box-shadow: 0 16px 40px rgba(10,20,16,.18); }
.launcher span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.oa.open .launcher { display: none; }

.panel { display: flex; flex-direction: column; width: 360px; height: min(600px, calc(100vh - 40px));
  background: #fff; border: 1px solid var(--line); border-radius: 18px; overflow: hidden;
  box-shadow: 0 16px 40px rgba(10,20,16,.18); }
.panel[hidden] { display: none; }

.header { display: flex; align-items: center; gap: 10px; padding: 14px 16px;
  background: var(--color); color: var(--on-color); }
.avatar { display: grid; place-items: center; width: 34px; height: 34px; border-radius: 50%;
  background: rgba(255,255,255,.35); flex: none; }
.title { flex: 1; min-width: 0; }
.title strong { display: block; font-size: 15px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.title small { display: block; font-size: 12px; opacity: .8; }
.close { display: grid; place-items: center; width: 32px; height: 32px; border: 0; border-radius: 50%;
  background: transparent; color: inherit; }

.messages { flex: 1; overflow-y: auto; padding: 16px; display: flex; flex-direction: column; gap: 10px; }
.msg { max-width: 85%; padding: 10px 13px; white-space: pre-wrap; overflow-wrap: anywhere; }
.msg.user { align-self: flex-end; background: var(--color); color: var(--on-color); border-radius: 16px 16px 4px 16px; }
.msg.bot { align-self: flex-start; background: var(--bot); color: var(--ink); border-radius: 16px 16px 16px 4px; }
.msg.bot.error { color: #8A2A1F; }
.typing::after { content: "…"; animation: blink 1s infinite; }
@keyframes blink { 50% { opacity: .3; } }
@media (prefers-reduced-motion: reduce) { .typing::after { animation: none; } }
.sources { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
.chip { display: inline-flex; align-items: center; gap: 5px; max-width: 100%; padding: 4px 10px;
  border: 1px solid var(--line); border-radius: 999px; background: #fff; color: var(--ink);
  font-size: 12px; font-weight: 600; text-decoration: none; }
.chip span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.chip svg { width: 13px; height: 13px; flex: none; }

.lead { display: grid; gap: 6px; margin-top: 10px; }
.lead input { height: 38px; padding: 0 12px; border: 1px solid var(--line); border-radius: 10px; background: #fff; }
.lead button { height: 38px; border: 0; border-radius: 10px; background: var(--color); color: var(--on-color); font-weight: 600; }
.lead small { color: #8A2A1F; font-size: 12px; }
.thanks { margin: 8px 0 0; font-weight: 600; }
.starters { display: flex; flex-wrap: wrap; gap: 6px; }
.starter { padding: 6px 12px; border: 1px solid var(--line); border-radius: 999px; background: #fff; font-size: 13px; }

.ask { display: flex; gap: 8px; padding: 10px 12px; border-top: 1px solid var(--line); }
.ask input { flex: 1; min-width: 0; height: 40px; padding: 0 14px; border: 1px solid var(--line);
  border-radius: 999px; background: #fff; }
.send { display: grid; place-items: center; width: 40px; height: 40px; border: 0; border-radius: 50%;
  background: var(--color); color: var(--on-color); flex: none; }
.send:disabled { opacity: .5; cursor: default; }
.footer { padding: 0 0 8px; text-align: center; font-size: 11px; color: var(--muted); }
.footer a { color: inherit; }

@media (max-width: 480px) {
  .oa.open { inset: 0; }
  .oa.open .panel { width: 100%; height: 100%; border-radius: 0; border: 0; }
}
`;

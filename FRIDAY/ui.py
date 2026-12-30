# The window: 3D purple jellyfish, chat, quick buttons, typing box and mic button.
# Needs: pip install pywebview
import queue
import threading

import webview

import config

# The assistant thread and the window only talk through these.
updates = queue.Queue()      # assistant -> window
typed = queue.Queue()        # window -> assistant
mic_on = True
stop = threading.Event()  # set by the Stop button


def set_status(status):
    label = f"Say: {config.WAKE_PHRASE}" if status == "Waiting" else status
    updates.put(["status", status, label])


def add_message(who, text):
    updates.put(["message", who, str(text)])


def set_mic(on):
    """Switch the mic on or off and update the button to match."""
    global mic_on
    mic_on = on
    updates.put(["mic", on])


class Api:
    """Functions the window's JavaScript is allowed to call."""

    def poll(self):
        items = []
        while not updates.empty():
            items.append(updates.get())
        return items

    def send(self, command):
        typed.put(command)

    def stop_speaking(self):
        stop.set()

    def toggle_mic(self):
        global mic_on
        mic_on = not mic_on
        return mic_on


# The page itself: style, jellyfish drawing, layout and script.
PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;700&display=swap">
<style>body{margin:0}
.float{animation:float 3s ease-in-out infinite}
.blink{animation:blink 4s infinite;transform-box:fill-box;transform-origin:center}
.sway{animation:sway 2s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:top center}
.wing{animation:flap 1.5s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:top right}
.wing.r{animation-name:flapr;transform-origin:top left}
.light{animation:pulse 1.4s ease-in-out infinite}
@keyframes float{50%{transform:translateY(-8px)}}
@keyframes blink{0%,92%,100%{transform:scaleY(1)}96%{transform:scaleY(.1)}}
@keyframes sway{from{transform:rotate(-6deg)}to{transform:rotate(6deg)}}
@keyframes flap{to{transform:rotate(14deg)}}
@keyframes flapr{to{transform:rotate(-14deg)}}
@keyframes pulse{50%{opacity:.35}}
.turn{animation:turn 5s ease-in-out infinite alternate;transform-origin:100px 90px}
@keyframes turn{from{transform:perspective(500px) rotateY(-22deg)}to{transform:perspective(500px) rotateY(22deg)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
html,body{height:100%;overflow:hidden}
body{display:flex;flex-direction:column;gap:12px;box-sizing:border-box;padding:20px;font:14px Inter,'Segoe UI',sans-serif;color:#f5f3ff;background:radial-gradient(circle at 50% 28%,#3b2170,#170f2e 65%)}
header,.status,.row,.chips{display:flex;gap:8px;align-items:center}
header{justify-content:space-between}h1{margin:0;font-size:20px}
#light{width:10px;height:10px;border-radius:50%}
.jelly{height:30vh;max-height:238px;min-height:110px;align-self:center;flex:none}
#chat{flex:1;min-height:0;overflow-y:auto;display:flex;flex-direction:column;gap:10px}
.msg{align-self:flex-start;max-width:80%;padding:11px 15px;border-radius:16px;line-height:1.45;background:#2a1c52;overflow-wrap:anywhere;white-space:pre-wrap;flex:none}
.msg.you{align-self:flex-end;background:#a78bfa;color:#1e103f}
.chips{flex-wrap:wrap}
button,input{min-height:44px;border-radius:22px;border:1px solid #553c94;background:#2a1c52;color:#f5f3ff;font:inherit;padding:0 14px}
button{cursor:pointer}button:hover{border-color:#a78bfa}
input{flex:1;min-width:0;padding:0 18px}
#send{background:#a78bfa;color:#1e103f;border:0;font-weight:700}
</style>
</head>
<body>
<header><h1 id="name">Friday</h1><div class="status"><span id="light" class="light"></span><span id="status">Loading</span></div></header>
<svg role="img" aria-label="Animated jellyfish" viewBox="0 0 200 190" class="jelly" style="filter:drop-shadow(0 0 18px #8b5cf6);align-self:center;flex:none">
<defs>
<radialGradient id="dome" cx="35%" cy="25%" r="80%">
<stop offset="0" stop-color="#f5edff" stop-opacity="1">
</stop>
<stop offset="0.3" stop-color="#c4a5ff" stop-opacity="0.97">
</stop>
<stop offset="0.7" stop-color="#8b5cf6" stop-opacity="0.95">
</stop>
<stop offset="1" stop-color="#3b1785" stop-opacity="1">
</stop>
</radialGradient>
<radialGradient id="inner" cx="50%" cy="50%" r="50%">
<stop offset="0" stop-color="#f0abfc" stop-opacity="0.9">
</stop>
<stop offset="1" stop-color="#f0abfc" stop-opacity="0">
</stop>
</radialGradient>
<radialGradient id="eye" cx="35%" cy="25%" r="80%">
<stop offset="0" stop-color="#5b4b8a" stop-opacity="1">
</stop>
<stop offset="1" stop-color="#0b0620" stop-opacity="1">
</stop>
</radialGradient>
<linearGradient id="tube" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#a78bfa">
</stop>
<stop offset="1" stop-color="#f0abfc" stop-opacity=".25">
</stop>
</linearGradient>
</defs>
<ellipse class="shadow" cx="100" cy="184" rx="46" ry="6" fill="#000" opacity=".35">
</ellipse>
<g class="float">
<g class="turn">
<g class="sway" style="animation-delay:-0.0s" opacity="0.45">
<path d="M72 100 q-14 20 0 40 t0 42" fill="none" stroke="url(#tube)" stroke-width="6" stroke-linecap="round" style="stroke:#8b5cf6">
</path>
<path d="M72 100 q-14 20 0 40 t0 42" fill="none" stroke="#e9d5ff" stroke-width="2.0" stroke-linecap="round" transform="translate(-1.5 0)" opacity=".7">
</path>
</g>
<g class="sway" style="animation-delay:-0.4s" opacity="0.45">
<path d="M93 100 q-14 20 0 40 t0 42" fill="none" stroke="url(#tube)" stroke-width="6" stroke-linecap="round" style="stroke:#8b5cf6">
</path>
<path d="M93 100 q-14 20 0 40 t0 42" fill="none" stroke="#e9d5ff" stroke-width="2.0" stroke-linecap="round" transform="translate(-1.5 0)" opacity=".7">
</path>
</g>
<g class="sway" style="animation-delay:-0.8s" opacity="0.45">
<path d="M112 100 q-14 20 0 40 t0 42" fill="none" stroke="url(#tube)" stroke-width="6" stroke-linecap="round" style="stroke:#8b5cf6">
</path>
<path d="M112 100 q-14 20 0 40 t0 42" fill="none" stroke="#e9d5ff" stroke-width="2.0" stroke-linecap="round" transform="translate(-1.5 0)" opacity=".7">
</path>
</g>
<g class="sway" style="animation-delay:-1.2s" opacity="0.45">
<path d="M131 100 q-14 20 0 40 t0 42" fill="none" stroke="url(#tube)" stroke-width="6" stroke-linecap="round" style="stroke:#8b5cf6">
</path>
<path d="M131 100 q-14 20 0 40 t0 42" fill="none" stroke="#e9d5ff" stroke-width="2.0" stroke-linecap="round" transform="translate(-1.5 0)" opacity=".7">
</path>
</g>
<ellipse cx="100" cy="103" rx="58" ry="11" fill="#2e1065">
</ellipse>
<g class="sway" style="animation-delay:-0.8s" opacity="1">
<path d="M60 100 q-14 20 0 40 t0 42" fill="none" stroke="url(#tube)" stroke-width="9" stroke-linecap="round" style="stroke:#8b5cf6">
</path>
<path d="M60 100 q-14 20 0 40 t0 42" fill="none" stroke="#e9d5ff" stroke-width="3.0" stroke-linecap="round" transform="translate(-1.5 0)" opacity=".7">
</path>
</g>
<g class="sway" style="animation-delay:-1.2s" opacity="1">
<path d="M83 100 q-14 20 0 40 t0 42" fill="none" stroke="url(#tube)" stroke-width="9" stroke-linecap="round" style="stroke:#8b5cf6">
</path>
<path d="M83 100 q-14 20 0 40 t0 42" fill="none" stroke="#e9d5ff" stroke-width="3.0" stroke-linecap="round" transform="translate(-1.5 0)" opacity=".7">
</path>
</g>
<g class="sway" style="animation-delay:-1.6s" opacity="1">
<path d="M106 100 q-14 20 0 40 t0 42" fill="none" stroke="url(#tube)" stroke-width="9" stroke-linecap="round" style="stroke:#8b5cf6">
</path>
<path d="M106 100 q-14 20 0 40 t0 42" fill="none" stroke="#e9d5ff" stroke-width="3.0" stroke-linecap="round" transform="translate(-1.5 0)" opacity=".7">
</path>
</g>
<g class="sway" style="animation-delay:-2.0s" opacity="1">
<path d="M138 100 q-14 20 0 40 t0 42" fill="none" stroke="url(#tube)" stroke-width="9" stroke-linecap="round" style="stroke:#8b5cf6">
</path>
<path d="M138 100 q-14 20 0 40 t0 42" fill="none" stroke="#e9d5ff" stroke-width="3.0" stroke-linecap="round" transform="translate(-1.5 0)" opacity=".7">
</path>
</g>
<path d="M38 102 C36 4 164 4 162 102 Q147 119 131 104 Q116 121 100 106 Q84 121 69 104 Q53 119 38 102Z" fill="url(#dome)">
</path>
<ellipse cx="100" cy="66" rx="40" ry="30" fill="url(#inner)">
</ellipse>
<path d="M150 62 Q162 84 157 102" fill="none" stroke="#f0abfc" stroke-width="4" stroke-linecap="round" opacity=".8">
</path>
<ellipse cx="72" cy="47" rx="17" ry="9" transform="rotate(-35 72 47)" fill="#fff" opacity=".75">
</ellipse>
<circle cx="93" cy="35" r="3.5" fill="#fff" opacity=".8">
</circle>
<g class="blink">
<ellipse cx="78" cy="76" rx="10" ry="12" fill="url(#eye)">
</ellipse>
<circle cx="81" cy="71" r="3.8" fill="#fff">
</circle>
<circle cx="75" cy="82" r="1.8" fill="#fff">
</circle>
</g>
<g class="blink">
<ellipse cx="122" cy="76" rx="10" ry="12" fill="url(#eye)">
</ellipse>
<circle cx="125" cy="71" r="3.8" fill="#fff">
</circle>
<circle cx="119" cy="82" r="1.8" fill="#fff">
</circle>
</g>
<path d="M89 90 Q100 101 111 90" fill="none" stroke="#1e103f" stroke-width="4" stroke-linecap="round">
</path>
</g>
</g>
</svg>
<div id="chat" aria-live="polite"></div>
<div class="chips">
<button data-say="what time is it">Time</button>
<button data-say="open youtube">YouTube</button>
<button data-say="open downloads folder">Downloads</button>
<button id="reminder">Reminder</button>
<button data-say="weather">Weather</button>
<button data-say="news">News</button>
<button data-say="start work">Start work</button>
</div>
<div class="row">
<button id="mic">Mic on</button>
<input id="box" placeholder="Type a command" aria-label="Command">
<button id="send">Send</button>
<button id="stop">Stop</button>
</div>
<script>
const $ = id => document.getElementById(id);
const colors = {Loading:"#9ca3af", Waiting:"#60a5fa", Listening:"#8b5cf6",
  Thinking:"#fbbf24", Speaking:"#f0abfc", Error:"#f87171", "Mic off":"#6b7280"};

function setStatus(status, label) {
  $("status").textContent = label;
  const color = colors[status] || "#9ca3af";
  $("light").style.background = color;
  $("light").style.boxShadow = "0 0 10px 2px " + color;
}
function addMessage(who, text) {
  const bubble = document.createElement("div");
  bubble.className = who === "You" ? "msg you" : "msg";
  bubble.textContent = text;   // textContent never runs text as HTML
  $("chat").appendChild(bubble);
  $("chat").scrollTop = $("chat").scrollHeight;
}
function send(text) {
  if (text.trim()) window.pywebview.api.send(text.trim());
}
function sendBox() { send($("box").value); $("box").value = ""; }

// pywebviewready fires when the Python functions can be called.
window.addEventListener("pywebviewready", () => {
  $("send").onclick = sendBox;
  $("stop").onclick = () => window.pywebview.api.stop_speaking();
  $("box").onkeydown = e => { if (e.key === "Enter") sendBox(); };
  document.querySelectorAll("[data-say]").forEach(b => b.onclick = () => send(b.dataset.say));
  $("reminder").onclick = () => { $("box").value = "remind me in 5 minutes to "; $("box").focus(); };
  $("mic").onclick = async () => {
    $("mic").textContent = await window.pywebview.api.toggle_mic() ? "Mic on" : "Mic off";
  };
  // Ask Python for news every 150 ms.
  async function poll() {
    for (const item of await window.pywebview.api.poll()) {
      if (item[0] === "status") setStatus(item[1], item[2]);
      else if (item[0] === "mic") $("mic").textContent = item[1] ? "Mic on" : "Mic off";
      else addMessage(item[1], item[2]);
    }
    setTimeout(poll, 150);
  }
  poll();
});
</script>
</body>
</html>"""


def run(title):
    webview.create_window(title, html=PAGE, js_api=Api(), width=420, height=720,
                          min_size=(360, 560), background_color="#170f2e")
    webview.start()  # returns when the window is closed
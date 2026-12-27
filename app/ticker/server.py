import json
import mimetypes
import threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse


class TickerServer:
    """Local HTTP server serving a transparent, browser-based news ticker."""

    def __init__(self, host="127.0.0.1", port=8765):
        self.host = host
        self.port = port
        self.state = {
            "headlines": ["Welcome to REDBOX studio"],
            "speed": 120, "direction": "rtl", "logo": None,
            "background": "#171a20", "accent": "#e32636",
            "text_color": "#ffffff", "height": 76,
            "label_text": "LATEST NEWS", "font_family": "Arial",
            "font_size": 30, "bold": True,
            "logo_separator": False, "separator_logo_size": 34,
            "logo_position": "left",
        }
        self.httpd = None
        self.thread = None

    def start(self):
        if self.httpd:
            return
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def _send(self, status, content, content_type):
                data = content.encode("utf-8") if isinstance(content, str) else content
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                path = urlparse(self.path).path
                if path == "/":
                    self.send_response(302)
                    self.send_header("Location", "/overlay")
                    self.end_headers()
                elif path == "/overlay":
                    self._send(200, OVERLAY_HTML, "text/html; charset=utf-8")
                elif path == "/state":
                    self._send(200, json.dumps(owner.state, ensure_ascii=False), "application/json; charset=utf-8")
                elif path == "/logo":
                    logo = owner.state.get("logo")
                    if not logo or not Path(logo).is_file():
                        self.send_error(404)
                        return
                    file_path = Path(logo)
                    self._send(200, file_path.read_bytes(), mimetypes.guess_type(str(file_path))[0] or "application/octet-stream")
                else:
                    self.send_error(404)

            def do_POST(self):
                if urlparse(self.path).path != "/state":
                    self.send_error(404)
                    return
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    payload = json.loads(self.rfile.read(length).decode("utf-8"))
                    if isinstance(payload, dict):
                        owner.state.update(payload)
                    self._send(200, '{"ok":true}', "application/json")
                except Exception as exc:
                    self._send(400, json.dumps({"error": str(exc)}), "application/json")

            def log_message(self, *_args):
                pass

        self.httpd = ThreadingHTTPServer((self.host, self.port), Handler)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    @property
    def url(self):
        return f"http://{self.host}:{self.port}/overlay"

    def update(self, **values):
        self.state.update(values)

    def stop(self):
        if self.httpd:
            self.httpd.shutdown()
            self.httpd.server_close()
            self.httpd = None


OVERLAY_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
*{box-sizing:border-box}
html,body{margin:0;width:100%;height:100%;overflow:hidden;background:transparent}
body{font-family:Arial,"Segoe UI",sans-serif}
#bar{position:absolute;left:0;right:0;bottom:0;height:76px;background:#171a20;color:#fff;display:flex;align-items:stretch;overflow:hidden;border-top:3px solid #e32636}
#logoBox{display:none;flex:0 0 auto;min-width:110px;max-width:220px;padding:7px 16px;align-items:center;justify-content:center;background:rgba(0,0,0,.16);z-index:2}
#logo{max-width:100%;max-height:100%;object-fit:contain}
#label{flex:0 0 auto;display:flex;align-items:center;padding:0 22px;background:#e32636;color:#fff;font-weight:800;letter-spacing:.5px;z-index:2;white-space:nowrap}
#viewport{position:relative;flex:1;overflow:hidden;display:flex;align-items:center}
#track{position:absolute;white-space:nowrap;display:inline-flex;align-items:center;gap:48px;will-change:transform}
.item{unicode-bidi:plaintext}.dot{color:#ff5965;padding:0 5px}
.logo-separator{width:var(--separator-size,34px);height:var(--separator-size,34px);object-fit:contain;flex:0 0 auto;margin:0 8px}
@keyframes toLeft{from{transform:translateX(100vw)}to{transform:translateX(-100%)}}
@keyframes toRight{from{transform:translateX(-100%)}to{transform:translateX(100vw)}}
</style>
</head>
<body>
<div id="bar"><div id="logoBox"><img id="logo"></div><div id="label">LATEST NEWS</div><div id="viewport"><div id="track"></div></div></div>
<script>
let lastSignature="";
function render(s){
 const bar=document.getElementById('bar'),track=document.getElementById('track');
 const logoBox=document.getElementById('logoBox'),logo=document.getElementById('logo');
 const label=document.getElementById('label');
 bar.style.height=(s.height||76)+'px';
 bar.style.background=s.background||'#171a20';
 bar.style.color=s.text_color||'#fff';
 bar.style.borderTopColor=s.accent||'#e32636';
 label.style.background=s.accent||'#e32636';
 label.style.color=s.text_color||'#fff';
 label.textContent=s.label_text||'';
 label.style.display=s.label_text?'flex':'none';
 label.style.fontFamily=s.font_family||'Arial';
 label.style.fontSize=Math.max(12,Math.round((s.font_size||30)*.62))+'px';
 if(s.logo){logoBox.style.display='flex';const wanted='/logo?v='+encodeURIComponent(s.logo);if(logo.dataset.path!==wanted){logo.src=wanted;logo.dataset.path=wanted}}
 else{logoBox.style.display='none';logo.removeAttribute('src');logo.dataset.path=''}
 // The channel logo is a standalone element; its edge position is independent of headline separators.
 if((s.logo_position||'left')==='right')bar.appendChild(logoBox);else bar.insertBefore(logoBox,bar.firstChild);
 const headlines=(s.headlines||[]).filter(Boolean);
 const signature=JSON.stringify([headlines,s.speed,s.direction,s.accent,s.text_color,s.font_family,s.font_size,s.bold,s.logo,s.logo_separator,s.separator_logo_size,s.logo_position]);
 if(signature===lastSignature)return;lastSignature=signature;
 track.innerHTML='';
 const source=headlines.length?headlines:['Add headlines in REDBOX studio'];
 const appendSeparator=()=>{
   if(s.logo_separator && s.logo){
     const sep=document.createElement('img');sep.className='logo-separator';
     sep.alt='';sep.src='/logo?v='+encodeURIComponent(s.logo);
     sep.style.setProperty('--separator-size',Math.max(12,Number(s.separator_logo_size)||34)+'px');
     track.appendChild(sep);
   }else{
     const sep=document.createElement('span');sep.className='dot';sep.textContent='◆';track.appendChild(sep);
   }
 };
 for(let repeat=0;repeat<4;repeat++)source.forEach((t,index)=>{
   const span=document.createElement('span');span.className='item';span.textContent=t;span.dir='auto';track.appendChild(span);
   appendSeparator();
 });
 track.style.fontFamily=s.font_family||'Arial';
 track.style.fontSize=(s.font_size||30)+'px';
 track.style.fontWeight=s.bold?'700':'400';
 track.style.color=s.text_color||'#fff';
 track.style.animation='none';void track.offsetWidth;
 const speed=Math.max(20,Number(s.speed)||120);
 track.style.animation=(s.direction==='ltr'?'toRight':'toLeft')+' '+Math.max(8,track.scrollWidth/speed)+'s linear infinite';
}
async function refresh(){try{const r=await fetch('/state',{cache:'no-store'});render(await r.json())}catch(e){}}
refresh();setInterval(refresh,500);
</script>
</body></html>"""

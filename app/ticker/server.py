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
            "logo_position": "top-right", "logo_x": 24, "logo_y": 24,
            "logo_width": 180, "logo_height": 110, "separator_image": None,
            "status_value": "LIVE", "status_text": "LIVE", "status_mode": "text",
            "status_image": None, "status_image_height": 54,
            "lower_third_enabled": False, "lower_third_name": "",
            "lower_third_title": "", "lower_third_kicker": "",
            "lower_third_portrait": None, "lower_third_position": "bottom-left",
            "lower_third_template": "guest", "lower_third_animation": "slide",
            "lower_third_text_direction": "auto", "number_style": "latn",
            "separator_text": "◆", "breaking_news_active": False,
            "breaking_news_text": "", "breaking_sound": None,
            "breaking_sound_enabled": True,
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
                elif path in ("/logo", "/separator-image", "/status-image", "/lower-third-image", "/breaking-audio"):
                    key = {"/logo": "logo", "/separator-image": "separator_image", "/status-image": "status_image",
                           "/lower-third-image": "lower_third_portrait",
                           "/breaking-audio": "breaking_sound"}[path]
                    image_path = owner.state.get(key)
                    if not image_path or not Path(image_path).is_file():
                        self.send_error(404)
                        return
                    file_path = Path(image_path)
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
body{font-family:Arial,"Segoe UI",sans-serif;unicode-bidi:plaintext}
#bar,#label,#status,#track,#breakingNews,#lowerThird{font-family:var(--broadcast-font,Arial,"Segoe UI",sans-serif)}
#bar{position:absolute;left:0;right:0;bottom:0;height:76px;background:#171a20;color:#fff;display:flex;align-items:stretch;overflow:hidden;border-top:3px solid #e32636}
#cornerLogo{display:none;position:absolute;z-index:20;width:180px;height:110px;align-items:center;justify-content:center;padding:8px;pointer-events:none}
#cornerLogo img{width:100%;height:100%;object-fit:contain}
#status{display:none;flex:0 0 auto;align-items:center;justify-content:center;padding:0 18px;background:#c51f2b;color:#fff;font-weight:900;letter-spacing:1px;z-index:2;white-space:nowrap}
#status img{display:block;max-width:220px;object-fit:contain}
#lowerThird{position:absolute;z-index:15;bottom:112px;left:48px;min-width:420px;max-width:min(820px,82vw);min-height:94px;padding:14px 24px 16px 22px;background:rgba(12,27,43,.94);border-left:7px solid #e32636;color:#fff;opacity:0;transform:translateY(18px);transition:opacity .28s ease,transform .28s ease;pointer-events:none;box-shadow:0 5px 22px rgba(0,0,0,.28);display:flex;align-items:center;gap:16px}
#lowerThird.visible{opacity:1;transform:translateY(0)}
#lowerThird.bottom-right{left:auto;right:48px;border-left:0;border-right:7px solid #e32636;text-align:right;flex-direction:row-reverse}
/* Distinct broadcast-ready lower-third layouts. */
#lowerThird.template-reporter{background:linear-gradient(105deg,rgba(8,31,48,.97),rgba(12,62,78,.94));border-radius:0 10px 10px 0;min-width:500px}
#lowerThird.template-reporter #lowerThirdName{letter-spacing:.4px;text-transform:uppercase}
#lowerThird.template-reporter #lowerThirdKicker{color:#66d9df;font-weight:800;text-transform:uppercase}
#lowerThird.template-presenter{background:rgba(20,23,29,.96);border-left-width:12px;min-width:460px;box-shadow:0 8px 30px rgba(0,0,0,.42)}
#lowerThird.template-presenter #lowerThirdName{font-size:34px}
#lowerThird.template-presenter #lowerThirdTitle{color:#fff;opacity:.82}
#lowerThird.template-analyst{background:rgba(245,247,250,.96);color:#18212c;border-left-width:5px;min-width:360px;min-height:78px;padding:10px 18px}
#lowerThird.template-analyst #lowerThirdName{font-size:25px;color:#18212c}
#lowerThird.template-analyst #lowerThirdTitle{font-size:16px;color:#465466}
#lowerThird.template-analyst #lowerThirdKicker{color:#a52b35}
#lowerThird.animation-fade{transform:none;transition:opacity .35s ease}
#lowerThird.animation-rise{transform:translateY(34px);transition:opacity .2s ease,transform .2s cubic-bezier(.2,.8,.2,1)}
#lowerThird.animation-rise.visible{transform:translateY(0)}
#lowerThirdPortrait{display:none;width:76px;height:76px;object-fit:cover;border-radius:50%;border:2px solid rgba(255,255,255,.8);flex:0 0 auto}
#lowerThirdCopy{min-width:0}
#lowerThirdName{font-size:30px;font-weight:800;line-height:1.2}
#lowerThirdTitle{font-size:19px;margin-top:5px;color:#d5e2ee;line-height:1.25}
#lowerThirdKicker{font-size:14px;margin-top:5px;color:#ffbdc2;line-height:1.2;letter-spacing:.3px}

#breakingNews{display:none;position:absolute;left:0;right:0;bottom:0;min-height:112px;z-index:30;background:linear-gradient(100deg,#9d101b,#e32636 55%,#a9101b);border-top:5px solid #fff;box-shadow:0 -8px 28px rgba(0,0,0,.32);align-items:center;gap:28px;padding:18px 4vw;color:#fff;font-size:clamp(26px,3vw,48px);font-weight:900;text-shadow:0 2px 3px rgba(0,0,0,.25)}
#breakingNews.active{display:flex;animation:breakingIn .22s ease-out}
.breaking-tag{background:#fff;color:#c31828;padding:10px 18px;font-size:.62em;white-space:nowrap;letter-spacing:.5px}
#breakingText{unicode-bidi:plaintext;direction:auto}
@keyframes breakingIn{from{transform:translateY(18px);opacity:.4}to{transform:translateY(0);opacity:1}}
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
<div id="cornerLogo"><img id="cornerLogoImage"></div>
<div id="lowerThird"><img id="lowerThirdPortrait" alt=""><div id="lowerThirdCopy"><div id="lowerThirdName"></div><div id="lowerThirdTitle"></div><div id="lowerThirdKicker"></div></div></div>
<div id="breakingNews" aria-live="assertive"><span class="breaking-tag">BREAKING NEWS</span><span id="breakingText"></span></div>
<audio id="breakingAudio" preload="auto"></audio>
<div id="bar"><div id="label">LATEST NEWS</div><div id="status"></div><div id="viewport"><div id="track"></div></div></div>
<script>
let lastSignature="";
function formatDigits(value,style){
 const text=String(value??'');
 if(style==='arab')return text.replace(/[0-9]/g,d=>'٠١٢٣٤٥٦٧٨٩'[Number(d)]);
 if(style==='arabext')return text.replace(/[0-9]/g,d=>'۰۱۲۳۴۵۶۷۸۹'[Number(d)]);
 return text;
}
let wasBreaking=false;
function render(s){
 const bar=document.getElementById('bar'),track=document.getElementById('track');
 const breaking=document.getElementById('breakingNews');
 const breakingText=document.getElementById('breakingText');
 const audio=document.getElementById('breakingAudio');
 const isBreaking=!!s.breaking_news_active && !!s.breaking_news_text;
 breakingText.textContent=formatDigits(s.breaking_news_text||'',s.number_style);
 breaking.classList.toggle('active',isBreaking);
 bar.style.display=isBreaking?'none':'flex';
 const soundUrl=s.breaking_sound?'/breaking-audio?v='+encodeURIComponent(s.breaking_sound):'';
 if(isBreaking && !wasBreaking && s.breaking_sound_enabled && soundUrl){
   if(audio.dataset.path!==soundUrl){audio.src=soundUrl;audio.dataset.path=soundUrl}
   audio.currentTime=0;audio.play().catch(()=>{});
 }
 if(!isBreaking && wasBreaking){audio.pause();audio.currentTime=0}
 wasBreaking=isBreaking;
 const cornerLogo=document.getElementById('cornerLogo'),cornerLogoImage=document.getElementById('cornerLogoImage');
 const label=document.getElementById('label'),status=document.getElementById('status');
 const lower=document.getElementById('lowerThird');
 const lowerName=document.getElementById('lowerThirdName');
 const lowerTitle=document.getElementById('lowerThirdTitle');
 const lowerKicker=document.getElementById('lowerThirdKicker');
 const lowerPortrait=document.getElementById('lowerThirdPortrait');
 const textDirection=s.lower_third_text_direction||'auto';
 [lowerName,lowerTitle,lowerKicker].forEach(el=>{el.dir=textDirection;el.style.unicodeBidi='plaintext';el.style.textAlign=textDirection==='rtl'?'right':(textDirection==='ltr'?'left':'start')});
 lowerName.textContent=formatDigits(s.lower_third_name||'',s.number_style);
 lowerTitle.textContent=formatDigits(s.lower_third_title||'',s.number_style);
 lowerKicker.textContent=formatDigits(s.lower_third_kicker||'',s.number_style);
 lowerTitle.style.display=s.lower_third_title?'block':'none';
 lowerKicker.style.display=s.lower_third_kicker?'block':'none';
 if(s.lower_third_portrait){
   const portraitUrl='/lower-third-image?v='+encodeURIComponent(s.lower_third_portrait);
   if(lowerPortrait.dataset.path!==portraitUrl){lowerPortrait.src=portraitUrl;lowerPortrait.dataset.path=portraitUrl}
   lowerPortrait.style.display='block';
 }else{lowerPortrait.style.display='none';lowerPortrait.removeAttribute('src');lowerPortrait.dataset.path=''}
 lower.style.display='flex';
 lower.classList.toggle('visible',!!(s.lower_third_enabled && s.lower_third_name));
 lower.classList.toggle('bottom-right',s.lower_third_position==='bottom-right');
 ['guest','reporter','presenter','analyst'].forEach(v=>lower.classList.toggle('template-'+v,(s.lower_third_template||'guest')===v));
 ['slide','fade','rise'].forEach(v=>lower.classList.toggle('animation-'+v,(s.lower_third_animation||'slide')===v));
 lower.style.borderColor=s.accent||'#e32636';

 const family=(s.font_family||'Arial').replace(/[;{}]/g,'');
 document.documentElement.style.setProperty('--broadcast-font','"'+family+'",Arial,"Segoe UI",sans-serif');
 bar.style.fontFamily='"'+family+'",Arial,"Segoe UI",sans-serif';
 breaking.style.fontFamily='"'+family+'",Arial,"Segoe UI",sans-serif';
 lower.style.fontFamily='"'+family+'",Arial,"Segoe UI",sans-serif';
 bar.style.height=(s.height||76)+'px';
 bar.style.background=s.background||'#171a20';
 bar.style.color=s.text_color||'#fff';
 bar.style.borderTopColor=s.accent||'#e32636';
 label.style.background=s.accent||'#e32636';
 label.style.color=s.text_color||'#fff';
 label.textContent=formatDigits(s.label_text||'',s.number_style);
 label.dir='auto';label.style.unicodeBidi='plaintext';
 label.style.display=s.label_text?'flex':'none';
 label.style.fontFamily=s.font_family||'Arial';
 label.style.fontSize=Math.max(12,Math.round((s.font_size||30)*.62))+'px';
 // Channel logo is positioned independently over the full 16:9 canvas.
 if(s.logo){
   cornerLogo.style.display='flex';
   const positions={'top-left':{top:'24px',left:'24px',right:'auto',bottom:'auto'},
     'top-right':{top:'24px',right:'24px',left:'auto',bottom:'auto'},
     'bottom-left':{bottom:'100px',left:'24px',top:'auto',right:'auto'},
     'bottom-right':{bottom:'100px',right:'24px',top:'auto',left:'auto'}};
   cornerLogo.style.top=(Number(s.logo_y)||0)+'px';
   cornerLogo.style.left=(Number(s.logo_x)||0)+'px';
   cornerLogo.style.right='auto';cornerLogo.style.bottom='auto';
   cornerLogo.style.width=Math.max(1,Number(s.logo_width)||180)+'px';
   cornerLogo.style.height=Math.max(1,Number(s.logo_height)||110)+'px';
   const logoUrl='/logo?v='+encodeURIComponent(s.logo);
   if(cornerLogoImage.dataset.path!==logoUrl){cornerLogoImage.src=logoUrl;cornerLogoImage.dataset.path=logoUrl}
 }else{cornerLogo.style.display='none';cornerLogoImage.removeAttribute('src');cornerLogoImage.dataset.path=''}
 // Program status can be rendered as a text badge or an imported graphic.
 status.style.display=(s.status_mode==='image' && s.status_image) || s.status_mode!=='image' ? 'flex':'none';
 status.style.fontFamily=s.font_family||'Arial';
 status.style.fontSize=Math.max(14,Math.round((s.font_size||30)*.65))+'px';
 status.style.height='100%';
 if(s.status_mode==='image' && s.status_image){
   const imageUrl='/status-image?v='+encodeURIComponent(s.status_image);
   if(status.dataset.path!==imageUrl){status.innerHTML='';const img=document.createElement('img');img.src=imageUrl;status.appendChild(img);status.dataset.path=imageUrl}
   const statusImage=status.querySelector('img');if(statusImage)statusImage.style.height=Math.max(20,Number(s.status_image_height)||54)+'px';
 }else{
   status.dataset.path='';
   status.textContent=formatDigits(s.status_text||s.status_value||'LIVE',s.number_style);
   status.dir='auto';status.style.unicodeBidi='plaintext';
   status.style.padding='0 18px';
 }
 const headlines=(s.headlines||[]).filter(Boolean);
 const signature=JSON.stringify([headlines,s.speed,s.direction,s.accent,s.text_color,s.font_family,s.font_size,s.bold,s.logo,s.logo_x,s.logo_y,s.logo_width,s.logo_height,s.separator_image,s.logo_separator,s.separator_logo_size,s.separator_text,s.number_style]);
 if(signature===lastSignature)return;lastSignature=signature;
 track.innerHTML='';
 const source=headlines.length?headlines:['Add headlines in REDBOX studio'];
 const appendSeparator=()=>{
   if(s.logo_separator && s.separator_image){
     const sep=document.createElement('img');sep.className='logo-separator';
     sep.alt='';sep.src='/separator-image?v='+encodeURIComponent(s.separator_image);
     sep.style.setProperty('--separator-size',Math.max(12,Number(s.separator_logo_size)||34)+'px');
     track.appendChild(sep);
   }else{
     const sep=document.createElement('span');sep.className='dot';sep.textContent=s.separator_text||'◆';track.appendChild(sep);
   }
 };
 for(let repeat=0;repeat<4;repeat++)source.forEach((t,index)=>{
   const span=document.createElement('span');span.className='item';span.textContent=formatDigits(t,s.number_style);span.dir='auto';span.style.unicodeBidi='plaintext';track.appendChild(span);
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

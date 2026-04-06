from flask import Flask, request, jsonify, send_file, render_template_string
import yt_dlp
import os
import uuid
import threading
import time
import ssl

# Fix SSL global
ssl._create_default_https_context = ssl._create_unverified_context

app = Flask(__name__)

DOWNLOAD_DIR = "/tmp/downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

jobs = {}

def cleanup_file(filepath, delay=300):
    def _delete():
        time.sleep(delay)
        if os.path.exists(filepath):
            os.remove(filepath)
    threading.Thread(target=_delete, daemon=True).start()

def download_tiktok(url, job_id):
    output_path = os.path.join(DOWNLOAD_DIR, f"{job_id}.mp4")
    ydl_opts = {
        'outtmpl': output_path,
        'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
        'merge_output_format': 'mp4',
        'quiet': True,
        'no_warnings': True,
        'nocheckcertificate': True,
        'no_check_certificate': True,
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1',
            'Referer': 'https://www.tiktok.com/',
        },
    }
    try:
        jobs[job_id]['status'] = 'downloading'
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            title = info.get('title', 'tiktok_video')
            jobs[job_id]['status'] = 'done'
            jobs[job_id]['file'] = output_path
            jobs[job_id]['title'] = title
            cleanup_file(output_path)
    except Exception as e:
        jobs[job_id]['status'] = 'error'
        jobs[job_id]['error'] = str(e)

HTML = """
<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>TikTok to MP4</title>
<link href="https://fonts.googleapis.com/css2?family=Syne:wght@400;700;800&family=Space+Mono:wght@400;700&display=swap" rel="stylesheet">
<style>
  :root {
    --bg: #0a0a0f; --surface: #13131a; --border: #1e1e2e;
    --accent: #ff2d55; --accent2: #00f2ea; --text: #f0f0f5; --muted: #666680;
  }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    background: var(--bg); color: var(--text);
    font-family: 'Space Mono', monospace;
    min-height: 100vh; display: flex; flex-direction: column;
    align-items: center; justify-content: center; padding: 2rem;
  }
  body::before {
    content: ''; position: fixed; inset: 0;
    background-image: linear-gradient(var(--border) 1px, transparent 1px),
      linear-gradient(90deg, var(--border) 1px, transparent 1px);
    background-size: 40px 40px; opacity: 0.4; pointer-events: none; z-index: 0;
  }
  .container { position: relative; z-index: 1; width: 100%; max-width: 620px; }
  .logo-area { text-align: center; margin-bottom: 3rem; }
  .logo-icon {
    font-size: 3.5rem; display: block; margin-bottom: 0.5rem;
    filter: drop-shadow(0 0 20px rgba(255,45,85,0.6));
    animation: bounce 2s ease-in-out infinite;
  }
  @keyframes bounce { 0%,100%{transform:translateY(0)} 50%{transform:translateY(-8px)} }
  h1 { font-family:'Syne',sans-serif; font-size:2.8rem; font-weight:800; letter-spacing:-2px; }
  h1 .red{color:var(--accent)} h1 .teal{color:var(--accent2)}
  .subtitle { color:var(--muted); font-size:0.75rem; letter-spacing:3px; text-transform:uppercase; margin-top:0.5rem; }
  .card {
    background:var(--surface); border:1px solid var(--border);
    border-radius:16px; padding:2rem; position:relative; overflow:hidden;
  }
  .card::before {
    content:''; position:absolute; top:0;left:0;right:0; height:2px;
    background:linear-gradient(90deg,var(--accent),var(--accent2));
  }
  label { display:block; font-size:0.7rem; letter-spacing:2px; text-transform:uppercase; color:var(--muted); margin-bottom:0.6rem; }
  .input-row { display:flex; gap:0.75rem; }
  input[type="text"] {
    flex:1; background:var(--bg); border:1px solid var(--border);
    border-radius:10px; padding:0.85rem 1rem; color:var(--text);
    font-family:'Space Mono',monospace; font-size:0.85rem; outline:none;
    transition:border-color 0.2s,box-shadow 0.2s;
  }
  input[type="text"]:focus { border-color:var(--accent); box-shadow:0 0 0 3px rgba(255,45,85,0.15); }
  input::placeholder{color:var(--muted)}
  button {
    background:var(--accent); color:white; border:none; border-radius:10px;
    padding:0.85rem 1.4rem; font-family:'Syne',sans-serif; font-weight:700;
    font-size:0.9rem; cursor:pointer; transition:transform 0.15s,box-shadow 0.15s; white-space:nowrap;
  }
  button:hover{transform:translateY(-2px);box-shadow:0 8px 25px rgba(255,45,85,0.4)}
  button:disabled{opacity:0.5;cursor:not-allowed;transform:none;box-shadow:none}
  .status-box {
    margin-top:1.5rem; padding:1rem 1.2rem; border-radius:10px;
    font-size:0.82rem; display:none; align-items:center; gap:0.8rem;
  }
  .status-box.show{display:flex}
  .status-box.loading{background:rgba(0,242,234,0.08);border:1px solid rgba(0,242,234,0.2);color:var(--accent2)}
  .status-box.success{background:rgba(0,200,100,0.08);border:1px solid rgba(0,200,100,0.2);color:#00c864}
  .status-box.error{background:rgba(255,45,85,0.08);border:1px solid rgba(255,45,85,0.2);color:var(--accent)}
  .spinner{width:18px;height:18px;border:2px solid rgba(0,242,234,0.3);border-top-color:var(--accent2);border-radius:50%;animation:spin 0.8s linear infinite;flex-shrink:0}
  @keyframes spin{to{transform:rotate(360deg)}}
  .download-btn {
    display:none; margin-top:1rem; width:100%;
    background:linear-gradient(135deg,#00c864,#00f2ea); color:#0a0a0f;
    font-size:1rem; padding:1rem; border-radius:10px; text-align:center;
    text-decoration:none; font-family:'Syne',sans-serif; font-weight:800;
    letter-spacing:1px; transition:transform 0.15s,box-shadow 0.15s;
  }
  .download-btn.show{display:block}
  .download-btn:hover{transform:translateY(-2px);box-shadow:0 8px 25px rgba(0,200,100,0.35)}
  .hint{text-align:center;color:var(--muted);font-size:0.7rem;margin-top:1.5rem;letter-spacing:1px}
</style>
</head>
<body>
<div class="container">
  <div class="logo-area">
    <span class="logo-icon">&#127925;</span>
    <h1><span class="red">Tik</span><span class="teal">Tok</span> &rarr; MP4</h1>
    <p class="subtitle">Descargador de videos &middot; Docker</p>
  </div>
  <div class="card">
    <label>URL del video de TikTok</label>
    <div class="input-row">
      <input type="text" id="urlInput" placeholder="https://www.tiktok.com/@usuario/video/..." />
      <button id="downloadBtn" onclick="startDownload()">&#11015; Descargar</button>
    </div>
    <div class="status-box loading" id="statusLoading">
      <div class="spinner"></div>
      <span id="statusText">Procesando...</span>
    </div>
    <div class="status-box success" id="statusSuccess">
      &#9989; <span id="successText">Video listo</span>
    </div>
    <div class="status-box error" id="statusError">
      &#10060; <span id="errorText">Error</span>
    </div>
    <a class="download-btn" id="dlLink" href="#">&#11015; DESCARGAR MP4</a>
  </div>
  <p class="hint">Pega el link del TikTok &middot; Archivo se elimina en 5 min &middot; Solo uso educativo</p>
</div>
<script>
function setStatus(type){
  ['Loading','Success','Error'].forEach(t=>document.getElementById('status'+t).classList.remove('show'));
  if(type) document.getElementById('status'+type).classList.add('show');
}
async function startDownload(){
  const url=document.getElementById('urlInput').value.trim();
  if(!url){alert('Pega un link de TikTok');return;}
  document.getElementById('downloadBtn').disabled=true;
  document.getElementById('dlLink').classList.remove('show');
  setStatus('Loading');
  document.getElementById('statusText').textContent='Enviando solicitud...';
  try{
    const res=await fetch('/download',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url})});
    const data=await res.json();
    if(!res.ok) throw new Error(data.error||'Error del servidor');
    pollStatus(data.job_id);
  }catch(e){
    setStatus('Error');document.getElementById('errorText').textContent=e.message;
    document.getElementById('downloadBtn').disabled=false;
  }
}
function pollStatus(jobId){
  document.getElementById('statusText').textContent='Descargando video de TikTok...';
  const polling=setInterval(async()=>{
    try{
      const res=await fetch('/status/'+jobId);
      const data=await res.json();
      if(data.status==='done'){
        clearInterval(polling);setStatus('Success');
        document.getElementById('successText').textContent='"'+(data.title||'Video')+'" listo!';
        const link=document.getElementById('dlLink');
        link.href='/file/'+jobId;link.download=(data.title||'tiktok')+'.mp4';
        link.classList.add('show');document.getElementById('downloadBtn').disabled=false;
      }else if(data.status==='error'){
        clearInterval(polling);setStatus('Error');
        document.getElementById('errorText').textContent=data.error||'Error desconocido';
        document.getElementById('downloadBtn').disabled=false;
      }
    }catch(e){clearInterval(polling);setStatus('Error');document.getElementById('downloadBtn').disabled=false;}
  },2000);
}
</script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML)

@app.route('/download', methods=['POST'])
def download():
    data = request.get_json()
    url = data.get('url', '').strip()
    if not url:
        return jsonify({'error': 'URL requerida'}), 400
    if 'tiktok.com' not in url and 'vm.tiktok.com' not in url:
        return jsonify({'error': 'Solo se aceptan URLs de TikTok'}), 400
    job_id = str(uuid.uuid4())
    jobs[job_id] = {'status': 'queued', 'file': None, 'title': None, 'error': None}
    threading.Thread(target=download_tiktok, args=(url, job_id), daemon=True).start()
    return jsonify({'job_id': job_id})

@app.route('/status/<job_id>')
def status(job_id):
    job = jobs.get(job_id)
    if not job:
        return jsonify({'error': 'Job no encontrado'}), 404
    return jsonify(job)

@app.route('/file/<job_id>')
def get_file(job_id):
    job = jobs.get(job_id)
    if not job or job['status'] != 'done':
        return jsonify({'error': 'Archivo no disponible'}), 404
    filepath = job['file']
    if not os.path.exists(filepath):
        return jsonify({'error': 'Archivo eliminado'}), 404
    title = job.get('title', 'tiktok_video')
    safe_title = "".join(c for c in title if c.isalnum() or c in (' ','-','_')).strip()
    return send_file(filepath, as_attachment=True,
                     download_name=f"{safe_title}.mp4", mimetype='video/mp4')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)

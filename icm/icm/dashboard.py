from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from .core import ICM


def create_app(icm: ICM | None = None) -> FastAPI:
    manager = icm or ICM()
    app = FastAPI(title="ICM Dashboard", version="0.1.0")

    class MemoryIn(BaseModel):
        content: str = Field(min_length=1, max_length=20000)
        category: str = "general"
        importance: float = Field(default=0.5, ge=0, le=1)

    @app.get("/", response_class=HTMLResponse)
    def home():
        return HTML

    @app.get("/api/stats")
    def stats():
        return manager.stats()

    @app.get("/api/memories")
    def memories():
        return [
            {
                "id": m.id, "content": m.content, "category": m.category,
                "importance": m.importance, "created_at": m.created_at
            }
            for m in manager.memory.search("", limit=100)
        ]

    @app.post("/api/memories")
    def add_memory(payload: MemoryIn):
        memory_id = manager.add_memory(
            payload.content, payload.category, payload.importance
        )
        return {"id": memory_id, "status": "created"}

    @app.delete("/api/memories/{memory_id}")
    def delete_memory(memory_id: int):
        if not manager.store.delete_memory(memory_id):
            raise HTTPException(status_code=404, detail="Memory not found")
        return {"status": "deleted"}

    @app.get("/api/search")
    def search(q: str, limit: int = 8):
        return [
            {"id": m.id, "content": m.content, "category": m.category,
             "score": m.score, "importance": m.importance}
            for m in manager.search_memory(q, limit=limit)
        ]

    return app


HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ICM Dashboard</title>
<style>
:root{color-scheme:dark;--bg:#0b1020;--panel:#141c2f;--line:#27334c;--muted:#9aa8c0;--text:#eef3ff;--accent:#79a8ff}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px system-ui}
main{max-width:1100px;margin:40px auto;padding:0 20px}.top{display:flex;justify-content:space-between;align-items:center;gap:20px}
h1{margin:0;font-size:30px}p{color:var(--muted)}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:26px 0}
.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:20px}
.num{font-size:32px;font-weight:700}.muted{color:var(--muted);font-size:13px}
section{margin-top:22px}.memory{padding:14px 0;border-bottom:1px solid var(--line);overflow-wrap:anywhere}
input,textarea,button{font:inherit;border-radius:9px;border:1px solid var(--line);padding:11px;background:#0d1527;color:var(--text)}
textarea{width:100%;min-height:90px;margin:10px 0}button{background:#315da8;border:0;cursor:pointer}
.row{display:flex;gap:10px;flex-wrap:wrap}.row input{flex:1;min-width:180px}
@media(max-width:650px){.grid{grid-template-columns:1fr}.top{align-items:flex-start;flex-direction:column}}
</style></head>
<body><main>
<div class="top"><div><h1>ICM <span style="color:var(--accent)">/ Dashboard</span></h1>
<p>Intelligent Context Manager · local memory and context analytics</p></div><span class="muted">v0.1.0 · LOCAL</span></div>
<div class="grid">
<div class="card"><div class="muted">MEMORIES</div><div class="num" id="memories">—</div></div>
<div class="card"><div class="muted">CONVERSATIONS</div><div class="num" id="conversations">—</div></div>
<div class="card"><div class="muted">MESSAGES ARCHIVED</div><div class="num" id="messages">—</div></div>
</div>
<section class="card"><h2>Add memory</h2>
<textarea id="content" placeholder="Write a fact, decision, or project detail..."></textarea>
<div class="row"><input id="category" placeholder="Category (e.g. project_fact)" value="general">
<input id="importance" type="number" min="0" max="1" step=".1" value=".7">
<button onclick="addMemory()">Save memory</button></div></section>
<section class="card"><h2>Semantic memory search</h2>
<div class="row"><input id="query" placeholder="Search by meaning..."><button onclick="search()">Search</button></div>
<div id="results"></div></section>
<section class="card"><h2>Stored memories</h2><div id="list"></div></section>
</main>
<script>
async function refresh(){
 const s=await (await fetch('/api/stats')).json();
 for(const k of ['memories','conversations','messages'])document.getElementById(k).textContent=s[k];
 const data=await (await fetch('/api/memories')).json();
 document.getElementById('list').innerHTML=data.map(m=>`<div class="memory"><b>#${m.id} · ${m.category}</b><div>${esc(m.content)}</div><span class="muted">Importance ${m.importance}</span> <button onclick="removeMemory(${m.id})">Delete</button></div>`).join('')||'<p>No memories yet.</p>';
}
function esc(s){return s.replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
async function addMemory(){
 const r=await fetch('/api/memories',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({content:document.getElementById('content').value,category:document.getElementById('category').value,importance:Number(document.getElementById('importance').value)})});
 if(!r.ok){alert('Could not save memory');return}document.getElementById('content').value='';refresh();
}
async function removeMemory(id){await fetch('/api/memories/'+id,{method:'DELETE'});refresh();}
async function search(){
 const q=encodeURIComponent(document.getElementById('query').value);
 const data=await (await fetch('/api/search?q='+q)).json();
 document.getElementById('results').innerHTML=data.map(m=>`<div class="memory"><b>#${m.id} · score ${m.score?.toFixed(3)}</b><div>${esc(m.content)}</div></div>`).join('')||'<p>No matches.</p>';
}
refresh();
</script></body></html>"""

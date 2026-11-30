const chat = document.getElementById('chat');
const form = document.getElementById('chatForm');
const input = document.getElementById('messageInput');
const statusEl = document.getElementById('status');
const voiceButton = document.getElementById('voiceToggle');

function addMessage(text, role='assistant') {
  const el = document.createElement('div');
  el.className = 'message ' + role;
  el.textContent = text;
  chat.appendChild(el);
  chat.scrollTop = chat.scrollHeight;
  if(role === 'assistant' && 'speechSynthesis' in window && window.jarvisSpeak) window.jarvisSpeak(text);
}
async function sendMessage(message) {
  if(!message.trim()) return;
  addMessage(message,'user');
  input.value='';
  statusEl.textContent='Thinking…';
  try {
    const res=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message})});
    if(!res.ok) throw new Error('Server error');
    const data=await res.json();
    addMessage(data.reply);
    statusEl.textContent='Online · '+data.mode;
  } catch(e) {
    addMessage('I could not reach the JARVIS backend. Check that the server is running.');
    statusEl.textContent='Connection unavailable';
  }
}
form.addEventListener('submit',e=>{e.preventDefault();sendMessage(input.value)});
document.querySelectorAll('[data-prompt]').forEach(btn=>btn.addEventListener('click',()=>sendMessage(btn.dataset.prompt)));

window.jarvisSpeak=(text)=>{try{speechSynthesis.cancel();const utter=new SpeechSynthesisUtterance(text);utter.rate=1;utter.pitch=1;speechSynthesis.speak(utter)}catch{}};

const SpeechRecognition=window.SpeechRecognition||window.webkitSpeechRecognition;
let recognition;
if(SpeechRecognition){
  recognition=new SpeechRecognition();recognition.lang='en-IN';recognition.continuous=false;recognition.interimResults=false;
  recognition.onstart=()=>statusEl.textContent='Listening…';
  recognition.onresult=e=>{const text=e.results[0][0].transcript;input.value=text;sendMessage(text)};
  recognition.onerror=()=>statusEl.textContent='Voice error · try typing';
  recognition.onend=()=>{if(statusEl.textContent==='Listening…')statusEl.textContent='Online'};
  voiceButton.addEventListener('click',()=>{try{recognition.start()}catch{}});
}else{voiceButton.addEventListener('click',()=>addMessage('Voice recognition is not supported in this browser. Try Chrome on Android.'))}

async function loadTasks(){
  chat.innerHTML='<div class="list-title">Tasks</div>';
  const data=await fetch('/api/tasks').then(r=>r.json());
  if(!data.items.length){chat.innerHTML+='<div class="empty">No tasks yet. Say “add task ...”</div>';return}
  data.items.forEach(t=>{const row=document.createElement('div');row.className='list-item';row.textContent=t.title+' · '+t.status;if(t.status!=='done'){const b=document.createElement('button');b.textContent='Done';b.onclick=async()=>{await fetch('/api/tasks/'+t.id,{method:'PATCH'});loadTasks()};row.appendChild(b)}chat.appendChild(row)});
}
async function loadMemory(){
  chat.innerHTML='<div class="list-title">Memory</div>';
  const data=await fetch('/api/memory').then(r=>r.json());
  if(!data.items.length){chat.innerHTML+='<div class="empty">No memories saved yet. Say “remember ...”</div>';return}
  data.items.forEach(m=>{const row=document.createElement('div');row.className='list-item';row.textContent=m.content;const b=document.createElement('button');b.textContent='Delete';b.onclick=async()=>{await fetch('/api/memory/'+m.id,{method:'DELETE'});loadMemory()};row.appendChild(b);chat.appendChild(row)});
}
document.querySelectorAll('[data-panel]').forEach(btn=>btn.addEventListener('click',()=>{document.querySelectorAll('[data-panel]').forEach(x=>x.classList.remove('active'));btn.classList.add('active');if(btn.dataset.panel==='tasks')loadTasks();else if(btn.dataset.panel==='memory')loadMemory();else{chat.innerHTML='<div class="message assistant">JARVIS is ready. What would you like to do?</div>'}}));
fetch('/api/health').then(r=>r.json()).then(d=>statusEl.textContent='Online · '+d.version).catch(()=>statusEl.textContent='Offline');
if('serviceWorker' in navigator) navigator.serviceWorker.register('/static/sw.js').catch(()=>{});

"""
extract_and_build.py
Usage:
  1) Put the two PDFs in same folder:
     - 'Rank Booster Test 02  Test Paper  Yakeen NEET 20 2026.pdf'
     - 'Rank_Booster_Test_02_Hints_&_Solutions_Yakeen_NEET_20_2026.pdf'
  2) pip install pdfplumber regex
  3) python extract_and_build.py
Outputs:
  - quiz.json
  - quiz.html
"""
import pdfplumber
import json
import regex as re
from html import escape

# filenames (edit if your file names differ)
TEST_PDF = "Rank Booster Test 02  Test Paper  Yakeen NEET 20 2026.pdf"
SOL_PDF  = "Rank_Booster_Test_02_Hints_&_Solutions_Yakeen_NEET_20_2026.pdf"

def pdf_to_text(path):
    txt = []
    with pdfplumber.open(path) as pdf:
        for p in pdf.pages:
            t = p.extract_text()
            if t:
                txt.append(t)
    return "\n".join(txt)

print("➡️ Extracting PDF text (this may take a few seconds)...")
test_txt = pdf_to_text(TEST_PDF)
sol_txt  = pdf_to_text(SOL_PDF)

# --- 1) Parse answer key block from solutions PDF ---
# Answer key area looked like: "Answer\tKey\nQ1   (2)\nQ2   (1)\n..."
answers = {}
# try to find the "Answer Key" block and then matches like Q1   (2)
m = re.search(r"Answer\s*Key(.*?)(?:Hints\s*&|Hints|Hints\s*&\s*Solutions|Hints\s*and\s*Solutions|$)", sol_txt, flags=re.S|re.I)
block = m.group(1) if m else sol_txt

for match in re.finditer(r"Q\s*0*?(\d{1,3})\s*[^\S\r\n]{0,}\(?\s*([1-4])\s*\)?", block):
    qno = int(match.group(1))
    ans_opt = int(match.group(2)) - 1   # convert to 0-based index
    answers[qno] = ans_opt

print(f"➡️ Parsed {len(answers)} answers from solution PDF.")

# --- 2) Parse detailed explanations from solution PDF ---
# Solutions in file have headers like "Q1 Text Solution:" followed by explanation
explanations = {}
for match in re.finditer(r"Q\s*0*?(\d{1,3})\s*(?:Text\s*Solution|Text\s*solution|Text Solution)\s*:(.*?)(?=\n\s*Q\s*0*?\d{1,3}\s*(?:Text\s*Solution|Text\s*solution|Text Solution)\s*:|\Z)", sol_txt, flags=re.S|re.I):
    qno = int(match.group(1))
    txt = match.group(2).strip()
    # Clean a bit: collapse multiple newlines/spaces
    txt = re.sub(r"\n\s*\n+", "\n\n", txt)
    txt = txt.strip()
    explanations[qno] = txt

print(f"➡️ Parsed {len(explanations)} explanations from solution PDF.")

# --- 3) Parse questions + options from test PDF ---
# We'll search for patterns: Q<number> ... (1) option1 (2) option2 (3) option3 (4) option4
# This regex is permissive: captures question text in between and the four options.
q_pattern = re.compile(
    r"(?:^|\n)\s*Q\s*0*?(\d{1,3})\s+(.+?)"      # Qno and following question block (non-greedy)
    r"\n\s*\(1\)\s*(.+?)"                      # option 1
    r"\n\s*\(2\)\s*(.+?)"                      # option 2
    r"\n\s*\(3\)\s*(.+?)"                      # option 3
    r"\n\s*\(4\)\s*(.+?)(?=\n\s*Q\s*0*?\d{1,3}\s+|\Z)", # option 4 until next Q or EOF
    flags=re.S|re.I
)

questions = {}
for m in q_pattern.finditer(test_txt):
    qno = int(m.group(1))
    qbody = m.group(2).strip()
    opts = [m.group(3).strip(), m.group(4).strip(), m.group(5).strip(), m.group(6).strip()]
    # Clean up common OCR/linebreak artifacts inside question/options
    qbody = re.sub(r"\s+\n\s+", " ", qbody)
    opts = [re.sub(r"\s+\n\s+", " ", o) for o in opts]
    questions[qno] = {"qno": qno, "question": qbody, "options": opts}

print(f"➡️ Parsed {len(questions)} questions from test PDF (detected Q numbers: {sorted(questions.keys())[:6]} ...).")

# If parsing missed many questions, warn user
if len(questions) < 10:
    print("⚠️ Warning: extracted unusually few questions — PDF parsing may need tweaks for your document's layout.")

# --- 4) Merge into ordered list ---
items = []
for qno in sorted(questions.keys()):
    q = questions[qno]
    correct_index = answers.get(qno, None)
    explain_text = explanations.get(qno, "")
    items.append({
        "id": f"q{qno}",
        "qno": qno,
        "question": q["question"],
        "options": q["options"],
        "correctIndex": correct_index,
        "explanation": explain_text
    })

# Save JSON
with open("quiz.json", "w", encoding="utf-8") as f:
    json.dump(items, f, indent=2, ensure_ascii=False)

print("✅ quiz.json written ({} questions).".format(len(items)))

# --- 5) Generate quiz.html based on user's UI (adapted) ---
# We'll generate a lightweight HTML that loads quiz.json (local file) via fetch.
# For offline filesystem, browsers may block fetch for local files; user should serve with simple static server:
# python -m http.server 8000  and open http://localhost:8000/quiz.html

html_template = r'''<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rank Booster Test - Interactive</title>
<style>
/* Minimal adapted styles from your mock */
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial;background:#f5f7fa;color:#222;padding-bottom:120px}
.header{position:sticky;top:0;background:#fff;padding:14px 18px;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #eee}
.title{font-weight:700;color:#2b6cff}
.container{max-width:900px;margin:18px auto;padding:0 12px}
.card{background:#fff;border-radius:12px;padding:18px;margin-bottom:16px;box-shadow:0 6px 18px rgba(0,0,0,0.04)}
.qno{display:inline-block;padding:8px 12px;border-radius:20px;background:linear-gradient(90deg,#4361ee,#3f37c9);color:#fff;font-weight:700;margin-bottom:12px}
.question{font-size:16px;margin-bottom:12px}
.opts{display:flex;flex-direction:column;gap:10px}
.opt{padding:14px;border-radius:12px;border:1px solid #e9ecef;cursor:pointer;background:#fff;transition:all .12s}
.opt.sel{background:#eef2ff;border-color:#4361ee;color:#1734a3}
.opt.correct{background:#ebfbee;border-color:#2b8a3e;color:#1f6b2f}
.opt.incorrect{background:#fff0f0;border-color:#d64545;color:#9b1f1f}
.footer{position:fixed;left:0;right:0;bottom:0;background:#fff;padding:12px 18px;display:flex;justify-content:space-between;align-items:center;border-top:1px solid #eee}
.btn{padding:12px 18px;border-radius:12px;border:none;cursor:pointer;font-weight:700}
.btn.primary{background:linear-gradient(90deg,#f72585,#c1121f);color:#fff}
.btn.muted{background:#eef2f8;color:#4361ee}
.sol{margin-top:12px;padding:12px;border-left:4px solid #f8961e;background:#fff8ec;display:none}
.modal{position:fixed;left:0;top:0;right:0;bottom:0;background:rgba(0,0,0,0.6);display:none;align-items:center;justify-content:center}
.modal .box{background:#fff;padding:18px;border-radius:12px;max-width:420px;width:100%}
.stats{display:flex;gap:12px;justify-content:space-between;margin-bottom:8px}
.stat{flex:1;text-align:center}
.stat h4{font-size:12px;color:#666;margin-bottom:6px}
.stat p{font-weight:800;font-size:18px}
</style>
</head><body>
<div class="header">
  <div class="title">Rank Booster Test — Practice Test 02</div>
  <div id="timer">⏱ 90:00</div>
</div>

<div class="container" id="quiz"></div>

<div class="footer">
  <div>
    <button class="btn muted" id="prevBtn">← Previous</button>
    <button class="btn muted" id="nextBtn">Next →</button>
  </div>
  <div>
    <button class="btn primary" id="submitBtn">Submit</button>
  </div>
</div>

<div class="modal" id="resultModal">
  <div class="box">
    <h3 id="scoreHeader">Your Score</h3>
    <div class="stats">
      <div class="stat"><h4>Correct</h4><p id="cor">0</p></div>
      <div class="stat"><h4>Incorrect</h4><p id="inc">0</p></div>
      <div class="stat"><h4>Unattempted</h4><p id="una">0</p></div>
    </div>
    <div style="margin:10px 0"><strong>Total:</strong> <span id="totalMarks">0</span> / <span id="maxMarks">0</span></div>
    <div style="display:flex;gap:8px;margin-top:12px">
      <button class="btn muted" onclick="closeModal()">Close</button>
      <button class="btn primary" onclick="viewSolutions()">View Solutions</button>
    </div>
  </div>
</div>

<script>
let qs=[];
let answers = {}; // user picks: qIdx -> selectedIndex
let ci = 0;
const posMarks = 4; // your PDF uses +4 for correct
const negMarks = 1; // -1 for wrong (as per test). We'll compute using that scale (you can change)
let maxTimeSeconds = 90*60; // adjust if needed
let timerId=null;

async function loadQuiz(){
  const resp = await fetch('quiz.json');
  qs = await resp.json();
  if(!qs || qs.length===0){ document.getElementById('quiz').innerHTML = '<div class="card">No questions found in quiz.json</div>'; return; }
  renderQuestion(0);
  startTimer();
}

function renderQuestion(index){
  ci = index;
  const q = qs[index];
  const wrap = document.getElementById('quiz');
  wrap.innerHTML = '';
  const card = document.createElement('div'); card.className='card';
  const qno = document.createElement('div'); qno.className='qno'; qno.innerText = 'Q'+q.qno;
  const qtxt = document.createElement('div'); qtxt.className='question'; qtxt.innerHTML = q.question;
  const opts = document.createElement('div'); opts.className='opts';
  q.options.forEach((opt,i)=>{
    const o = document.createElement('div'); o.className='opt'; o.innerHTML = opt;
    // reflect previous selection
    if(answers[q.qno]!==undefined && answers[q.qno]===i) o.classList.add('sel');
    o.onclick = ()=> {
      if(answers[q.qno]===i){ delete answers[q.qno]; o.classList.remove('sel'); }
      else { answers[q.qno]=i; // clear other selections visually
           Array.from(opts.children).forEach((c,ci2)=> c.classList.toggle('sel', ci2===i)); }
    };
    opts.appendChild(o);
  });
  // solution div
  const sol = document.createElement('div'); sol.className='sol'; sol.id='sol_'+q.qno;
  sol.innerHTML = '<strong>Solution:</strong><div>' + (q.explanation? q.explanation.replace(/\n/g,'<br>') : 'No explanation available') + '</div>';
  card.appendChild(qno); card.appendChild(qtxt); card.appendChild(opts); card.appendChild(sol);
  wrap.appendChild(card);
}

document.getElementById('prevBtn').onclick = ()=> { if(ci>0) renderQuestion(ci-1); }
document.getElementById('nextBtn').onclick = ()=> { if(ci < qs.length-1) renderQuestion(ci+1); }

function computeAndShowResults(){
  // Convert marking from original: each correct +4, wrong -1, unattempted 0.
  let correct=0, incorrect=0, unattempted=0, totalMarks=0;
  qs.forEach(q=>{
    const picked = answers[q.qno];
    if(picked===undefined){ unattempted++; }
    else if(q.correctIndex===null || q.correctIndex===undefined){ // no key
      // treat as unscored
      unattempted++;
    } else if(picked === q.correctIndex){ correct++; totalMarks += posMarks; }
    else { incorrect++; totalMarks -= negMarks; }
  });
  const maxMarks = qs.length * posMarks;
  document.getElementById('cor').innerText = correct;
  document.getElementById('inc').innerText = incorrect;
  document.getElementById('una').innerText = unattempted;
  document.getElementById('totalMarks').innerText = totalMarks;
  document.getElementById('maxMarks').innerText = maxMarks;
  document.getElementById('resultModal').style.display = 'flex';
  // stop timer
  if(timerId) clearInterval(timerId);
}

document.getElementById('submitBtn').onclick = ()=>{
  if(!confirm('Submit test and view score?')) return;
  computeAndShowResults();
};

function closeModal(){ document.getElementById('resultModal').style.display='none'; }

function viewSolutions(){
  closeModal();
  // show solutions: highlight correct/incorrect for current first question, and allow nav through questions.
  qs.forEach((q,idx)=>{
    const card = document.createElement('div'); card.className='card';
    const qno = document.createElement('div'); qno.className='qno'; qno.innerText = 'Q'+q.qno;
    const qtxt = document.createElement('div'); qtxt.className='question'; qtxt.innerHTML = q.question;
    const opts = document.createElement('div'); opts.className='opts';
    q.options.forEach((opt,i)=>{
      const o = document.createElement('div'); o.className='opt'; o.innerHTML = opt;
      if(q.correctIndex===i) o.classList.add('correct');
      else if(answers[q.qno]===i && q.correctIndex!==i) o.classList.add('incorrect');
      else o.classList.add(''); // neutral
      o.style.pointerEvents='none';
      opts.appendChild(o);
    });
    const sol = document.createElement('div'); sol.className='sol'; sol.style.display='block';
    sol.innerHTML = '<strong>Solution:</strong><div>' + (q.explanation? q.explanation.replace(/\n/g,'<br>') : 'No explanation available') + '</div>';
    card.appendChild(qno); card.appendChild(qtxt); card.appendChild(opts); card.appendChild(sol);
    // append to container
    document.getElementById('quiz').appendChild(card);
  });
  // jump to top
  window.scrollTo({top:0,behavior:'smooth'});
}

function startTimer(){
  const el = document.getElementById('timer');
  let remaining = maxTimeSeconds;
  el.innerText = formatTime(remaining);
  timerId = setInterval(()=>{
    remaining--;
    if(remaining<=0){ clearInterval(timerId); alert('Time up — submitting...'); computeAndShowResults(); }
    el.innerText = formatTime(remaining);
  },1000);
}

function formatTime(s){ const m = Math.floor(s/60); const r = s%60; return '⏱ ' + m+':'+String(r).padStart(2,'0'); }

loadQuiz();
</script>
</body></html>
'''

with open("quiz.html", "w", encoding="utf-8") as f:
    f.write(html_template)

print("✅ quiz.html written.")
print("\nDone. Open a simple static server to test:  python -m http.server 8000  and visit http://localhost:8000/quiz.html")

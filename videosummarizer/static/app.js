"use strict";
const $ = id => document.getElementById(id);
let mode = "text", result = null, currentTab = "summary", running = false;
const sample = `Linear regression is a supervised machine learning algorithm that predicts a continuous numerical value. A model estimates the relationship between study hours and exam marks by fitting a straight line. The coefficient measures the expected change in the predicted outcome when a feature increases by one unit. The intercept is the predicted outcome when the input features are zero.

Training minimizes a loss function by comparing predicted values with observed values. Mean squared error calculates the average squared difference between predictions and observations. Gradient descent repeatedly updates model parameters to reduce the loss. A learning rate that is too high may prevent convergence, while a very small learning rate can make training slow.

Evaluation uses a separate test dataset to estimate how well the model generalizes to unseen examples. Mean absolute error measures the average absolute difference between predictions and actual values. R-squared measures the proportion of target variance explained relative to a mean baseline. Comparing several metrics gives a more complete picture than relying on one score.

Overfitting happens when a model learns noise in the training data instead of general patterns. Underfitting happens when the model is too simple for the underlying relationship. Cross-validation helps compare models and estimate generalization across different data splits. A final model should be evaluated on unseen data after tuning.`;

function element(tag, text, cls) {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}
function setMode(next) {
  mode = next;
  $("text-source").hidden = mode !== "text";
  $("media-source").hidden = mode !== "media";
  for (const key of ["text", "media"]) {
    const b = $("mode-" + key);
    b.classList.toggle("active", key === mode);
    b.setAttribute("aria-pressed", String(key === mode));
  }
}
function updateCount() {
  $("count").textContent = $("transcript").value.length.toLocaleString() + " / 250,000 characters";
}
function setSample() { if (running) return; setMode("text"); $("transcript").value = sample; updateCount(); $("transcript").focus(); }
function status(message, error = false) { $("status").textContent = message; $("status").classList.toggle("error", error); }
function stamp(seconds, separator=".") {
  let ms = Math.max(0, Math.round(seconds * 1000));
  const h = Math.floor(ms / 3600000); ms %= 3600000;
  const m = Math.floor(ms / 60000); ms %= 60000;
  const s = Math.floor(ms / 1000); ms %= 1000;
  return [h, m, s].map(n => String(n).padStart(2, "0")).join(":") + separator + String(ms).padStart(3,"0");
}
function shortStamp(s) { return stamp(s).slice(0, 8); }
function list(items) {
  const ul = element("ul", undefined, "note-list");
  for (const item of items) ul.append(element("li", item));
  return ul;
}
function render(tab) {
  if (!result) return;
  currentTab = tab;
  document.querySelectorAll("[data-tab]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.tab === tab)));
  const body = $("result-body"); body.replaceChildren();
  if (tab === "summary") body.append(list(result.summary));
  if (tab === "quiz") {
    if (!result.quiz.length) body.append(element("p", "No review questions were generated. Try a longer, sentence-based transcript or change the quiz setting."));
    result.quiz.forEach((q,i) => {
      const div = element("div", undefined, "question");
      div.append(element("p", (i+1) + ". " + q.question));
      const details = element("details");
      details.append(element("summary","Reveal answer"), element("p",q.answer), element("p","Source: " + q.source,"muted"));
      div.append(details); body.append(div);
    });
  }
  if (tab === "chapters") {
    if (!result.chapters.length) body.append(element("p", "Timestamped chapters are available for media recordings, not plain text."));
    for (const c of result.chapters) {
      const div = element("div", undefined, "chapter");
      div.append(element("h3", shortStamp(c.start) + " – " + shortStamp(c.end)), list(c.notes)); body.append(div);
    }
  }
  if (tab === "transcript") {
    if (result.segments.length) {
      for (const s of result.segments) {
        const row = element("div",undefined,"segment");
        row.append(element("time",shortStamp(s.start)),element("span",s.text)); body.append(row);
      }
    } else body.append(element("p",result.transcript,"transcript-text"));
  }
}
function display(data) {
  result = data;
  $("empty").hidden = true; $("results").hidden = false; $("print").hidden = false;
  $("download-srt").disabled = !result.segments.length;
  const stats = [result.statistics.words.toLocaleString() + " words", result.summary.length + " key points"];
  if (result.language) stats.push("Language: " + result.language);
  if (result.statistics.duration_seconds !== null) stats.push(shortStamp(result.statistics.duration_seconds));
  $("stats").textContent = stats.join(" · ");
  render("summary");
}
async function generate(e) {
  e.preventDefault(); if (running) return;
  const points = Number($("points").value), quiz = Number($("quiz-count").value);
  let url, options;
  if (mode === "text") {
    const transcript = $("transcript").value.trim();
    if (!transcript) { status("Paste a transcript first.",true); return; }
    url = "/api/summarize"; options = {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({transcript,points,quiz_count:quiz})};
  } else {
    const file = $("media").files[0];
    if (!file || file.size === 0 || file.size > 100*1024*1024) {status("Choose a non-empty recording up to 100 MB.",true);return;}
    const data = new FormData();
    data.append("file",file); data.append("model",$("model").value);data.append("language",$("language").value);
    data.append("points",String(points));data.append("quiz_count",String(quiz));
    url="/api/transcribe";options={method:"POST",body:data};
  }
  running=true; $("generate").disabled=true; $("mode-text").disabled=true; $("mode-media").disabled=true;
  status(mode==="media"?"Processing the recording locally. Keep this tab open; the first model download may take a while.":"Creating extractive study notes…");
  try {
    const response=await fetch(url,options);
    const data=await response.json();
    if (!response.ok) throw new Error(typeof data.detail==="string"?data.detail:"Check the input and try again.");
    display(data); status("Study notes ready.");
  } catch (error) { status(error.message || "Could not connect to the local server.",true); }
  finally { running=false;$("generate").disabled=false;$("mode-text").disabled=false;$("mode-media").disabled=false; }
}
function markdown() {
  const lines=["# Study notes","","## Summary",...result.summary.map(x=>"- "+x),""];
  if(result.chapters.length){lines.push("## Chapters","");for(const c of result.chapters)lines.push("### "+shortStamp(c.start)+" – "+shortStamp(c.end),...c.notes.map(x=>"- "+x),"");}
  if(result.quiz.length){lines.push("## Review questions","",...result.quiz.map((q,i)=>(i+1)+". "+q.question),"","## Answer key",...result.quiz.map((q,i)=>(i+1)+". "+q.answer),"");}
  return lines.concat(["## Transcript","",result.transcript,""]).join("\n");
}
function download(name, content, mime){
  if(!result)return;
  const url=URL.createObjectURL(new Blob([content],{type:mime+";charset=utf-8"}));
  const a=element("a");a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function printNotes(){
  if(!result)return;
  const view=$("print-view");view.replaceChildren(element("h1","Study notes"),element("h2","Summary"),list(result.summary));
  if(result.chapters.length){view.append(element("h2","Chapters"));for(const c of result.chapters)view.append(element("h3",shortStamp(c.start)+" – "+shortStamp(c.end)),list(c.notes));}
  if(result.quiz.length){view.append(element("h2","Review questions"));for(let i=0;i<result.quiz.length;i++)view.append(element("p",(i+1)+". "+result.quiz[i].question));view.append(element("h2","Answer key"));for(let i=0;i<result.quiz.length;i++)view.append(element("p",(i+1)+". "+result.quiz[i].answer));}
  view.append(element("h2","Transcript"),element("p",result.transcript));window.print();
}
$("mode-text").addEventListener("click",()=>setMode("text"));
$("mode-media").addEventListener("click",()=>setMode("media"));
$("transcript").addEventListener("input",updateCount);
$("sample").addEventListener("click",setSample);
$("sample-empty").addEventListener("click",setSample);
$("source-form").addEventListener("submit",generate);
document.querySelectorAll("[data-tab]").forEach(b=>b.addEventListener("click",()=>render(b.dataset.tab)));
$("download-md").addEventListener("click",()=>download("study-notes.md",markdown(),"text/markdown"));
$("download-json").addEventListener("click",()=>download("study-notes.json",JSON.stringify(result,null,2),"application/json"));
$("download-srt").addEventListener("click",()=>download("transcript.srt",result.segments.map((s,i)=>(i+1)+"\n"+stamp(s.start,",")+" --> "+stamp(s.end,",")+"\n"+s.text+"\n").join("\n"),"text/plain"));
$("print").addEventListener("click",printNotes);

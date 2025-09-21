const form = document.getElementById("uploadForm");
const fileInput = document.getElementById("fileInput");
const status = document.getElementById("status");
const result = document.getElementById("result");
const submitBtn = document.getElementById("submitBtn");
const modelSelect = document.getElementById("modelSelect");

async function loadModels(){
  modelSelect.innerHTML = '<option>Loading...</option>';
  try{
    const resp = await fetch("/models");
    if(!resp.ok){
      modelSelect.innerHTML = '<option>Local server unreachable</option>';
      return;
    }
    const data = await resp.json();
    modelSelect.innerHTML = '';
    if(Array.isArray(data.data) && data.data.length){
      data.data.forEach(m=>{
        const opt = document.createElement("option");
        opt.value = m.id || m.name || m.model || "";
        opt.textContent = m.id || m.name || m.model || opt.value;
        modelSelect.appendChild(opt);
      });
    } else {
      // try other shapes
      if (data.models){
        data.models.forEach(m=>{
          const opt = document.createElement("option");
          opt.value = m.id || m.name;
          opt.textContent = opt.value;
          modelSelect.appendChild(opt);
        });
      } else {
        const opt = document.createElement("option");
        opt.textContent = "No models loaded";
        modelSelect.appendChild(opt);
      }
    }
  }catch(err){
    modelSelect.innerHTML = '<option>Error loading models</option>';
  }
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  result.textContent = "";
  if (!fileInput.files.length) {
    status.textContent = "Please choose a PDF file.";
    return;
  }
  const file = fileInput.files[0];
  status.textContent = "Uploading...";
  submitBtn.disabled = true;

  try {
    const fd = new FormData();
    fd.append("file", file);
    const model = modelSelect.value;
    if (model) fd.append("model", model);

    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 120000); // 2 minutes

    const resp = await fetch("/analyze", {
      method: "POST",
      body: fd,
      signal: controller.signal
    });
    clearTimeout(timeoutId);

    if (!resp.ok) {
      const err = await resp.json().catch(()=>({error:resp.statusText}));
      status.textContent = "Error: " + (err.error || resp.statusText);
      try{ if(err.detail) result.textContent = err.detail }catch{}
      return;
    }

    const data = await resp.json();
    status.textContent = "Analysis completed.";

    let output = "";
    if (data.parsed) {
      if (data.parsed.summary) {
        output += "Summary:\n" + data.parsed.summary + "\n\n";
      }
      if (data.parsed.key_points && data.parsed.key_points.length) {
        output += "Key Points:\n";
        output += data.parsed.key_points.map(k=>"- "+k).join("\n") + "\n\n";
      }
      if (data.parsed.tags && data.parsed.tags.length) {
        output += "Tags: " + data.parsed.tags.join(", ") + "\n\n";
      }
      if (data.parsed.raw) {
        output += "Raw assistant output:\n" + data.parsed.raw + "\n\n";
      }
    } else {
      output = JSON.stringify(data, null, 2);
    }

    if (data.full_text) {
      output += "\n\n=== Full PDF Text (truncated to 10000 chars) ===\n";
      output += data.full_text.substring(0,10000);
    }

    result.textContent = output;

  } catch (err) {
    if (err.name === "AbortError") {
      status.textContent = "Request timed out.";
    } else {
      status.textContent = "Network error: " + err;
    }
  } finally {
    submitBtn.disabled = false;
  }
});

window.addEventListener("load", ()=>{ loadModels(); });
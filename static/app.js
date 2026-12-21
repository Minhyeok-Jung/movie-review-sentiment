const $ = (id) => document.getElementById(id);
const review = $("review"), btn = $("analyze"), statusEl = $("status");
const history = [];

function setStatus(msg, isError = false) {
  statusEl.textContent = msg;
  statusEl.classList.toggle("error", isError);
}
const pct = (v) => `${(v * 100).toFixed(1)}%`;

function updateCount() {
  $("count").textContent = `${review.value.length} / 500`;
  btn.disabled = review.value.trim().length === 0;
}
review.addEventListener("input", updateCount);
review.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && (e.ctrlKey || e.metaKey) && !btn.disabled) analyze();
});
document.querySelectorAll(".chip").forEach((c) =>
  c.addEventListener("click", () => { review.value = c.textContent; updateCount(); analyze(); })
);
btn.addEventListener("click", analyze);

function renderTags(el, items) {
  el.innerHTML = "";
  if (!items.length) {
    el.innerHTML = '<span class="none">없음</span>';
    return;
  }
  items.forEach((p) => {
    const s = document.createElement("span");
    s.textContent = p.text;
    el.appendChild(s);
  });
}

function renderHistory() {
  const ul = $("history");
  ul.innerHTML = "";
  history.slice(0, 5).forEach((h) => {
    const li = document.createElement("li");
    const cls = h.label === "긍정" ? "pos" : "neg";
    li.innerHTML = `<span class="dot ${cls}"></span><span class="t"></span><span>${pct(h.label === "긍정" ? h.positive : h.negative)}</span>`;
    li.querySelector(".dot").textContent = h.label;
    li.querySelector(".t").textContent = h.text;
    ul.appendChild(li);
  });
  $("history-sec").hidden = history.length === 0;
}

async function analyze() {
  const text = review.value.trim();
  if (!text) return;
  btn.disabled = true;
  setStatus("분석 중...");
  try {
    const res = await fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : `서버 오류 (${res.status})`);
    const isPos = data.label === "긍정";
    const label = $("label");
    label.textContent = isPos ? "😊 긍정" : "😞 부정";
    label.className = `verdict ${isPos ? "pos" : "neg"}`;
    $("bar-pos").style.width = pct(data.positive);
    $("pos-txt").textContent = `긍정 ${pct(data.positive)}`;
    $("neg-txt").textContent = `부정 ${pct(data.negative)}`;
    renderTags($("pp"), data.positive_phrases);
    renderTags($("np"), data.negative_phrases);
    $("result").hidden = false;
    history.unshift(data);
    renderHistory();
    setStatus("분석이 완료되었습니다.");
  } catch (err) {
    setStatus(err.message || "분석 중 오류가 발생했습니다.", true);
  } finally {
    btn.disabled = review.value.trim().length === 0;
  }
}

fetch("/api/model-info")
  .then((r) => (r.ok ? r.json() : Promise.reject()))
  .then((m) => {
    $("model-info").textContent =
      `${m.algorithm} · 학습 ${m.train_size.toLocaleString()}건 · 테스트 정확도 ${pct(m.accuracy)} · 학습 시각 ${new Date(m.trained_at).toLocaleString("ko-KR")}`;
  })
  .catch(() => { $("model-info").textContent = "모델 정보를 불러오지 못했습니다. scripts/train.py로 모델을 먼저 학습하세요."; });

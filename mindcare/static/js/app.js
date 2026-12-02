(function () {
  "use strict";
  var body = document.body;
  var speechLang = body.dataset.speech || "en-IN";

  /* ---------- confirm dialogs, print, auto-submit selects ---------- */
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      if (!window.confirm(form.dataset.confirm)) { e.preventDefault(); }
    });
  });
  document.querySelectorAll("[data-print]").forEach(function (btn) {
    btn.addEventListener("click", function () { window.print(); });
  });
  document.querySelectorAll("select[data-autosubmit]").forEach(function (sel) {
    sel.addEventListener("change", function () { sel.form.submit(); });
  });

  /* ---------- assessment form progress ---------- */
  var form = document.getElementById("assessmentForm");
  if (form) {
    var bar = document.getElementById("formBar");
    var count = document.getElementById("formCount");
    var update = function () {
      var done = 0;
      ["sleep", "mood", "stress", "focus", "social"].forEach(function (id) {
        if (form.querySelector('input[name="mcq_' + id + '"]:checked')) { done += 1; }
      });
      for (var n = 1; n <= 5; n++) {
        var ta = document.getElementById("written_" + n);
        if (ta && ta.value.trim().length >= 3) { done += 1; }
      }
      bar.style.width = (done * 10) + "%";
      count.textContent = count.dataset.template.replace("{done}", done);
    };
    form.addEventListener("input", update);
    form.addEventListener("change", update);
    update();
  }

  /* ---------- text-to-speech (browser speechSynthesis) ---------- */
  function pickVoice() {
    var prefix = speechLang.split("-")[0].toLowerCase();
    var voices = window.speechSynthesis ? window.speechSynthesis.getVoices() : [];
    for (var i = 0; i < voices.length; i++) {
      if (voices[i].lang && voices[i].lang.toLowerCase().indexOf(prefix) === 0) { return voices[i]; }
    }
    return null;
  }
  function speak(text) {
    if (!("speechSynthesis" in window)) { window.alert(body.dataset.msgNoTts); return; }
    window.speechSynthesis.cancel();
    var utter = new SpeechSynthesisUtterance(text);
    utter.lang = speechLang;
    var voice = pickVoice();
    if (voice) { utter.voice = voice; }
    else if (speechLang.indexOf("en") !== 0) { window.alert(body.dataset.msgNoVoice); }
    window.speechSynthesis.speak(utter);
  }
  if ("speechSynthesis" in window) { window.speechSynthesis.getVoices(); }
  document.querySelectorAll(".btn-speak").forEach(function (btn) {
    btn.addEventListener("click", function () { speak(btn.dataset.text); });
  });

  /* ---------- voice-to-text (browser SpeechRecognition) ---------- */
  var Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  document.querySelectorAll(".btn-mic").forEach(function (btn) {
    var target = document.getElementById(btn.dataset.target);
    if (!Recognition || !target) {
      btn.disabled = true;
      btn.title = body.dataset.msgNoMic;
      return;
    }
    var rec = null, active = false;
    btn.addEventListener("click", function () {
      if (active && rec) { rec.stop(); return; }
      rec = new Recognition();
      rec.lang = speechLang;
      rec.interimResults = false;
      rec.continuous = true;
      rec.onresult = function (ev) {
        var text = "";
        for (var i = ev.resultIndex; i < ev.results.length; i++) {
          if (ev.results[i].isFinal) { text += ev.results[i][0].transcript + " "; }
        }
        text = text.trim();
        if (text) {
          var joined = (target.value.trim() ? target.value.trim() + " " : "") + text;
          target.value = joined.slice(0, 1000);
          target.dispatchEvent(new Event("input", { bubbles: true }));
        }
      };
      var stop = function () { active = false; btn.classList.remove("recording"); };
      rec.onend = stop;
      rec.onerror = stop;
      rec.start();
      active = true;
      btn.classList.add("recording");
    });
  });

  /* ---------- charts (Chart.js) ---------- */
  if (!window.Chart) { return; }
  var RED = "rgba(220,38,38,0.8)", GREEN = "rgba(22,163,74,0.8)", TEAL = "#0f766e";

  function draw(canvas, kind, data) {
    if (kind === "line") {
      new Chart(canvas, {
        type: "line",
        data: { labels: data.labels, datasets: [{ label: data.series_label, data: data.scores, borderColor: TEAL,
          backgroundColor: "rgba(15,118,110,0.15)", fill: true, tension: 0.3, pointRadius: 4 }] },
        options: { maintainAspectRatio: false, scales: { y: { min: 0, max: 100 } }, plugins: { legend: { display: false } } }
      });
    } else if (kind === "concerns") {
      new Chart(canvas, {
        type: "bar",
        data: { labels: data.concerns.map(function (c) { return c.label; }),
          datasets: [{ data: data.concerns.map(function (c) { return c.value; }), backgroundColor: TEAL }] },
        options: { indexAxis: "y", maintainAspectRatio: false, scales: { x: { min: 0, max: 100 } }, plugins: { legend: { display: false } } }
      });
    } else if (kind === "contrib") {
      new Chart(canvas, {
        type: "bar",
        data: { labels: data.labels, datasets: [{ data: data.values,
          backgroundColor: data.values.map(function (v) { return v > 0 ? RED : GREEN; }) }] },
        options: { indexAxis: "y", maintainAspectRatio: false, plugins: { legend: { display: false } } }
      });
    } else if (kind === "compare") {
      var d = data.datasets;
      new Chart(canvas, {
        type: "bar",
        data: { labels: data.labels, datasets: [
          { label: "Accuracy", data: d.accuracy, backgroundColor: "#0f766e" },
          { label: "Macro F1", data: d.f1, backgroundColor: "#0e7490" },
          { label: "ROC-AUC", data: d.auc, backgroundColor: "#65a30d" }] },
        options: { maintainAspectRatio: false, scales: { y: { min: 0, max: 1 } } }
      });
    }
  }

  document.querySelectorAll("canvas[data-chart]").forEach(function (canvas) {
    var kind = canvas.dataset.chart;
    if (canvas.dataset.json) {
      draw(canvas, kind, JSON.parse(canvas.dataset.json));
    } else if (canvas.dataset.src) {
      fetch(canvas.dataset.src, { credentials: "same-origin" })
        .then(function (r) { return r.json(); })
        .then(function (data) { draw(canvas, kind, data); });
    }
  });
})();

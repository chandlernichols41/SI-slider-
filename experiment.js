/* ==========================================================================
   experiment.js  —  Image-slider adjective study (jsPsych 7)

   Flow:  preload -> consent -> (ID entry if no ?id=) -> language screener
          -> instructions -> practice (balloon colour) -> 4 slider trials
          -> save (DataPipe/OSF) -> return to SONA for credit.

   On each trial the participant sees one adjective and one picture, and
   drags a slider that transforms the picture (ball size, building height,
   volume bars) until it fits the word. Response = position on the scale.
   ========================================================================== */

/* ---------- helpers ------------------------------------------------------- */
function getParam(name) { return new URLSearchParams(window.location.search).get(name); }
const HASH = (window.location.hash || "").replace("#", "");   // artifact previews can't pass ?query
function stimURL(p) { return CONFIG.STIM_BASE + p; }
function safeTimezone() {
  try { return Intl.DateTimeFormat().resolvedOptions().timeZone || ""; } catch (e) { return ""; }
}

/* ---------- identifiers ----------------------------------------------------- */
const SONA_ID = getParam("id") || getParam("sona_id") || getParam("survey_code") || "";
let participantId = SONA_ID;
const START_TIME = new Date();
const SESSION_ID = START_TIME.getTime().toString(36) + "-" + Math.floor(Math.random() * 1e9).toString(36);
function stampEndData() {
  const end = new Date();
  jsPsych.data.addProperties({
    end_time: end.toISOString(),
    total_duration_ms: end - START_TIME,
    total_duration_min: Math.round((end - START_TIME) / 6000) / 10
  });
}

const jsPsych = initJsPsych({ on_finish: function () {} });
const saveConfigured = CONFIG.DATAPIPE_EXPERIMENT_ID && CONFIG.DATAPIPE_EXPERIMENT_ID !== "FILL_ME";

/* ---------- version assignment (DataPipe balanced counter, else random) ---- */
async function decideVersion() {
  const forced = getParam("assign") || (/^v\d$/.test(HASH) ? HASH.slice(1) : null);
  if (forced) {
    const v = parseInt(forced, 10);
    if (CONFIG.VERSIONS[v]) return v;
  }
  const pool = (CONFIG.VERSION_POOL && CONFIG.VERSION_POOL.length) ? CONFIG.VERSION_POOL : [1, 2, 3, 4];
  if (saveConfigured && !CONFIG.DEBUG) {
    try {
      const r = await fetch("https://pipe.jspsych.org/api/condition/", {
        method: "POST",
        headers: { "Content-Type": "application/json", "Accept": "application/json" },
        body: JSON.stringify({ experimentID: CONFIG.DATAPIPE_EXPERIMENT_ID })
      });
      const j = await r.json();
      if (typeof j.condition === "number") return pool[j.condition % pool.length];
    } catch (e) { console.warn("DataPipe condition request failed; using random version.", e); }
  }
  return pool[Math.floor(Math.random() * pool.length)];
}

/* ---------- static screens -------------------------------------------------- */
const consent = {
  type: jsPsychHtmlButtonResponse,
  stimulus: `
    <div class="screen-narrow">
      <h2>Research Study: Words &amp; Images</h2>
      <p>You are invited to take part in a research study conducted by Chandler Nichols,
         a PhD student in the Linguistics Program at the University of South Carolina.</p>
      <p>The purpose of this study is to understand how people interpret descriptive words.
         You will see a word and a picture, and you will adjust the picture with a slider until
         it matches the word. The study takes approximately <b>10 minutes</b>.</p>
      <p>You will receive SONA research credit for participating. To protect against
         fraudulent or inattentive responses, the study includes basic checks for response
         quality (such as response-time monitoring). If responses are determined to be
         non-legitimate (for example, random responding or automated/bot activity), you may
         not receive credit.</p>
      <p>Participation is voluntary. You are free not to participate or to stop at any time.
         If you withdraw before completing the study, you will not receive credit for partial
         completion. Alternative research-credit opportunities are available through your
         course instructor and the SONA system.</p>
      <p class="fineprint">Questions? Contact Chandler Nichols, Linguistics Program, University of
         South Carolina (${CONFIG.CONTACT_EMAIL}). Concerns about your rights as a research
         subject? Contact USC&rsquo;s Office of Research Compliance at (803) 777-6670.</p>
      <p><b>By clicking &ldquo;Begin Study&rdquo; you indicate that you are at least 18 years old,
         have read the information above, and voluntarily agree to participate.</b></p>
    </div>`,
  choices: ["Begin Study"],
  data: { screen: "consent" }
};

const screener = {
  type: jsPsychHtmlButtonResponse,
  stimulus: `
    <div class="screen-narrow">
      <h2>Quick language question</h2>
      <p style="text-align:center;font-size:1.15rem;">
        Is English your first and primary language, used at home since birth?</p>
    </div>`,
  choices: ["Yes", "No"],
  data: { screen: "screener" },
  on_finish: function (data) {
    data.screener_english = (data.response === 0) ? "yes" : "no";
    if (data.response === 1) {
      jsPsych.endExperiment(`
        <div class="screen-narrow" style="text-align:center;">
          <h2>Thank you</h2>
          <p>This study requires participants whose first and primary language is English,
             so you are not eligible to continue.</p>
          <p>You may now close this window and choose another study in SONA. No credit is
             awarded for this study, but this will not affect your standing in any way.</p>
        </div>`);
    }
  }
};

function instructions(nTrials) {
  return {
    type: jsPsychHtmlButtonResponse,
    stimulus: `
      <div class="screen-narrow">
        <h2>What you&rsquo;ll do</h2>
        <p>On each screen you will see <b>one descriptive word</b> and <b>one picture</b>.</p>
        <p>Below the picture is a <b>slider</b>. Moving the slider changes the picture. Your job is
           to move it until the picture <b>best fits the word</b>, then click <b>Continue</b>.</p>
        <p>There are no right or wrong answers. We are interested in what the word means to you.</p>
        <p>First, a short practice. After that there are <b>${nTrials} words</b>.</p>
      </div>`,
    choices: ["Start practice"],
    data: { screen: "instructions" }
  };
}

/* practice: a balloon whose colour changes (no size/strength scale, so it
   teaches the mechanics without priming the comparisons we're measuring) */
function balloonSVG(t) {
  const hue = Math.round(50 + t * 230);         // yellow -> green -> blue -> purple
  return `
    <svg viewBox="0 0 200 300" class="practice-svg" role="img" aria-label="balloon">
      <rect width="200" height="300" fill="#eef2f5"/>
      <path d="M100 205 C 96 230, 108 250, 98 290" stroke="#777" stroke-width="2" fill="none"/>
      <ellipse cx="100" cy="115" rx="62" ry="78" fill="hsl(${hue},70%,52%)"/>
      <path d="M93 192 L107 192 L100 204 Z" fill="hsl(${hue},70%,42%)"/>
      <ellipse cx="78" cy="88" rx="12" ry="22" fill="#fff" opacity=".35" transform="rotate(-20 78 88)"/>
    </svg>`;
}

function practiceTrial(flip) {
  return {
    type: jsPsychImageSlider,
    render: balloonSVG,
    word: "green",
    prompt: "Move the slider until the balloon is <b>green</b>, then click Continue.",
    counter: "Practice",
    start: "low",
    flip: flip,
    hide_thumb_until_click: CONFIG.HIDE_THUMB_UNTIL_CLICK,
    data: { screen: "practice" },
    on_finish: d => {
      const hue = 50 + d.response_t * 230;
      d.practice_ok = (hue >= 85 && hue <= 160) ? 1 : 0;
    }
  };
}

const practiceFeedback = {
  type: jsPsychHtmlButtonResponse,
  stimulus: () => {
    const last = jsPsych.data.get().filter({ screen: "practice" }).last(1).values()[0];
    const ok = last && last.practice_ok;
    return `<div class="screen-narrow" style="text-align:center;">
        <h2>${ok ? "Nice!" : "Got it"}</h2>
        <p>${ok ? "That&rsquo;s how it works." :
                 "That works too &mdash; just remember to move the slider until the picture fits the word."}</p>
        <p>In the study, the slider will change things like <b>size</b> or <b>amount</b> instead of colour.
           Look at the picture as you move the slider, and stop where the picture best fits the word.</p>
      </div>`;
  },
  choices: ["Begin the study"],
  data: { screen: "practice_feedback" }
};

/* ---------- experimental trial --------------------------------------------- */
function buildTrial(word, i, n, flip) {
  const w = CONFIG.WORDS[word];
  const scene = SCENES[w.scene];
  const anchors = scene.anchors[w.anchorSet] || {};
  return {
    type: jsPsychImageSlider,
    frames: scene.frames.map(stimURL),
    word: w.display || word,
    sentence: w.sentence,
    counter: `Word ${i + 1} of ${n}`,
    start: CONFIG.START_POSITION === "neutral" ? "random" : CONFIG.START_POSITION,
    start_frame: (CONFIG.START_POSITION === "neutral" && anchors.neutral !== undefined) ? anchors.neutral : null,
    flip: flip,
    hide_thumb_until_click: CONFIG.HIDE_THUMB_UNTIL_CLICK,
    end_labels: CONFIG.SHOW_END_LABELS ? [scene.label_low, scene.label_high] : null,
    min_rt_ms: CONFIG.MIN_TRIAL_MS,
    data: {
      screen: "trial",
      word: w.display || word,
      word_key: word,
      pair: w.pair,
      strength: w.strength,
      scene: w.scene,
      trial_index_in_block: i + 1,
      anchor_neutral_frame: anchors.neutral,
      anchor_weak_frame: anchors.weak,
      anchor_strong_frame: anchors.strong
    },
    on_finish: d => {
      const vals = scene.values;
      d.response_value = vals[d.response_frame];          // e.g. floors, lit bars, ball diameter
      d.response_unit = scene.unit;
      d.start_value = vals[d.start_frame];
      // distance (in frames) from each normed image; + = beyond it toward the high end
      ["neutral", "weak", "strong"].forEach(r => {
        if (anchors[r] !== undefined) d["diff_from_" + r] = d.response_frame - anchors[r];
      });
    }
  };
}

/* ---------- debug / no-DataPipe data screen --------------------------------- */
const dataScreen = (makeFilename) => ({
  type: jsPsychHtmlButtonResponse,
  stimulus: () => {
    const csv = jsPsych.data.get().filter({ screen: "trial" })
      .ignore(["stimulus", "path"]).csv();
    return `<div class="screen-wide" style="text-align:center;">
      <h2>(pilot mode) Data not sent to OSF</h2>
      <p class="fineprint">DataPipe isn&rsquo;t set up yet, or DEBUG is on. Trial rows are shown below;
         &ldquo;Download&rdquo; saves the full file.</p>
      <textarea readonly class="data-box">${csv.replace(/</g, "&lt;")}</textarea></div>`;
  },
  choices: ["Download full data", "Skip"],
  data: { screen: "debug_save" },
  on_finish: d => {
    if (d.response === 0) {
      try { jsPsych.data.get().localSave("csv", makeFilename()); } catch (e) { console.log(e); }
    }
  }
});

/* ---------- build & run ----------------------------------------------------- */
async function main() {
  const allWords = (HASH === "all" || getParam("all") === "1");
  const version = allWords ? 0 : await decideVersion();
  const words = jsPsych.randomization.shuffle(
    allWords ? Object.keys(CONFIG.WORDS) : CONFIG.VERSIONS[version].slice());

  let flip = false;
  if (CONFIG.COUNTERBALANCE_DIRECTION) {
    const f = getParam("flip");
    flip = (f === "1") ? true : (f === "0") ? false : Math.random() < 0.5;
  }

  jsPsych.data.addProperties({
    participant_id: participantId,
    sona_id: SONA_ID,
    session_id: SESSION_ID,
    version: version,
    slider_flipped: flip ? 1 : 0,
    study: "adj_image_slider",
    start_time: START_TIME.toISOString(),
    start_date: START_TIME.toISOString().slice(0, 10),
    browser_language: navigator.language || "",
    timezone: safeTimezone(),
    screen_w: (window.screen && window.screen.width) || "",
    screen_h: (window.screen && window.screen.height) || "",
    window_w: window.innerWidth || "",
    window_h: window.innerHeight || "",
    is_touch: (("ontouchstart" in window) || (navigator.maxTouchPoints > 0)) ? 1 : 0,
    user_agent: navigator.userAgent
  });

  const idEntry = {
    type: jsPsychSurveyText,
    preamble: `<div class="screen-narrow"><h2>Participant ID</h2>
        <p>Please enter your participant ID below. If you were not given one, enter your
           initials followed by today&rsquo;s date (e.g. <i>CN0714</i>).</p></div>`,
    questions: [{ prompt: "Participant ID:", name: "pid", required: true }],
    button_label: "Continue",
    data: { screen: "id_entry" },
    on_finish: (data) => {
      const typed = (data.response && data.response.pid ? String(data.response.pid) : "").trim();
      if (typed) participantId = typed;
      jsPsych.data.addProperties({ participant_id: participantId, sona_id: participantId });
    }
  };

  const timeline = [];
  // Preload only the first trial's scene (with a progress bar); start loading the
  // rest in the background now, while the participant reads consent and practises.
  const sceneFrames = w => SCENES[CONFIG.WORDS[w].scene].frames.map(stimURL);
  const background = [];
  words.slice(1).forEach(w => sceneFrames(w).forEach(u => { const im = new Image(); im.src = u; background.push(im); }));
  timeline.push({
    type: jsPsychPreload,
    images: sceneFrames(words[0]),
    continue_after_error: true,
    message: "Loading study&hellip;",
    error_message: "Some images did not load, but you can continue.",
    show_progress_bar: true
  });

  timeline.push(consent);
  if (!SONA_ID) timeline.push(idEntry);
  timeline.push(screener);
  timeline.push(instructions(words.length));
  timeline.push(practiceTrial(flip));
  timeline.push(practiceFeedback);
  words.forEach((w, i) => timeline.push(buildTrial(w, i, words.length, flip)));

  const makeFilename = () =>
    `${(participantId || "anon").replace(/[^A-Za-z0-9_-]/g, "")}_v${version}_${Date.now()}.csv`;

  timeline.push({
    type: jsPsychHtmlKeyboardResponse, stimulus: "", choices: "NO_KEYS",
    trial_duration: 0, on_finish: stampEndData, data: { screen: "finalize" }
  });

  if (saveConfigured && !CONFIG.DEBUG) {
    timeline.push({
      type: jsPsychPipe,
      action: "save",
      experiment_id: CONFIG.DATAPIPE_EXPERIMENT_ID,
      filename: makeFilename,
      data_string: () => jsPsych.data.get().csv(),
      data: { screen: "save" }
    });
  } else {
    timeline.push(dataScreen(makeFilename));
  }

  const creditConfigured = CONFIG.SONA.CREDIT_URL && !CONFIG.SONA.CREDIT_URL.includes("FILL_ME");
  const creditURL = creditConfigured
    ? CONFIG.SONA.CREDIT_URL.replace("[SURVEY_CODE]", encodeURIComponent(SONA_ID)) : null;

  timeline.push({
    type: jsPsychHtmlButtonResponse,
    stimulus: () => (SONA_ID && creditURL)
      ? `<div class="screen-narrow" style="text-align:center;"><h2>All done &mdash; thank you!</h2>
           <p>Your responses have been saved. Click below to return to SONA and receive your credit.
              You will be redirected automatically in a few seconds.</p></div>`
      : `<div class="screen-narrow" style="text-align:center;"><h2>All done &mdash; thank you!</h2>
           <p>Your responses have been saved. You may now close this window.</p></div>`,
    choices: (SONA_ID && creditURL) ? ["Return to SONA for credit"] : ["Finish"],
    trial_duration: (SONA_ID && creditURL) ? 6000 : null,
    data: { screen: "end" },
    on_finish: () => { if (SONA_ID && creditURL) window.location.href = creditURL; }
  });

  jsPsych.run(timeline);
}

main();

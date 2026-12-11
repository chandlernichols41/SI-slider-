/* ==========================================================================
   plugin-image-slider.js  —  jsPsych 7 plugin: "move the slider until the
   picture fits the word".

   The picture is a sequence of frames (low end of the scale -> high end).
   Dragging the slider swaps frames, so the participant transforms the
   image directly and stops where they think the word applies.

   Either pass `frames` (image URLs) or `render` (a function t∈[0,1] -> HTML),
   which is used for the practice trial.
   ========================================================================== */
var jsPsychImageSlider = (function (jspsych) {
  "use strict";

  const info = {
    name: "image-slider",
    parameters: {
      frames:       { type: jspsych.ParameterType.STRING, array: true, default: null },
      render:       { type: jspsych.ParameterType.FUNCTION, default: null },
      word:         { type: jspsych.ParameterType.HTML_STRING, default: "" },
      sentence:     { type: jspsych.ParameterType.HTML_STRING, default: null },
      prompt:       { type: jspsych.ParameterType.HTML_STRING,
                      default: "Move the slider until the picture best fits the word." },
      counter:      { type: jspsych.ParameterType.HTML_STRING, default: "" },
      start:        { type: jspsych.ParameterType.STRING, default: "random" }, // "random" | "low" | "middle" | "high"
      start_frame:  { type: jspsych.ParameterType.INT, default: null },       // overrides `start` (frame index, low -> high)
      flip:         { type: jspsych.ParameterType.BOOL, default: false },       // high end on the LEFT
      hide_thumb_until_click: { type: jspsych.ParameterType.BOOL, default: false },
      end_labels:   { type: jspsych.ParameterType.STRING, array: true, default: null },
      require_movement: { type: jspsych.ParameterType.BOOL, default: true },
      min_rt_ms:    { type: jspsych.ParameterType.INT, default: 0 },
      button_label: { type: jspsych.ParameterType.STRING, default: "Continue" },
      steps:        { type: jspsych.ParameterType.INT, default: 1000 }
    }
  };

  class ImageSliderPlugin {
    constructor(jsPsych) { this.jsPsych = jsPsych; }

    trial(display_element, trial) {
      const STEPS = trial.steps;
      const useFrames = Array.isArray(trial.frames) && trial.frames.length > 0;
      const nFrames = useFrames ? trial.frames.length : 0;

      // keep decoded copies so frame swaps never flash
      const cache = useFrames ? trial.frames.map(u => { const im = new Image(); im.src = u; return im; }) : [];

      // position on the scale, 0..1, always measured low -> high
      let startT;
      if (trial.start === "low") startT = 0;
      else if (trial.start === "high") startT = 1;
      else if (trial.start === "middle") startT = 0.5;
      else startT = Math.random();
      // start on an exact frame so the first picture is a real one
      if (useFrames) startT = Math.round(startT * (nFrames - 1)) / (nFrames - 1);
      if (useFrames && trial.start_frame !== null && trial.start_frame !== undefined) {
        startT = Math.min(Math.max(trial.start_frame, 0), nFrames - 1) / (nFrames - 1);
      }

      const toSlider = t => Math.round((trial.flip ? 1 - t : t) * STEPS);
      const fromSlider = v => { const t = v / STEPS; return trial.flip ? 1 - t : t; };
      const frameOf = t => Math.round(t * (nFrames - 1));

      const labels = trial.end_labels
        ? (trial.flip ? trial.end_labels.slice().reverse() : trial.end_labels)
        : null;

      const wordLine = trial.sentence
        ? `<div class="is-sentence">${trial.sentence.replace("%w", `<b>${trial.word}</b>`)}</div>`
        : `<div class="is-word">${trial.word}</div>`;

      display_element.innerHTML = `
        <div class="is-wrap">
          ${trial.counter ? `<div class="is-counter">${trial.counter}</div>` : ""}
          ${wordLine}
          <div class="is-prompt">${trial.prompt}</div>
          <div class="is-stage" id="is-stage">
            ${useFrames ? `<img id="is-img" alt="" draggable="false">` : `<div id="is-render"></div>`}
          </div>
          <div class="is-slider-row">
            <input type="range" id="is-slider" min="0" max="${STEPS}" step="1"
                   value="${toSlider(startT)}" aria-label="Adjust the picture"
                   class="${trial.hide_thumb_until_click ? "is-hidden-thumb" : ""}">
            ${labels ? `<div class="is-labels"><span>${labels[0]}</span><span>${labels[1]}</span></div>` : ""}
          </div>
          <div class="is-hint" id="is-hint">${trial.require_movement ? "Move the slider to continue." : "&nbsp;"}</div>
          <button class="jspsych-btn is-continue" id="is-continue" ${trial.require_movement ? "disabled" : ""}>${trial.button_label}</button>
        </div>`;

      const slider = display_element.querySelector("#is-slider");
      const btn = display_element.querySelector("#is-continue");
      const hint = display_element.querySelector("#is-hint");
      const img = display_element.querySelector("#is-img");
      const rnd = display_element.querySelector("#is-render");

      let lastFrame = -1;
      const draw = t => {
        if (useFrames) {
          const f = frameOf(t);
          if (f !== lastFrame) { img.src = cache[f].src; lastFrame = f; }
        } else {
          rnd.innerHTML = trial.render(t);
        }
      };
      draw(startT);

      const t0 = performance.now();
      let firstMove = null, nChanges = 0, moved = false;
      const path = [useFrames ? frameOf(startT) : Math.round(startT * 100)];

      const onInput = () => {
        const t = fromSlider(+slider.value);
        draw(t);
        const unit = useFrames ? frameOf(t) : Math.round(t * 100);
        if (unit !== path[path.length - 1]) { path.push(unit); nChanges++; }
        if (!moved) {
          moved = true;
          firstMove = Math.round(performance.now() - t0);
          slider.classList.remove("is-hidden-thumb");
          btn.disabled = false;
          hint.innerHTML = "When the picture fits the word, click Continue.";
        }
      };
      slider.addEventListener("input", onInput);
      slider.addEventListener("pointerdown", () => slider.classList.remove("is-hidden-thumb"));

      btn.addEventListener("click", () => {
        const rt = Math.round(performance.now() - t0);
        if (rt < trial.min_rt_ms) {
          hint.innerHTML = "Please take a moment to look at the picture before continuing.";
          return;
        }
        const t = fromSlider(+slider.value);
        const data = {
          rt: rt,
          first_move_rt: firstMove,
          response_t: Math.round(t * 1000) / 1000,          // 0 = low end, 1 = high end
          start_t: Math.round(startT * 1000) / 1000,
          flipped: trial.flip ? 1 : 0,
          n_changes: nChanges,
          path: path.join(";")
        };
        if (useFrames) {
          data.response_frame = frameOf(t);
          data.start_frame = frameOf(startT);
          data.n_frames = nFrames;
        }
        display_element.innerHTML = "";
        this.jsPsych.finishTrial(data);
      });
    }
  }
  ImageSliderPlugin.info = info;
  return ImageSliderPlugin;
})(jsPsychModule);

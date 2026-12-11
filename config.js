/* ==========================================================================
   config.js  —  the ONE file you edit to deploy the slider study.
   Values marked FILL_ME must be set before running it through SONA.
   ========================================================================== */
const CONFIG = {

  /* --- DataPipe / OSF -----------------------------------------------------
     Make a NEW experiment at https://pipe.jspsych.org (linked to an OSF
     component), turn on data collection and condition assignment, set
     "Number of conditions" = NUM_VERSIONS, and paste its ID here.          */
  DATAPIPE_EXPERIMENT_ID: "FILL_ME",

  /* true = never send to OSF; show the data at the end instead (for piloting). */
  DEBUG: false,

  /* --- SONA credit --------------------------------------------------------
     From the SONA study page ("Website" / completion URL). Copy it exactly but
     put the literal token [SURVEY_CODE] where the participant's code goes.
     In SONA, set the study URL to
        https://chandlernichols41.github.io/slider-study/study.html?id=%SURVEY_CODE%   */
  SONA: {
    CREDIT_URL: "https://uscpsychology.sona-systems.com/webstudy_credit.aspx?experiment_id=FILL_ME&credit_token=FILL_ME&survey_code=[SURVEY_CODE]",
  },

  CONTACT_EMAIL: "cn35@email.sc.edu",

  /* Where the frame folders live, relative to study.html (trailing slash). */
  STIM_BASE: "stimuli/",

  /* --- Slider behaviour ---------------------------------------------------- */
  // "neutral" = every trial opens on the neutral (normed) image for that scene.
  // Other options: "random" | "low" | "middle" | "high"
  START_POSITION: "neutral",
  // Reverse the slider for half the participants (high end on the LEFT) so a
  // left/right bias can't masquerade as a scale effect. Assigned once per person.
  COUNTERBALANCE_DIRECTION: true,
  HIDE_THUMB_UNTIL_CLICK: false,   // true = no visible handle until they touch the slider
  SHOW_END_LABELS: false,          // endpoint words (e.g. "smallest"/"largest") under the slider
  MIN_TRIAL_MS: 1500,              // block Continue for clicks faster than this

  /* --- Words ----------------------------------------------------------------
     key:       unique id for the word (used in versions and the data)
     display:   the word participants see (defaults to the key)
     scene:     which frame sequence (see scenes.js)
     anchorSet: which normed image triple to record anchors from (scenes.js)
     sentence:  optional context frame; %w is replaced by the word. null = word alone */
  WORDS: {
    loud:        { scene: "volume",      pair: "loud_deafening",           strength: "weak",   anchorSet: "loud" },
    deafening:   { scene: "volume",      pair: "loud_deafening",           strength: "strong", anchorSet: "loud" },
    quiet:       { scene: "volume",      pair: "quiet_inaudible",          strength: "weak",   anchorSet: "quiet" },
    inaudible:   { scene: "volume",      pair: "quiet_inaudible",          strength: "strong", anchorSet: "quiet" },
    small:       { scene: "baseball",    pair: "small_tiny",               strength: "weak",   anchorSet: "small" },
    tiny:        { scene: "baseball",    pair: "small_tiny",               strength: "strong", anchorSet: "small" },
    big:         { scene: "basketball",  pair: "big_enormous",             strength: "weak",   anchorSet: "big" },
    enormous:    { scene: "basketball",  pair: "big_enormous",             strength: "strong", anchorSet: "big" },
    large:       { scene: "building",    pair: "large_gigantic",           strength: "weak",   anchorSet: "large" },
    gigantic:    { scene: "building",    pair: "large_gigantic",           strength: "strong", anchorSet: "large" },
    cool:        { scene: "thermometer", pair: "cool_cold",                strength: "weak",   anchorSet: "cool" },
    cold:        { scene: "thermometer", pair: "cool_cold",                strength: "strong", anchorSet: "cool" },
    warm:        { scene: "mug",         pair: "warm_hot",                 strength: "weak",   anchorSet: "warm" },
    hot_mug:     { scene: "mug",         pair: "warm_hot",                 strength: "strong", anchorSet: "warm", display: "hot" },
    hot_pan:     { scene: "pan",         pair: "hot_scalding",             strength: "weak",   anchorSet: "hot",  display: "hot" },
    scalding:    { scene: "pan",         pair: "hot_scalding",             strength: "strong", anchorSet: "hot" },
    bright:      { scene: "bulb",        pair: "bright_blinding",          strength: "weak",   anchorSet: "bright" },
    blinding:    { scene: "bulb",        pair: "bright_blinding",          strength: "strong", anchorSet: "bright" },
    transparent: { scene: "glass",       pair: "transparent_crystalclear", strength: "weak",   anchorSet: "transparent" },
    crystal_clear: { scene: "glass",     pair: "transparent_crystalclear", strength: "strong", anchorSet: "transparent", display: "crystal-clear" },
    askew:       { scene: "pole",        pair: "askew_bent",               strength: "weak",   anchorSet: "askew" },
    bent:        { scene: "pole",        pair: "askew_bent",               strength: "strong", anchorSet: "askew" },
    dirty:       { scene: "river",       pair: "dirty_filthy",             strength: "weak",   anchorSet: "dirty" },
    filthy:      { scene: "river",       pair: "dirty_filthy",             strength: "strong", anchorSet: "dirty" },
    damp:        { scene: "carpet",      pair: "damp_wet",                 strength: "weak",   anchorSet: "damp" },
    wet:         { scene: "carpet",      pair: "damp_wet",                 strength: "strong", anchorSet: "damp" },
  },

  /* --- Versions ------------------------------------------------------------
     Each participant sees each of the 12 scenes ONCE, so they never compare two
     words on the same picture (no within-person contrast set). Every version
     has 6 weak + 6 strong words, and across the 4 versions every word appears
     twice (the four volume words once each).                                  */
  NUM_VERSIONS: 4,
  VERSIONS: {
    1: ["loud", "small", "enormous", "large", "cold", "warm", "scalding", "bright", "transparent", "bent", "filthy", "wet"],
    2: ["deafening", "tiny", "big", "gigantic", "cool", "hot_mug", "hot_pan", "blinding", "crystal_clear", "askew", "dirty", "damp"],
    3: ["quiet", "tiny", "big", "gigantic", "cool", "hot_mug", "hot_pan", "bright", "transparent", "bent", "filthy", "wet"],
    4: ["inaudible", "small", "enormous", "large", "cold", "warm", "scalding", "blinding", "crystal_clear", "askew", "dirty", "damp"],
  },
  VERSION_POOL: [1, 2, 3, 4],
};

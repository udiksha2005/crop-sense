// tests/test_frontend_render.js
/**
 * Headless Unit Test Suite for frontend/script/home.js
 * Validates:
 * 1. escapeHtml safety against XSS attacks.
 * 2. safeUrl protocol enforcement (permits http/https, blocks javascript:).
 * 3. Accurate rendering across all 4 guidance categories:
 *    - healthy (maintenance notice, no chemical treatments, disclaimer present)
 *    - post_harvest_rotten (food safety warning, not foliar disease, no chemical treatments)
 *    - verified_disease (authoritative sources, chemical safety caveats when verified)
 *    - unverified (KVK next steps, chemical treatments strictly omitted)
 * 4. Fallback rendering when structured_guidance is null or malformed.
 * 5. Low-confidence handling (< 60%).
 */

const assert = require("assert");
const {
  escapeHtml,
  safeUrl,
  renderPredictionResult,
  renderHistoryList,
  filterSupportedCrops,
  renderSupportedCrops,
  formatTimestamp,
  getCropGlyph,
  getLanguage,
  setLanguage,
  translateCrop,
  translateDisease,
  updateStaticText,
  CROP_TRANSLATIONS,
  DISEASE_TRANSLATIONS,
  I18N,
  resolveBackendUrl,
  BACKEND_URL
} = require("../frontend/script/home.js");

console.log("======================================================================");
console.log("Running Frontend Render & Safety Gate Test Suite");
console.log("======================================================================");

// ---------------- 1. XSS ESCAPING TESTS ----------------
console.log("Test 1: Testing HTML escaping...");
assert.strictEqual(escapeHtml("<script>alert('XSS')</script>"), "&lt;script&gt;alert(&#039;XSS&#039;)&lt;/script&gt;");
assert.strictEqual(escapeHtml('Hello & "World"'), "Hello &amp; &quot;World&quot;");
assert.strictEqual(escapeHtml(null), "");
assert.strictEqual(escapeHtml(undefined), "");
assert.strictEqual(escapeHtml(123), "123");
console.log("  [PASS] HTML escaping verified.");

// ---------------- 2. URL PROTOCOL TESTS ----------------
console.log("Test 2: Testing URL safety gating...");
assert.strictEqual(safeUrl("https://icar.org.in"), "https://icar.org.in");
assert.strictEqual(safeUrl("http://agritech.tnau.ac.in"), "http://agritech.tnau.ac.in");
assert.strictEqual(safeUrl("javascript:alert(1)"), null);
assert.strictEqual(safeUrl("data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg=="), null);
assert.strictEqual(safeUrl("vbscript:msgbox"), null);
assert.strictEqual(safeUrl(""), null);
assert.strictEqual(safeUrl(null), null);
console.log("  [PASS] URL safety gating verified.");

// ---------------- 3. CATEGORY: HEALTHY CROP ----------------
console.log("Test 3: Testing Healthy Crop UI rendering...");
const healthyData = {
  plant: "Rice",
  health_status: "Healthy",
  disease: "None",
  confidence: 94.2,
  solution: "No visible foliar disease identified. Maintain standing water depth (2-5 cm). Note: This assessment does not guarantee complete freedom from pathogens.",
  top_predictions: [
    { label: "Rice___Healthy", confidence: 94.2 },
    { label: "Rice__brown_spot", confidence: 3.1 }
  ],
  structured_guidance: {
    category: "healthy",
    condition: "Healthy Foliage (No Visible Disease)",
    crop: "Rice",
    symptoms_and_cause: "No foliar disease symptoms observed.",
    immediate_actions: ["Continue regular crop scouting.", "Inspect lower canopy."],
    prevention_guidance: ["Maintain balanced NPK.", "Ensure proper drainage."],
    biological_management: null,
    chemical_guidance: null,
    sources: [{ title: "ICAR Good Agricultural Practices", url: "https://icar.org.in" }],
    verification_date: "2025-10",
    limitations: "Note: This assessment is based on visible foliage and does not guarantee the plant is completely disease-free.",
    is_verified: true
  }
};

const healthyHtml = renderPredictionResult(healthyData);
assert(healthyHtml.includes("Healthy Crop"), "Healthy result must show Healthy Crop badge.");
assert(healthyHtml.includes("Maintenance Guidance"), "Healthy result must show Maintenance Guidance badge.");
assert(healthyHtml.includes("does not guarantee"), "Healthy result must display non-prescriptive disclaimer.");
assert(!healthyHtml.includes("Chemical Treatment &amp; Safety Caveats"), "Healthy crop must NEVER show chemical treatment section.");
assert(healthyHtml.includes("ICAR Good Agricultural Practices"), "Healthy result must show GAP source.");
console.log("  [PASS] Healthy crop category verified.");

// ---------------- 4. CATEGORY: POST-HARVEST ROTTEN PRODUCE ----------------
console.log("Test 4: Testing Post-Harvest Rotten Produce UI rendering...");
const rottenData = {
  plant: "Tomato",
  health_status: "Diseased",
  disease: "Rotten",
  confidence: 91.5,
  solution: "Post-harvest produce rot or decay. Segregate and discard immediately. Do NOT consume spoiled produce.",
  top_predictions: [
    { label: "Tomato__Rotten", confidence: 91.5 }
  ],
  structured_guidance: {
    category: "post_harvest_rotten",
    condition: "Post-Harvest Produce Decay",
    crop: "Tomato",
    symptoms_and_cause: "Post-harvest fungal or bacterial decay and spoilage on harvested produce. Not a treatable foliar crop infection.",
    immediate_actions: [
      "Segregate and discard spoiled produce immediately to prevent cross-contamination.",
      "Do NOT consume spoiled produce; fungal mycotoxins cannot be made safe by cooking."
    ],
    prevention_guidance: [
      "Store produce in clean, dry, well-ventilated, temperature-appropriate facilities.",
      "Handle produce gently during harvesting and transit to avoid bruises."
    ],
    biological_management: null,
    chemical_guidance: null,
    sources: [{ title: "FAO Post-Harvest Quality & Food Safety Guidelines", url: "https://www.fao.org" }],
    verification_date: "2025-10",
    limitations: "Applies strictly to post-harvest harvested produce; spoiled produce cannot be restored.",
    is_verified: true
  }
};

const rottenHtml = renderPredictionResult(rottenData);
assert(rottenHtml.includes("Produce Spoilage"), "Rotten result must display Produce Spoilage badge.");
assert(rottenHtml.includes("Food Safety Advisory"), "Rotten result must display Food Safety Advisory badge.");
assert(rottenHtml.includes("NOT a manageable foliar leaf disease"), "Rotten produce must explicitly distinguish post-harvest spoilage from leaf disease.");
assert(rottenHtml.includes("Do NOT consume"), "Rotten produce must warn against consumption.");
assert(!rottenHtml.includes("Chemical Treatment &amp; Safety Caveats"), "Rotten produce must NEVER recommend chemical sprays.");
console.log("  [PASS] Post-harvest rotten produce category verified.");

// ---------------- 5. CATEGORY: VERIFIED DISEASE ----------------
console.log("Test 5: Testing Verified Disease UI rendering with Chemical Safety Gate...");
const verifiedData = {
  plant: "Rice",
  health_status: "Diseased",
  disease: "Leaf Blast",
  confidence: 88.7,
  solution: "Cultural: Halt top-dressing of nitrogen. Chemical: Tricyclazole 75 WP (0.6g/L). Source: ICAR-NRRI Cuttack.",
  top_predictions: [
    { label: "Rice___Leaf_Blast", confidence: 88.7 },
    { label: "Rice___Brown_Spot", confidence: 8.2 }
  ],
  structured_guidance: {
    category: "verified_disease",
    condition: "Leaf Blast (Magnaporthe oryzae)",
    crop: "Rice",
    symptoms_and_cause: "Spindle-shaped lesions with grayish-white centers and brownish borders on leaf blades.",
    immediate_actions: ["Immediately suspend top-dressing of nitrogen fertilizer."],
    prevention_guidance: ["Plant blast-tolerant certified varieties."],
    biological_management: ["Foliar spray of Pseudomonas fluorescens (0.2%)."],
    chemical_guidance: ["Spray Tricyclazole 75 WP (0.6g/L) or Isoprothiolane 40 EC (1.5mL/L) at first symptom appearance."],
    sources: [
      { title: "ICAR-NRRI Cuttack Blast Protocol", url: "https://icar-nrri.gov.in" },
      { title: "IRRI Rice Knowledge Bank: Blast", url: "http://www.knowledgebank.irri.org" }
    ],
    verification_date: "2025-10",
    limitations: "National/tropical rice growing zones. Apply according to local economic threshold.",
    is_verified: true
  }
};

const verifiedHtml = renderPredictionResult(verifiedData);
assert(verifiedHtml.includes("Identified Crop Disease"), "Verified disease must display Crop Disease badge.");
assert(verifiedHtml.includes("Verified Agricultural Guidance"), "Verified disease must display Verified badge.");
assert(verifiedHtml.includes("Chemical Treatment &amp; Safety Caveats"), "Verified disease with verified chemical guidance must show Chemical section.");
assert(verifiedHtml.includes("Mandatory Pesticide Safety &amp; Legal Compliance"), "Chemical section must include statutory pesticide safety warnings.");
assert(verifiedHtml.includes("DPPQS / CIBRC"), "Chemical section must cite regulatory authority.");
assert(verifiedHtml.includes("target=\"_blank\" rel=\"noopener noreferrer\""), "Source link must open safely in new window.");
assert(verifiedHtml.includes("https://icar-nrri.gov.in"), "Source link URL must be rendered.");
console.log("  [PASS] Verified disease category verified.");

// ---------------- 6. CATEGORY: UNVERIFIED DISEASE ----------------
console.log("Test 6: Testing Unverified Disease UI rendering...");
const unverifiedData = {
  plant: "Cassava",
  health_status: "Diseased",
  disease: "brown streak disease",
  confidence: 76.4,
  solution: "No solution available for this disease yet.",
  top_predictions: [
    { label: "Cassava__brown_streak_disease", confidence: 76.4 }
  ],
  structured_guidance: {
    category: "unverified",
    condition: "Brown streak disease",
    crop: "Cassava",
    symptoms_and_cause: null,
    immediate_actions: ["Isolate symptomatic plant parts."],
    prevention_guidance: ["Maintain general field sanitation."],
    biological_management: null,
    chemical_guidance: null,
    sources: [],
    verification_date: null,
    limitations: "Guidance for this specific condition has not yet been verified with authoritative sources.",
    is_verified: false
  }
};

const unverifiedHtml = renderPredictionResult(unverifiedData);
assert(unverifiedHtml.includes("Unverified Condition"), "Unverified result must display Unverified Condition badge.");
assert(unverifiedHtml.includes("Expert Consultation Required"), "Unverified result must display Expert Consultation Required badge.");
assert(unverifiedHtml.includes("Krishi Vigyan Kendra (KVK)"), "Unverified result must recommend KVK / Extension consultation.");
assert(!unverifiedHtml.includes("Chemical Treatment &amp; Safety Caveats"), "Unverified condition must NEVER show chemical treatment section.");
console.log("  [PASS] Unverified disease category verified.");

// ---------------- 7. MISSING OR MALFORMED STRUCTURED GUIDANCE ----------------
console.log("Test 7: Testing Missing / Malformed Structured Guidance fallback...");
const missingSgData = {
  plant: "Wheat",
  health_status: "Diseased",
  disease: "Rust",
  confidence: 82.0,
  solution: "Apply recommended rust fungicide.",
  top_predictions: [{ label: "Wheat___Brown_Rust", confidence: 82.0 }],
  structured_guidance: null
};

const fallbackHtml = renderPredictionResult(missingSgData);
assert(fallbackHtml.includes("Diagnosis Summary"), "Fallback result must render cleanly.");
assert(fallbackHtml.includes("Wheat — Rust"), "Fallback result must display plant and disease.");
assert(fallbackHtml.includes("Apply recommended rust fungicide."), "Fallback result must show solution string.");
console.log("  [PASS] Missing structured_guidance fallback verified.");

// ---------------- 8. LOW CONFIDENCE HANDLING ----------------
console.log("Test 8: Testing Low Confidence (< 60%) handling...");
const lowConfData = {
  plant: "Unknown",
  health_status: "Unknown",
  disease: "Not detected",
  confidence: 34.5,
  solution: "⚠️ Plant not recognized. Please upload a clearer crop image.",
  top_predictions: [{ label: "Apple__scab", confidence: 34.5 }],
  structured_guidance: null
};

const lowConfHtml = renderPredictionResult(lowConfData);
assert(lowConfHtml.includes("Plant Not Recognized"), "Low confidence must render Plant Not Recognized banner.");
assert(lowConfHtml.includes("Photography Tips for Accurate Diagnosis"), "Low confidence must provide photography guidance.");
console.log("  [PASS] Low confidence handling verified.");

// ---------------- 9. XSS INJECTION RESISTANCE ----------------
console.log("Test 9: Testing XSS Injection Resistance in API payloads...");
const xssData = {
  plant: "<script>alert('pwned')</script>",
  health_status: "Diseased",
  disease: "<img src=x onerror=alert(1)>",
  confidence: 85.0,
  solution: "<b>Bold</b> & <script>dangerous()</script>",
  top_predictions: [],
  structured_guidance: {
    category: "verified_disease",
    condition: "Injection<script>",
    crop: "Poison<img src=x>",
    symptoms_and_cause: "Malicious<svg onload=alert(1)>",
    immediate_actions: ["Action<script>alert(1)</script>"],
    prevention_guidance: ["Prevention<iframe src='bad.com'>"],
    biological_management: null,
    chemical_guidance: null,
    sources: [
      { title: "Bad Source<script>", url: "javascript:alert('xss')" } // Invalid protocol
    ],
    verification_date: "2025-10",
    limitations: "Limit<script>",
    is_verified: true
  }
};

const xssHtml = renderPredictionResult(xssData);
assert(!xssHtml.includes("<script>"), "Raw <script> tags must NEVER exist in output HTML.");
assert(!xssHtml.includes("<img src=x onerror=alert(1)>"), "Raw malicious <img> tags must NEVER exist in output HTML.");
assert(!xssHtml.includes("<svg onload=alert(1)>"), "Raw <svg onload> tags must NEVER exist in output HTML.");
assert(!xssHtml.includes("href=\"javascript:"), "javascript: URIs must NEVER be rendered into href attributes.");
assert(xssHtml.includes("&lt;script&gt;"), "Malicious script tags must be safely escaped.");
console.log("  [PASS] XSS injection resistance verified.");

// ---------------- 10. MALFORMED SOURCES AND TOP_PREDICTIONS DEFENSE ----------------
console.log("Test 10: Testing defensive handling of malformed sources and top_predictions...");
const malformedData = {
  plant: "Rice",
  health_status: "Diseased",
  disease: "Brown Spot",
  confidence: 89.0,
  solution: "Standard cultural advice.",
  top_predictions: [
    null,
    undefined,
    "InvalidStringEntry",
    12345,
    { label: "Valid_Predicted_Class", confidence: 89.0 }
  ],
  structured_guidance: {
    category: "verified_disease",
    condition: "Brown Spot (Bipolaris oryzae)",
    crop: "Rice",
    symptoms_and_cause: "Lesions on leaves.",
    immediate_actions: ["Scout field."],
    prevention_guidance: ["Balanced NPK."],
    biological_management: null,
    chemical_guidance: ["Spray recommended fungicide."],
    sources: [
      null,
      undefined,
      "https://direct-url-string.org",
      { title: "Standard Object Source", url: "https://icar.gov.in" },
      { title: "Source Without URL", url: null },
      { title: null, url: "https://anonymous-source.gov" }
    ],
    verification_date: "2025-10",
    limitations: "Standard limits.",
    is_verified: true
  }
};

let malformedHtml = "";
assert.doesNotThrow(() => {
  malformedHtml = renderPredictionResult(malformedData);
}, "Rendering must never throw on null/malformed sources or top_predictions.");

assert(malformedHtml.includes("Valid Predicted Class"), "Valid prediction entries must still render.");
assert(malformedHtml.includes("https://icar.gov.in"), "Valid source object must render.");
assert(malformedHtml.includes("https://direct-url-string.org"), "String URL source must render safely.");
assert(malformedHtml.includes("Source Without URL"), "Source without URL must render title text.");
console.log("  [PASS] Defensive handling for malformed sources and top_predictions verified.");

// ---------------- 11. ACCORDION TOGGLE CONTROLS TEST ----------------
console.log("Test 11: Testing accordion toggle control synchronization...");
const mockContainer = {
  elements: {},
  querySelector(sel) {
    if (sel === "#toggleAllAccordions" || sel === "#toggleAccordionsBtn") {
      return this.toggleBtn;
    }
    return null;
  },
  querySelectorAll(sel) {
    if (sel === ".guidance-accordion") {
      return this.accordions;
    }
    return [];
  }
};

const listeners = {};
mockContainer.toggleBtn = {
  textContent: "Toggle All",
  attrs: {},
  setAttribute(k, v) { this.attrs[k] = v; },
  addEventListener(evt, fn) { listeners[evt] = fn; },
  click() { if (listeners["click"]) listeners["click"](); }
};

const accListeners = [];
mockContainer.accordions = [
  { open: false, addEventListener(evt, fn) { accListeners.push(fn); } },
  { open: true, addEventListener(evt, fn) { accListeners.push(fn); } }
];

const { initAccordionControls } = require("../frontend/script/home.js");
initAccordionControls(mockContainer);

// Initial state: not all open -> text should be "Expand All"
assert.strictEqual(mockContainer.toggleBtn.textContent, "Expand All");
assert.strictEqual(mockContainer.toggleBtn.attrs["aria-expanded"], "false");

// Click toggleBtn -> should open all
mockContainer.toggleBtn.click();
assert(mockContainer.accordions.every(a => a.open === true), "Clicking Expand All must open all accordions.");
assert.strictEqual(mockContainer.toggleBtn.textContent, "Collapse All");
assert.strictEqual(mockContainer.toggleBtn.attrs["aria-expanded"], "true");

// Simulate user manually closing one accordion -> button must update to "Expand All"
mockContainer.accordions[0].open = false;
accListeners.forEach(fn => fn());
assert.strictEqual(mockContainer.toggleBtn.textContent, "Expand All");
assert.strictEqual(mockContainer.toggleBtn.attrs["aria-expanded"], "false");

console.log("  [PASS] Accordion toggle controls and dynamic synchronization verified.");

// ---------------- 12. SAFE ABSTENTION UI RENDERING ----------------
console.log("Test 12: Testing safe abstention UI rendering for unsuitable inputs...");
const abstainedData = {
  filename: "negative_urban_object.jpg",
  plant: "Unknown",
  health_status: "Unknown",
  disease: "Not detected",
  confidence: 0.0,
  solution: "⚠️ Input image does not appear to contain crop leaf foliage. For an accurate diagnosis, please upload a clear, focused photograph of a single crop leaf taken in bright natural daylight.",
  top_predictions: [],
  healthy_probability: 0.0,
  diseased_probability: 0.0,
  structured_guidance: null,
  is_suitable: false,
  abstention_reason: "The uploaded image does not appear to contain crop leaf foliage. Please photograph a single fresh crop leaf in natural daylight."
};

const abstainedHtml = renderPredictionResult(abstainedData);
assert(abstainedHtml.includes("Image Unsuitable"), "Abstained result must show Image Unsuitable badge.");
assert(abstainedHtml.includes("Diagnosis Abstained"), "Abstained result must show Diagnosis Abstained status.");
assert(abstainedHtml.includes("Non-Foliar or Unsuitable Image"), "Abstained result must indicate non-foliar content.");
assert(abstainedHtml.includes("Assessment Note"), "Abstained result must display assessment note with reason.");
assert(abstainedHtml.includes("Take / Upload New Photo"), "Abstained result must provide retry action button.");
assert(!abstainedHtml.includes("Chemical Treatment &amp; Safety Caveats"), "Abstained result must NEVER show chemical guidance.");
assert(!abstainedHtml.includes("Northern Leaf Blight"), "Abstained result must NEVER show an out-of-domain false positive diagnosis.");
console.log("  [PASS] Safe abstention UI rendering verified.");

// ---------------- 13. CONSERVATIVE CHEMICAL GATING (CONFIDENCE < 70%) ----------------
console.log("Test 13: Testing conservative chemical treatment display gating...");
const moderateConfData = {
  plant: "Potato",
  health_status: "Diseased",
  disease: "Early Blight",
  confidence: 65.5, // Between 60% and 69.9%
  solution: "Spray chlorothalonil or mancozeb.",
  top_predictions: [{ label: "Potato__early_blight", confidence: 65.5 }],
  is_suitable: true,
  structured_guidance: {
    category: "verified_disease",
    condition: "Early Blight (Alternaria solani)",
    crop: "Potato",
    symptoms_and_cause: "Concentric rings.",
    immediate_actions: ["Remove lower infected leaves."],
    prevention_guidance: ["Rotate crops."],
    biological_management: null,
    chemical_guidance: ["Apply chlorothalonil 75 WP."],
    sources: [{ title: "Extension Guide", url: "https://extension.umn.edu" }],
    verification_date: "2025-10",
    limitations: "Standard limits.",
    is_verified: true
  }
};

const moderateHtml = renderPredictionResult(moderateConfData);
assert(!moderateHtml.includes("Chemical Treatment &amp; Safety Caveats"), "Moderate confidence (< 70%) must withhold chemical treatments in UI.");
assert(moderateHtml.includes("Preliminary Visual Assessment"), "Verified result must display Preliminary Visual Assessment.");
assert(moderateHtml.includes("Immediate Low-Risk Actions"), "Low risk actions must still appear.");
assert(moderateHtml.includes("Prevention & Cultural Care"), "Cultural care must still appear.");

// Verify high confidence (>= 70%) does show chemical treatments
moderateConfData.confidence = 78.5;
const highConfHtml = renderPredictionResult(moderateConfData);
assert(highConfHtml.includes("Chemical Treatment &amp; Safety Caveats"), "High confidence (>= 70%) on verified condition must show chemical treatments.");
console.log("  [PASS] Conservative chemical treatment display gating verified.");

// ---------------- 14. PRELIMINARY SCREENING MESSAGING ----------------
console.log("Test 14: Testing preliminary screening framing...");
assert(highConfHtml.includes("Preliminary Visual Screening &amp; Safety Notice"), "Result must frame AI output as preliminary visual screening.");
assert(highConfHtml.includes("not a confirmed clinical or laboratory diagnosis"), "Result must warn that AI is not laboratory diagnosis.");
console.log("  [PASS] Preliminary screening messaging verified.");

// ---------------- 15. EMPTY HISTORY RENDERING ----------------
console.log("Test 15: Testing empty history rendering...");
const emptyHtmlNull = renderHistoryList(null);
assert(emptyHtmlNull.includes("No Saved Predictions"), "Empty history (null) must show empty state header.");
assert(emptyHtmlNull.includes("Start New Analysis"), "Empty state must offer start analysis button.");
assert(emptyHtmlNull.includes("Abstained uploads"), "Empty state must clarify that abstained uploads are not saved as diagnoses.");

const emptyHtmlArray = renderHistoryList([]);
assert(emptyHtmlArray.includes("No Saved Predictions"), "Empty history ([]) must show empty state header.");
console.log("  [PASS] Empty history state rendering verified.");

// ---------------- 16. ONE SAVED PREDICTION RENDERING ----------------
console.log("Test 16: Testing single saved prediction rendering...");
const singleItem = [{
  id: "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  filename: "leaf_sample_01.jpg",
  crop_name: "Potato",
  disease_name: "early blight",
  confidence: 94.7,
  severity: null,
  status: "completed",
  created_at: "2026-10-17T12:00:00Z",
  has_guidance: true
}];

const singleHtml = renderHistoryList(singleItem);
assert(singleHtml.includes("Potato"), "History card must display crop name.");
assert(singleHtml.includes("Early blight"), "History card must display condition name.");
assert(singleHtml.includes("94.7%"), "History card must display confidence score.");
assert(singleHtml.includes("Visual Similarity"), "Score must be explicitly labeled as Visual Similarity.");
assert(singleHtml.includes("Preliminary Screening"), "History card must indicate Preliminary Screening.");
assert(singleHtml.includes("Structured Guidance"), "History card must indicate Structured Guidance when available.");
assert(singleHtml.includes("not diagnostic certainty"), "Score note must clarify it is not diagnostic certainty.");
assert(singleHtml.includes("leaf_sample_01.jpg"), "Expandable drawer must display analyzed filename.");
assert(singleHtml.includes("3fa85f64-5717-4562-b3fc-2c963f66afa6"), "Expandable drawer must display reference id.");
console.log("  [PASS] Single saved prediction rendering verified.");

// ---------------- 17. MULTIPLE PREDICTIONS SORTED NEWEST FIRST ----------------
console.log("Test 17: Testing multiple predictions sorted newest first...");
const multiItemsUnsorted = [
  {
    id: "older-1",
    filename: "old_photo.jpg",
    crop_name: "Apple",
    disease_name: "scab",
    confidence: 88.0,
    created_at: "2026-10-15T08:00:00Z",
    has_guidance: true
  },
  {
    id: "newest-3",
    filename: "newest_photo.jpg",
    crop_name: "Tomato",
    disease_name: "healthy",
    confidence: 96.5,
    created_at: "2026-10-17T15:30:00Z",
    has_guidance: true
  },
  {
    id: "middle-2",
    filename: "middle_photo.jpg",
    crop_name: "Rice",
    disease_name: "brown spot",
    confidence: 82.3,
    created_at: "2026-10-16T10:00:00Z",
    has_guidance: true
  }
];

const multiHtml = renderHistoryList(multiItemsUnsorted);
const posNewest = multiHtml.indexOf("newest-3");
const posMiddle = multiHtml.indexOf("middle-2");
const posOlder = multiHtml.indexOf("older-1");

assert(posNewest !== -1 && posMiddle !== -1 && posOlder !== -1, "All records must be rendered.");
assert(posNewest < posMiddle, "Newest item must appear before middle item.");
assert(posMiddle < posOlder, "Middle item must appear before older item.");
assert(multiHtml.includes("Showing 3 saved predictions (newest first)"), "Count bar must state count and ordering.");
console.log("  [PASS] Multiple predictions sorted newest first verified.");

// ---------------- 18. NULL OR MISSING OPTIONAL FIELDS ----------------
console.log("Test 18: Testing safe handling of null or missing optional fields...");
const incompleteItem = [{
  id: null,
  filename: null,
  crop_name: null,
  disease_name: null,
  confidence: null,
  severity: null,
  status: null,
  created_at: null,
  has_guidance: null
}];

const incompleteHtml = renderHistoryList(incompleteItem);
assert(incompleteHtml.includes("Unknown Crop"), "Missing crop_name must fall back to Unknown Crop.");
assert(incompleteHtml.includes("Healthy Foliage") || incompleteHtml.includes("Unspecified Condition"), "Missing disease must render safe fallback title.");
assert(incompleteHtml.includes("0.0%"), "Null confidence must render 0.0% without error.");
assert(incompleteHtml.includes("Date unknown"), "Null created_at must render Date unknown.");
assert(incompleteHtml.includes("General Advisory"), "Null has_guidance must fall back to General Advisory.");
console.log("  [PASS] Safe handling of null/missing optional fields verified.");

// ---------------- 19. NO SERVER FILESYSTEM PATH DISCLOSURE ----------------
console.log("Test 19: Testing zero server filesystem path disclosure...");
const itemWithInternalPath = [{
  id: "test-leak-guard",
  filename: "leaf.jpg",
  image_path: "C:\\Users\\example\\projects\\crop-sense\\backend\\uploads\\original\\secret.jpg",
  crop_name: "Rice",
  disease_name: "leaf blast",
  confidence: 91.2,
  created_at: "2026-10-17T12:00:00Z",
  has_guidance: true
}];

const leakTestHtml = renderHistoryList(itemWithInternalPath);
assert(!leakTestHtml.includes("C:\\Users\\"), "History HTML must NEVER disclose Windows server filesystem path.");
assert(!leakTestHtml.includes("backend\\uploads"), "History HTML must NEVER disclose internal backend upload directory.");
assert(!leakTestHtml.includes("secret.jpg"), "Internal storage filenames must not be disclosed in DOM.");
assert(!leakTestHtml.includes("<img"), "Thumbnail avatar must not generate broken or insecure <img> tags.");
console.log("  [PASS] Server filesystem path protection verified.");

// ---------------- 20. HTML INJECTION (XSS) RESISTANCE IN HISTORY ----------------
console.log("Test 20: Testing XSS injection resistance in history fields...");
const xssHistoryItem = [{
  id: '<script>alert("xss-id")</script>',
  filename: 'leaf"><img src=x onerror=alert(1)>.jpg',
  crop_name: '<b>Corn</b>',
  disease_name: '<script>evil()</script>',
  confidence: 85.0,
  created_at: '2026-10-17T12:00:00Z',
  has_guidance: false
}];

const xssHistoryHtml = renderHistoryList(xssHistoryItem);
assert(!xssHistoryHtml.includes('<script>'), "History HTML must escape <script> tags.");
assert(!xssHistoryHtml.includes('<img src='), "History HTML must escape injected <img tags.");
assert(xssHistoryHtml.includes('&lt;script&gt;'), "Injected tags must be rendered as safe escaped entities.");
assert(xssHistoryHtml.includes('&lt;img'), "Injected img tag must be rendered as safe escaped entity.");
console.log("  [PASS] XSS injection resistance in history verified.");

// ---------------- 21. DEFAULT LANGUAGE IS ENGLISH ----------------
console.log("Test 21: Testing English selected by default...");
assert.strictEqual(getLanguage(), "en", "Default language must be English ('en').");
const defaultPredHtml = renderPredictionResult(verifiedData);
assert(defaultPredHtml.includes("Visual Pattern Similarity:"), "Default result must have English label.");
assert(defaultPredHtml.includes("Identified Crop Disease"), "Default result must have English badge.");
console.log("  [PASS] English selected by default verified.");

// ---------------- 22. SWITCHING TO HINDI TRANSLATES INTERFACE ----------------
console.log("Test 22: Testing switching to Hindi translates supported elements...");
setLanguage("hi");
assert.strictEqual(getLanguage(), "hi", "Language must switch to Hindi ('hi').");
const hiPredHtml = renderPredictionResult(verifiedData, null, "hi");
assert(hiPredHtml.includes("धान / चावल (Rice)"), "Hindi result must display verified bilingual crop translation.");
assert(hiPredHtml.includes("पत्ती का झोंका रोग"), "Hindi result must display verified disease translation.");
assert(hiPredHtml.includes("दृश्य पैटर्न समानता (Visual Similarity):"), "Hindi result must display localized similarity label.");
assert(hiPredHtml.includes("पहचाना गया फसल रोग — प्रारंभिक दृश्य मूल्यांकन"), "Hindi result must display localized disease badge.");
assert(hiPredHtml.includes("प्रारंभिक दृश्य जांच और सुरक्षा सूचना"), "Hindi result must display localized preliminary screening banner.");
assert.strictEqual(I18N.hi.uploadBtnText, "तस्वीर अपलोड करें", "Upload button translation must be present.");
assert.strictEqual(I18N.hi.navAnalysisText, "पत्ती विश्लेषण", "Leaf analysis tab translation must be present.");
assert.strictEqual(I18N.hi.navHistoryText, "पूर्वानुमान इतिहास", "Prediction history tab translation must be present.");
console.log("  [PASS] Hindi translation of supported elements verified.");

// ---------------- 23. SWITCHING BACK TO ENGLISH RESTORES INTERFACE ----------------
console.log("Test 23: Testing switching back to English restores English interface...");
setLanguage("en");
assert.strictEqual(getLanguage(), "en", "Language must restore to English ('en').");
const restoredPredHtml = renderPredictionResult(verifiedData, null, "en");
assert(restoredPredHtml.includes("Rice"), "Restored result must display English crop name.");
assert(restoredPredHtml.includes("Visual Pattern Similarity:"), "Restored result must display English similarity label.");
assert(restoredPredHtml.includes("Identified Crop Disease"), "Restored result must display English badge.");
assert.strictEqual(I18N.en.uploadBtnText, "Upload Photo", "English upload button text restored.");
console.log("  [PASS] Switching back to English restored successfully.");

// ---------------- 24. LANGUAGE PERSISTENCE ACROSS SESSIONS ----------------
console.log("Test 24: Testing language selection persistence...");
const mockStore = {};
global.localStorage = {
  getItem: (k) => mockStore[k] || null,
  setItem: (k, v) => { mockStore[k] = String(v); },
  removeItem: (k) => { delete mockStore[k]; }
};

setLanguage("hi");
assert.strictEqual(global.localStorage.getItem("cropsense_lang"), "hi", "Setting Hindi must persist 'hi' to storage.");
setLanguage("en");
assert.strictEqual(global.localStorage.getItem("cropsense_lang"), "en", "Setting English must persist 'en' to storage.");

// Test fallback for invalid stored language
global.localStorage.setItem("cropsense_lang", "fr");
setLanguage("fr");
assert.strictEqual(getLanguage(), "en", "Unsupported language must safely fallback to 'en'.");

delete global.localStorage;
console.log("  [PASS] Language persistence and safe fallback verified.");

// ---------------- 25. MISSING TRANSLATIONS FALLBACK TO ORIGINAL TEXT ----------------
console.log("Test 25: Testing missing translations fall back safely to original text...");
assert.strictEqual(translateCrop("Dragonfruit", "hi"), "Dragonfruit", "Unmapped crop must fall back to original text.");
assert.strictEqual(translateDisease("Rare_Fungus_XYZ", "hi"), "Rare_Fungus_XYZ", "Unmapped disease must fall back to original text.");

const unmappedData = {
  plant: "Dragonfruit",
  disease: "Rare_Fungus_XYZ",
  confidence: 78.4,
  solution: "Prune affected leaves immediately."
};
const unmappedHtml = renderPredictionResult(unmappedData, null, "hi");
assert(unmappedHtml.includes("Dragonfruit"), "Unmapped crop in HTML must fall back to original text.");
assert(unmappedHtml.includes("Rare_Fungus_XYZ"), "Unmapped disease in HTML must fall back to original text.");
assert(unmappedHtml.includes("Prune affected leaves immediately."), "Solution must preserve original text.");
console.log("  [PASS] Missing translation fallback verified.");

// ---------------- 26. ABSTENTION & LOW-CONFIDENCE WARNINGS IN BOTH LANGUAGES ----------------
console.log("Test 26: Testing abstention & low-confidence warnings in both languages...");
// English abstention
const unsEn = renderPredictionResult({ is_suitable: false, abstention_reason: "Blurry image" }, null, "en");
assert(unsEn.includes("Image Unsuitable"), "English must show Image Unsuitable badge.");
assert(unsEn.includes("Diagnosis Abstained"), "English must show Diagnosis Abstained.");
assert(unsEn.includes("Photography Tips for Accurate Diagnosis:"), "English must show photography tips.");

// Hindi abstention
const unsHi = renderPredictionResult({ is_suitable: false, abstention_reason: "धुंधली तस्वीर" }, null, "hi");
assert(unsHi.includes("अनुपयुक्त छवि"), "Hindi must show localized unsuitable image badge.");
assert(unsHi.includes("निदान रोक दिया गया"), "Hindi must show localized abstention badge.");
assert(unsHi.includes("सटीक निदान के लिए फोटो खींचने के सुझाव:"), "Hindi must show localized photography tips.");

// Hindi low confidence
const lowHi = renderPredictionResult({ plant: "Unknown", disease: "Not detected", confidence: 35.0 }, null, "hi");
assert(lowHi.includes("फसल पहचानी नहीं गई"), "Hindi must show localized plant not recognized.");
assert(lowHi.includes("कम विश्वास"), "Hindi must show localized low confidence label.");
console.log("  [PASS] Abstention and low-confidence warnings verified in both languages.");

// ---------------- 27. CHEMICAL GUIDANCE RESTRICTIONS IN BOTH LANGUAGES ----------------
console.log("Test 27: Testing chemical guidance restrictions in both languages...");
// Healthy crop in Hindi must NEVER show chemical treatment section
const hHi = renderPredictionResult(healthyData, null, "hi");
assert(!hHi.includes("रासायनिक उपचार एवं सुरक्षा सावधानियां"), "Healthy crop must NEVER show chemical treatment in Hindi.");
assert(!hHi.includes("chemical-safety-box"), "Healthy crop must NEVER show chemical safety box.");

// Rotten produce in Hindi must NEVER show chemical treatment section
const rHi = renderPredictionResult(rottenData, null, "hi");
assert(!rHi.includes("रासायनिक उपचार एवं सुरक्षा सावधानियां"), "Rotten produce must NEVER show chemical treatment section in Hindi.");
assert(!rHi.includes("chemical-safety-box"), "Rotten produce must NEVER show chemical safety box.");

// Unverified condition in Hindi must NEVER show chemical treatment section
const unverifiedDataForChem = {
  plant: "Rice",
  disease: "Unknown_Rot",
  confidence: 85,
  structured_guidance: {
    category: "unverified",
    is_verified: false,
    chemical_guidance: ["Spray Tricyclazole"]
  }
};
const uHi = renderPredictionResult(unverifiedDataForChem, null, "hi");
assert(!uHi.includes("रासायनिक उपचार एवं सुरक्षा सावधानियां"), "Unverified condition must NEVER show chemical treatment in Hindi.");
assert(!uHi.includes("chemical-safety-box"), "Unverified condition must NEVER show chemical safety box.");

// Verified disease with low confidence (< 70%) must NOT show chemical treatments in Hindi
const lowConfVerified = { ...verifiedData, confidence: 68.0 };
const lcvHi = renderPredictionResult(lowConfVerified, null, "hi");
assert(!lcvHi.includes("रासायनिक उपचार एवं सुरक्षा सावधानियां"), "Verified disease with confidence < 70% must NOT show chemical treatments in Hindi.");
assert(!lcvHi.includes("chemical-safety-box"), "Verified disease with confidence < 70% must NOT show chemical safety box.");

// Verified disease with confidence >= 70% in Hindi shows chemical section with localized safety box
const vHi = renderPredictionResult(verifiedData, null, "hi");
assert(vHi.includes("रासायनिक उपचार एवं सुरक्षा सावधानियां"), "Verified disease >= 70% must show chemical section in Hindi.");
assert(vHi.includes("अनिवार्य कीटनाशक सुरक्षा"), "Must show localized mandatory pesticide safety compliance.");
assert(vHi.includes("Tricyclazole 75 WP (0.6g/L)"), "Exact technical chemical formulation must NOT be guessed or altered.");
console.log("  [PASS] Chemical guidance restrictions verified in both languages.");

// ---------------- 28. HISTORY CARDS RENDERING IN BOTH LANGUAGES ----------------
console.log("Test 28: Testing history cards rendering in both languages...");
// Empty history
const emptyHi = renderHistoryList([], null, "hi");
assert(emptyHi.includes("कोई सहेजा गया पूर्वानुमान नहीं"), "Empty history in Hindi must show localized title.");
assert(emptyHi.includes("नया विश्लेषण शुरू करें"), "Empty history in Hindi must show localized start button.");

// Populated history
const historyItemHi = [{
  id: "rec-test-1",
  crop_name: "Rice",
  disease_name: "Leaf Blast",
  confidence: 91.2,
  created_at: "2026-10-17T12:00:00Z",
  has_guidance: true
}];
const histHtmlHi = renderHistoryList(historyItemHi, null, "hi");
assert(histHtmlHi.includes("धान / चावल (Rice)"), "History card must display localized bilingual crop badge.");
assert(histHtmlHi.includes("पत्ती का झोंका रोग"), "History card must display localized disease name.");
assert(histHtmlHi.includes("दृश्य समानता"), "History card must display localized visual similarity.");
assert(histHtmlHi.includes("प्रारंभिक जांच (Preliminary Screening)"), "History card must display localized assessment badge.");
assert(histHtmlHi.includes("संरचित मार्गदर्शन"), "History card must display localized guidance badge.");
assert(histHtmlHi.includes("पूर्वानुमान विवरण और नोट्स"), "History card must display localized drawer title.");
assert(histHtmlHi.includes("कृषि विज्ञान केंद्र - KVK"), "History card must display localized extension advice.");
console.log("  [PASS] History cards rendering verified in both languages.");

// ---------------- 29. NULL FIELDS & API FAILURES HANDLING ----------------
console.log("Test 29: Testing safe handling of null fields and API failures in both languages...");
assert(renderPredictionResult(null, null, "en").includes("Invalid prediction response"), "Null payload in English must return error HTML without throwing.");
assert(renderPredictionResult(null, null, "hi").includes("अमान्य पूर्वानुमान"), "Null payload in Hindi must return error HTML without throwing.");
assert.doesNotThrow(() => renderHistoryList(null, null, "hi"), "Null history in Hindi must not throw.");
assert.doesNotThrow(() => renderHistoryList([null, {}], null, "hi"), "Malformed history in Hindi must not throw.");
assert.strictEqual(translateCrop(null, "hi"), "", "Null crop name must safely return empty string.");
assert.strictEqual(translateDisease(null, "hi"), "", "Null disease name must safely return empty string.");
console.log("  [PASS] Null fields and API failure resilience verified in both languages.");

// ---------------- 30. XSS INJECTION DEFENSE IN BOTH LANGUAGES ----------------
console.log("Test 30: Testing XSS injection defense in both languages...");
const xssPayload = {
  plant: "<script>alert('xss-crop')</script>",
  disease: "<img src=x onerror=alert('xss-disease')>",
  confidence: 85.0,
  solution: "<b onmouseover=evil()>Safe Guidance</b>",
  top_predictions: [
    { label: "<script>alert('top')</script>", confidence: 85.0 }
  ]
};

const xssEnHtml = renderPredictionResult(xssPayload, null, "en");
assert(!xssEnHtml.includes("<script>"), "English result must escape <script>.");
assert(!xssEnHtml.includes("<img src=x"), "English result must escape <img.");

const xssHiHtml = renderPredictionResult(xssPayload, null, "hi");
assert(!xssHiHtml.includes("<script>"), "Hindi result must escape <script>.");
assert(!xssHiHtml.includes("<img src=x"), "Hindi result must escape <img.");
assert(xssHiHtml.includes("&lt;script&gt;"), "Injected script must be encoded in Hindi result.");
console.log("  [PASS] XSS injection defense verified in both languages.");

// ---------------- 31. DYNAMIC BACKEND URL RESOLUTION CONTRACT ----------------
console.log("Test 31: Testing dynamic backend URL resolution across network topologies...");

// Case A: Explicit window override takes top priority
const mockOverride = { CROPSENSE_API_URL: "https://custom-api.example.com" };
assert.strictEqual(resolveBackendUrl(mockOverride), "https://custom-api.example.com", "Explicit CROPSENSE_API_URL must override all heuristics.");

// Case B: Unified deployment on IPv4 loopback (127.0.0.1:8000)
const mockLoopback = {
  location: { origin: "http://127.0.0.1:8000", hostname: "127.0.0.1", port: "8000", protocol: "http:" }
};
assert.strictEqual(resolveBackendUrl(mockLoopback), "http://127.0.0.1:8000", "Must preserve same-origin on 127.0.0.1:8000 to prevent IPv6 localhost mismatch.");

// Case C: Unified deployment on localhost:8000
const mockLocalhost = {
  location: { origin: "http://localhost:8000", hostname: "localhost", port: "8000", protocol: "http:" }
};
assert.strictEqual(resolveBackendUrl(mockLocalhost), "http://localhost:8000", "Must preserve same-origin on localhost:8000.");

// Case D: Custom port deployment (e.g. 8080)
const mockCustomPort = {
  location: { origin: "http://127.0.0.1:8080", hostname: "127.0.0.1", port: "8080", protocol: "http:" }
};
assert.strictEqual(resolveBackendUrl(mockCustomPort), "http://127.0.0.1:8080", "Must dynamically match custom server ports.");

// Case E: Production cloud HTTPS deployment
const mockCloud = {
  location: { origin: "https://cropsense.onrender.com", hostname: "cropsense.onrender.com", port: "", protocol: "https:" }
};
assert.strictEqual(resolveBackendUrl(mockCloud), "https://cropsense.onrender.com", "Must preserve cloud HTTPS origin.");

// Case F: Separate frontend dev server on port 5500 (Live Server)
const mockLiveServer = {
  location: { origin: "http://127.0.0.1:5500", hostname: "127.0.0.1", port: "5500", protocol: "http:" }
};
assert.strictEqual(resolveBackendUrl(mockLiveServer), "http://127.0.0.1:8000", "Frontend on dev port 5500 must target backend port 8000 with matching host.");

// Case G: Separate frontend dev server on port 3000 (React / dev server)
const mockDevServer = {
  location: { origin: "http://localhost:3000", hostname: "localhost", port: "3000", protocol: "http:" }
};
assert.strictEqual(resolveBackendUrl(mockDevServer), "http://localhost:8000", "Frontend on dev port 3000 must target backend port 8000.");

// Case H: Non-HTTP protocol (e.g. file:// or headless Node)
const mockFile = {
  location: { origin: "null", hostname: "", port: "", protocol: "file:" }
};
assert.strictEqual(resolveBackendUrl(mockFile), "http://localhost:8000", "Non-HTTP protocol must fall back safely to http://localhost:8000.");
assert.strictEqual(resolveBackendUrl(null), "http://localhost:8000", "Null window must fall back safely to http://localhost:8000.");

console.log("  [PASS] Dynamic backend URL resolution verified across all network topologies.");

// ---------------- 32-36. SUPPORTED CROPS & DISEASES CATALOG TESTS ----------------
const mockCatalog = {
  raw_class_count: 134,
  canonical_class_count: 108,
  duplicate_alias_pairs_count: 26,
  crop_count: 27,
  crops: [
    {
      crop: "Corn",
      canonical_count: 2,
      raw_count: 4,
      conditions: [
        { canonical_label: "Corn__healthy", condition: "healthy", is_healthy: true, is_rotten: false, aliases: ["Corn___Healthy"] },
        { canonical_label: "Corn__common_rust", condition: "common rust", is_healthy: false, is_rotten: false, aliases: ["Corn___Common_Rust"] }
      ]
    },
    {
      crop: "Tomato",
      canonical_count: 1,
      raw_count: 2,
      conditions: [
        { canonical_label: "Tomato__early_blight", condition: "early blight", is_healthy: false, is_rotten: false, aliases: ["Tomato_Early_blight"] }
      ]
    }
  ]
};

console.log("Test 32: Testing Supported Crops summary stats rendering...");
const statsOut = renderSupportedCrops(mockCatalog, null, "en", "", false, null);
assert.ok(statsOut.statsHTML.includes(">27<"), "Must display crop count 27.");
assert.ok(statsOut.statsHTML.includes(">108<"), "Must display canonical class count 108.");
assert.ok(statsOut.statsHTML.includes(">134<"), "Must display raw class count 134.");
assert.ok(statsOut.statsHTML.includes(">26<"), "Must display merged duplicate alias pair count 26.");
console.log("  [PASS] Supported Crops summary counts verified.");

console.log("Test 33: Testing duplicate alias grouping display...");
assert.ok(statsOut.listHTML.includes("Corn___Common_Rust"), "Must show merged duplicate alias Corn___Common_Rust.");
assert.ok(statsOut.listHTML.includes("4 raw"), "Must show raw class count alongside canonical count when aliases are merged.");
assert.ok(!statsOut.listHTML.includes(" open>"), "Accordions should start collapsed when not searching or expanded.");
console.log("  [PASS] Duplicate alias grouping display verified.");

console.log("Test 34: Testing Supported Crops search filtering (EN, HI, alias) and auto-expand...");
const byCrop = filterSupportedCrops(mockCatalog.crops, "tomato", "en");
assert.strictEqual(byCrop.length, 1);
assert.strictEqual(byCrop[0].crop, "Tomato");
const byAlias = filterSupportedCrops(mockCatalog.crops, "Corn___Common_Rust", "en");
assert.strictEqual(byAlias.length, 1);
assert.strictEqual(byAlias[0].conditions.length, 1);
const byHindi = filterSupportedCrops(mockCatalog.crops, "टमाटर", "hi");
assert.strictEqual(byHindi.length, 1);
assert.strictEqual(byHindi[0].crop, "Tomato");
const expandedSearch = renderSupportedCrops(mockCatalog, null, "en", "blight", false, null);
assert.strictEqual(expandedSearch.matchCount, 1);
assert.ok(expandedSearch.listHTML.includes(" open>"), "Matching accordions must auto-open when searching.");
const emptySearch = renderSupportedCrops(mockCatalog, null, "en", "nonexistent_crop_xyz", false, null);
assert.strictEqual(emptySearch.matchCount, 0);
assert.ok(emptySearch.listHTML.includes(I18N.en.noMatchingCrops));
console.log("  [PASS] Supported Crops search & auto-expand verified.");

console.log("Test 35: Testing Supported Crops EN/HI translations, guide & disclaimer...");
assert.ok(I18N.en.supportedDisclaimerHtml.toLowerCase().includes("preliminary screening"));
assert.ok(I18N.en.guideRejectItemsHtml.toLowerCase().includes("human faces"));
assert.ok(I18N.en.guideRejectItemsHtml.toLowerCase().includes("flowers"));
assert.ok(I18N.en.guideRejectItemsHtml.toLowerCase().includes("fruits"));
assert.ok(I18N.hi.supportedDisclaimerHtml.includes("प्रारंभिक जांच"));
assert.ok(I18N.hi.guideRejectItemsHtml.includes("मानव चेहरे"));
assert.ok(I18N.hi.guideRejectItemsHtml.includes("फूल और फल"));
const hiCatalog = renderSupportedCrops(mockCatalog, null, "hi", "", true, null);
assert.ok(hiCatalog.listHTML.includes("टमाटर (Tomato)"), "Hindi catalog view must translate crop labels.");
assert.ok(hiCatalog.listHTML.includes(I18N.hi.aliasMergedLabel), "Hindi catalog view must translate alias label.");
assert.ok(hiCatalog.statsHTML.includes(I18N.hi.statCanonical), "Hindi catalog stats must be translated.");
console.log("  [PASS] Supported Crops bilingual EN/HI content verified.");

console.log("Test 36: Testing XSS escaping on Supported Crops catalog entries...");
const xssCatalog = {
  raw_class_count: 1,
  canonical_class_count: 1,
  duplicate_alias_pairs_count: 0,
  crop_count: 1,
  crops: [{
    crop: "<img src=x onerror=alert(1)>",
    canonical_count: 1,
    raw_count: 2,
    conditions: [{
      canonical_label: "x__y",
      condition: "<script>alert(2)</script>",
      is_healthy: false,
      is_rotten: false,
      aliases: ["<svg onload=alert(3)>"]
    }]
  }]
};
const xssOut = renderSupportedCrops(xssCatalog, null, "en", "", true, null);
assert.ok(!xssOut.listHTML.includes("<script>"), "Must escape script tags.");
assert.ok(!xssOut.listHTML.includes("<img src=x"), "Must escape img tags.");
assert.ok(!xssOut.listHTML.includes("<svg onload"), "Must escape svg tags.");
console.log("  [PASS] XSS escaping on Supported Crops verified.");

console.log("======================================================================");
console.log("ALL FRONTEND RENDER & I18N TESTS PASSED SUCCESSFULLY (36/36)");
console.log("======================================================================");



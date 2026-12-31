// frontend/script/home.js
// ---------------- DOM ELEMENTS (Browser Guarded) ----------------
const fileInput = typeof document !== "undefined" ? document.getElementById("fileInput") : null;
const preview = typeof document !== "undefined" ? document.getElementById("preview") : null;
const resultBox = typeof document !== "undefined" ? document.getElementById("result") : null;

const uploadOptions = typeof document !== "undefined" ? document.getElementById("uploadOptions") : null;
const openUploadOptions = typeof document !== "undefined" ? document.getElementById("openUploadOptions") : null;

const capturePhotoBtn = typeof document !== "undefined" ? document.getElementById("capturePhotoBtn") : null;
const chooseFileBtn = typeof document !== "undefined" ? document.getElementById("chooseFileBtn") : null;
const analyseBtn = typeof document !== "undefined" ? document.getElementById("analyseBtn") : null;

const cameraStream = typeof document !== "undefined" ? document.getElementById("cameraStream") : null;
const takePhotoBtn = typeof document !== "undefined" ? document.getElementById("takePhotoBtn") : null;

// History & Navigation DOM Elements
const navAnalysisBtn = typeof document !== "undefined" ? document.getElementById("navAnalysisBtn") : null;
const navSupportedBtn = typeof document !== "undefined" ? document.getElementById("navSupportedBtn") : null;
const navHistoryBtn = typeof document !== "undefined" ? document.getElementById("navHistoryBtn") : null;
const analysisSection = typeof document !== "undefined" ? document.getElementById("analysisSection") : null;
const supportedSection = typeof document !== "undefined" ? document.getElementById("supportedSection") : null;
const historySection = typeof document !== "undefined" ? document.getElementById("historySection") : null;
const backFromSupportedBtn = typeof document !== "undefined" ? document.getElementById("backFromSupportedBtn") : null;
const supportedStats = typeof document !== "undefined" ? document.getElementById("supportedStats") : null;
const supportedCropsList = typeof document !== "undefined" ? document.getElementById("supportedCropsList") : null;
const cropSearchInput = typeof document !== "undefined" ? document.getElementById("cropSearchInput") : null;
const toggleAllCropsBtn = typeof document !== "undefined" ? document.getElementById("toggleAllCropsBtn") : null;
const refreshHistoryBtn = typeof document !== "undefined" ? document.getElementById("refreshHistoryBtn") : null;
const backToAnalysisBtn = typeof document !== "undefined" ? document.getElementById("backToAnalysisBtn") : null;
const historyContent = typeof document !== "undefined" ? document.getElementById("historyContent") : null;

// Language Selector DOM Elements
const langEnBtn = typeof document !== "undefined" ? document.getElementById("langEnBtn") : null;
const langHiBtn = typeof document !== "undefined" ? document.getElementById("langHiBtn") : null;

/**
 * Dynamically resolves the API backend URL.
 * - Respects explicit window.CROPSENSE_API_URL override if defined.
 * - When served via HTTP/HTTPS, uses same-origin to prevent IPv6/IPv4 (localhost vs 127.0.0.1)
 *   cross-origin mismatches and custom-port disconnects.
 * - If running on a dedicated frontend dev server (e.g. Live Server on port 5500 or Vite on 3000/5173),
 *   redirects API requests to the matching host on backend port 8000.
 * - Falls back safely to "http://localhost:8000" when executed outside the browser or via file://.
 */
function resolveBackendUrl(win = typeof window !== "undefined" ? window : null) {
  if (win && win.CROPSENSE_API_URL) {
    return win.CROPSENSE_API_URL;
  }
  if (win && win.location && win.location.origin && typeof win.location.origin === "string" && win.location.origin.startsWith("http")) {
    const port = String(win.location.port || "");
    if (["5500", "3000", "5173"].includes(port)) {
      const protocol = win.location.protocol || "http:";
      const hostname = win.location.hostname || "127.0.0.1";
      return `${protocol}//${hostname}:8000`;
    }
    return win.location.origin;
  }
  return "http://localhost:8000";
}

const BACKEND_URL = resolveBackendUrl();

let selectedFile = null;
let stream = null;

// Caches for immediate client-side language switching without page reloads
let currentLang = "en";
let lastPredictionData = null;
let lastHistoryData = null;
let lastCatalogData = null;
let supportedSearchQuery = "";
let supportedExpandAll = false;


// ---------------- TRANSLATION DICTIONARIES ----------------

const I18N = {
  en: {
    appTitle: "CropSense",
    appDescription: "Upload a crop leaf image for preliminary AI-powered disease screening",
    screeningSummaryHtml: "<strong>Preliminary Screening Only:</strong> Not a definitive diagnosis. Verify with an agronomist.",
    screeningBannerHtml: "CropSense uses a 134-class image model (108 canonical conditions across 27 crops) and is not a definitive laboratory diagnosis. Field lighting, cluttered backgrounds, overlapping symptoms, non-leaf scenes, and unseen crops or diseases may cause errors or abstentions. Always consult a qualified agronomist or local KVK / extension officer before applying chemical treatments.",
    navAnalysisText: "Leaf Analysis",
    navSupportedText: "Supported Crops",
    navHistoryText: "Prediction History",
    supportedTitleText: "Supported Crops & Diseases",
    supportedSubtitleText: "Generated directly from the active 134-class model label map with verified duplicate aliases merged.",
    supportedDisclaimerHtml: "<strong>Preliminary Screening Only:</strong> CropSense covers only the crops and conditions listed below and does not guarantee universal accuracy. Field lighting, cluttered backgrounds, overlapping symptoms, or unseen diseases may lead to errors or abstentions. Always verify with a qualified agronomist before applying treatment.",
    cropSearchPlaceholder: "Search crop or disease (English / हिंदी)...",
    expandAllCrops: "Expand All",
    collapseAllCrops: "Collapse All",
    loadingCatalog: "Loading supported crops and diseases…",
    unableCatalogTitle: "Unable to Load Supported Crops",
    noMatchingCrops: "No matching crops or diseases found.",
    statCrops: "Supported Crops",
    statCanonical: "Canonical Classes",
    statRaw: "Raw Model Classes",
    statAliases: "Merged Alias Pairs",
    aliasMergedLabel: "Merged duplicate alias:",
    healthyTag: "Healthy",
    rottenTag: "Produce (Rotten)",
    diseaseTag: "Disease / Pest",
    conditionsCountSuffix: "conditions",
    guideSuitableTitle: "✅ How to Capture a Suitable Leaf Image",
    guideSuitableItemsHtml: "<li>Photograph a single crop leaf filling most of the frame in bright, natural daylight.</li><li>Keep symptoms in sharp focus; avoid motion blur, strong flash glare, or heavy shadows.</li><li>Use a clean, plain background whenever possible and avoid covering the leaf with hands.</li>",
    guideRejectTitle: "🚫 Why Some Images May Be Rejected",
    guideRejectItemsHtml: "<li><strong>Human faces &amp; selfies:</strong> Rejected by skin-tone and framing checks to prevent false disease diagnoses on portraits.</li><li><strong>Flowers &amp; fruits:</strong> Non-leaf produce and blossoms lack expected leaf color/structure or fall outside leaf screening rules (even though some legacy classes mention produce states).</li><li><strong>Blank, blurry, or unsupported images:</strong> Low-contrast, noisy, corrupt, oversized (&gt; 5 MB), or non-plant objects and crops not listed above cannot be reliably screened.</li>",
    uploadBtnText: "Upload Photo",
    uploadHintText: "Use a clear, well-lit photo of a single crop leaf (JPG, PNG, max 5 MB).",
    capturePhotoText: "Capture Photo",
    chooseFileText: "Choose File",
    takePhotoText: "Take Photo",
    analyseBtnText: "Analyse",
    historyTitleText: "Previous Predictions",
    refreshHistoryText: "Refresh",
    backToAnalysisText: "Back to Analysis",
    historyPrivacyBannerHtml: "<strong>Shared Local System Log (SQLite):</strong> History records are stored locally on this system and shared across sessions. No individual user accounts, authentication, or private data isolation are active.",
    analyzingSpinner: "🔍 Analyzing crop foliage…",
    uploadFirstAlert: "Upload or capture a photo first!",
    cameraBlockedAlert: "Camera access blocked.",
    emptyHistoryTitle: "No Saved Predictions",
    emptyHistoryDesc: "Completed crop foliage screenings will automatically appear here once analyzed.",
    emptyHistoryHint: "Note: Abstained uploads (such as non-leaf photos or low-confidence samples) are not saved as completed diagnoses.",
    startNewAnalysisBtn: "📸 Start New Analysis",
    loadingHistory: "Loading prediction history…",
    unableHistoryTitle: "Unable to Retrieve Prediction History",
    retryBtn: "🔄 Retry",
    visualSimilarityLabel: "Visual Pattern Similarity:",
    toggleAll: "Toggle All",
    viewHistoryBtn: "📜 View Prediction in History Log"
  },
  hi: {
    appTitle: "CropSense (क्रॉपसेंस)",
    appDescription: "प्रारंभिक एआई-संचालित रोग जांच के लिए फसल की पत्ती की तस्वीर अपलोड करें",
    screeningSummaryHtml: "<strong>केवल प्रारंभिक जांच:</strong> यह अंतिम निदान नहीं है। कृषि विशेषज्ञ से पुष्टि करें।",
    screeningBannerHtml: "CropSense 134-श्रेणी के इमेज मॉडल (27 फसलों में 108 मानक स्थितियां) का उपयोग करता है और यह अंतिम प्रयोगशाला निदान नहीं है। रोशनी, खेत की पृष्ठभूमि, मिलते-जुलते लक्षण, गैर-पत्ती दृश्य और अपरिचित फसल/रोग गलत परिणाम या अस्वीकृति का कारण बन सकते हैं। रासायनिक उपचार से पहले कृषि विशेषज्ञ या स्थानीय KVK से पुष्टि करें।",
    navAnalysisText: "पत्ती विश्लेषण",
    navSupportedText: "समर्थित फसलें",
    navHistoryText: "पूर्वानुमान इतिहास",
    supportedTitleText: "समर्थित फसलें और रोग",
    supportedSubtitleText: "सक्रिय 134-श्रेणी मॉडल लेबल मैप से सीधे तैयार, सत्यापित डुप्लिकेट उपनामों (aliases) को मिलाकर।",
    supportedDisclaimerHtml: "<strong>केवल प्रारंभिक जांच (Preliminary Screening):</strong> CropSense केवल नीचे सूचीबद्ध फसलों और स्थितियों को कवर करता है और सभी परिस्थितियों में सटीकता की गारंटी नहीं देता। रोशनी, खेत की पृष्ठभूमि, मिलते-जुलते लक्षण या अपरिचित रोग गलत परिणाम या अस्वीकृति का कारण बन सकते हैं। उपचार से पहले कृषि विशेषज्ञ से पुष्टि करें।",
    cropSearchPlaceholder: "फसल या रोग खोजें (English / हिंदी)...",
    expandAllCrops: "सभी खोलें",
    collapseAllCrops: "सभी बंद करें",
    loadingCatalog: "समर्थित फसलें और रोग लोड हो रहे हैं…",
    unableCatalogTitle: "समर्थित फसलों की सूची लोड करने में असमर्थ",
    noMatchingCrops: "कोई मिलती-जुलती फसल या रोग नहीं मिला।",
    statCrops: "समर्थित फसलें",
    statCanonical: "मानक (Canonical) श्रेणियां",
    statRaw: "मूल (Raw) मॉडल श्रेणियां",
    statAliases: "विलय किए गए डुप्लिकेट जोड़े",
    aliasMergedLabel: "मिलाया गया डुप्लिकेट उपनाम:",
    healthyTag: "स्वस्थ",
    rottenTag: "सड़ा हुआ उत्पाद",
    diseaseTag: "रोग / कीट",
    conditionsCountSuffix: "स्थितियां",
    guideSuitableTitle: "✅ उपयुक्त पत्ती की तस्वीर कैसे लें",
    guideSuitableItemsHtml: "<li>तेज प्राकृतिक दिन के उजाले में फ्रेम के अधिकांश हिस्से में एक फसल की पत्ती की तस्वीर लें।</li><li>लक्षणों पर स्पष्ट फोकस रखें; धुंधलेपन, तेज फ्लैश चमक या गहरी परछाई से बचें।</li><li>संभव हो तो साफ पृष्ठभूमि रखें और पत्ती को हाथों से न ढकें।</li>",
    guideRejectTitle: "🚫 कुछ तस्वीरें क्यों अस्वीकार हो सकती हैं",
    guideRejectItemsHtml: "<li><strong>मानव चेहरे और सेल्फी:</strong> गलत रोग निदान रोकने के लिए त्वचा-रंग और फ्रेमिंग जांच द्वारा अस्वीकार किए जाते हैं।</li><li><strong>फूल और फल:</strong> गैर-पत्ती उत्पाद और फूल पत्ती रंग/संरचना नियमों से मेल नहीं खाते (भले ही कुछ पुराने लेबल उत्पाद अवस्थाओं का उल्लेख करते हों)।</li><li><strong>खाली, धुंधली या असमर्थित छवियां:</strong> कम कंट्रास्ट, शोरयुक्त, खराब, बड़ी (&gt; 5 MB), गैर-पौधा वस्तुएं या ऊपर सूचीबद्ध न की गई फसलों की विश्वसनीय जांच संभव नहीं है।</li>",
    uploadBtnText: "तस्वीर अपलोड करें",
    uploadHintText: "एक फसल की पत्ती की साफ, अच्छी रोशनी वाली तस्वीर उपयोग करें (JPG, PNG, अधिकतम 5 MB)।",
    capturePhotoText: "फोटो खींचें",
    chooseFileText: "फ़ाइल चुनें",
    takePhotoText: "तस्वीर लें",
    analyseBtnText: "विश्लेषण करें",
    historyTitleText: "पिछले पूर्वानुमान",
    refreshHistoryText: "ताज़ा करें",
    backToAnalysisText: "विश्लेषण पर लौटें",
    historyPrivacyBannerHtml: "<strong>साझा स्थानीय सिस्टम लॉग (SQLite):</strong> इतिहास रिकॉर्ड इस सिस्टम पर स्थानीय रूप से संग्रहीत होते हैं और सभी सत्रों में साझा होते हैं। कोई व्यक्तिगत उपयोगकर्ता खाता, प्रमाणीकरण या निजी डेटा अलगाव सक्रिय नहीं है।",
    analyzingSpinner: "🔍 फसल की पत्ती का विश्लेषण जारी है…",
    uploadFirstAlert: "कृपया पहले एक तस्वीर अपलोड करें या खींचें!",
    cameraBlockedAlert: "कैमरा एक्सेस अवरुद्ध है।",
    emptyHistoryTitle: "कोई सहेजा गया पूर्वानुमान नहीं",
    emptyHistoryDesc: "विश्लेषण पूरा होने पर फसल की पत्तियों की जांच यहां स्वतः दिखाई देगी।",
    emptyHistoryHint: "नोट: रोके गए अपलोड (जैसे गैर-पत्ती वाली तस्वीरें या कम विश्वास वाले नमूने) पूर्ण निदान के रूप में सहेजे नहीं जाते हैं।",
    startNewAnalysisBtn: "📸 नया विश्लेषण शुरू करें",
    loadingHistory: "पूर्वानुमान इतिहास लोड हो रहा है…",
    unableHistoryTitle: "पूर्वानुमान इतिहास लोड करने में असमर्थ",
    retryBtn: "🔄 पुनः प्रयास करें",
    visualSimilarityLabel: "दृश्य पैटर्न समानता (Visual Similarity):",
    toggleAll: "सभी खोलें/बंद करें",
    viewHistoryBtn: "📜 इतिहास लॉग में पूर्वानुमान देखें"
  }
};

/**
 * Verified Hindi translations for agricultural crops with English technical names preserved in parentheses.
 */
const CROP_TRANSLATIONS = {
  "Rice": "धान / चावल (Rice)",
  "Tomato": "टमाटर (Tomato)",
  "Potato": "आलू (Potato)",
  "Corn": "मक्का (Corn)",
  "Maize": "मक्का (Maize)",
  "Wheat": "गेहूं (Wheat)",
  "Apple": "सेब (Apple)",
  "Grape": "अंगूर (Grape)",
  "Cherry": "चेरी (Cherry)",
  "Chili": "मिर्च (Chili)",
  "Chilli": "मिर्च (Chilli)",
  "Pepper": "शिमला मिर्च / मिर्च (Pepper)",
  "Pepper, bell": "शिमला मिर्च (Bell Pepper)",
  "Pepper bell": "शिमला मिर्च (Bell Pepper)",
  "Bellpepper": "शिमला मिर्च (Bell Pepper)",
  "Peach": "आड़ू (Peach)",
  "Orange": "संतरा (Orange)",
  "Strawberry": "स्ट्रॉबेरी (Strawberry)",
  "Soybean": "सोयाबीन (Soybean)",
  "Sugarcane": "गन्ना (Sugarcane)",
  "Carrot": "गाजर (Carrot)",
  "Cassava": "कसावा (Cassava)",
  "Cucumber": "खीरा (Cucumber)",
  "Guava": "अमरूद (Guava)",
  "Gauva": "अमरूद (Guava)",
  "Jamun": "जामुन (Jamun)",
  "Jujube": "बेर (Jujube)",
  "Lemon": "नींबू (Lemon)",
  "Mango": "आम (Mango)",
  "Pomegranate": "अनार (Pomegranate)",
  "Tea": "चाय (Tea)",
  "Coffee": "कॉफ़ी (Coffee)",
  "Banana": "केला (Banana)"
};

/**
 * Verified Hindi translations for agricultural crop diseases with technical English terms preserved.
 */
const DISEASE_TRANSLATIONS = {
  "Healthy": "स्वस्थ पत्तियां (Healthy Foliage)",
  "healthy": "स्वस्थ पत्तियां (Healthy Foliage)",
  "Healthy Foliage": "स्वस्थ पत्तियां (Healthy Foliage)",
  "Healthy Foliage (No Visible Disease)": "स्वस्थ पत्तियां (कोई दृश्य रोग नहीं)",
  "None": "स्वस्थ पत्तियां (Healthy Foliage)",
  "Early Blight": "अगेती झुलसा (Early Blight)",
  "Early blight": "अगेती झुलसा (Early Blight)",
  "Late Blight": "पछेती झुलसा (Late Blight)",
  "Late blight": "पछेती झुलसा (Late Blight)",
  "Leaf Blast": "पत्ती का झोंका रोग (Leaf Blast)",
  "Leaf Blast (Magnaporthe oryzae)": "पत्ती का झोंका रोग (Leaf Blast - Magnaporthe oryzae)",
  "Neck Blast": "ग्रीवा झोंका रोग (Neck Blast)",
  "Brown Spot": "भूरा धब्बा रोग (Brown Spot)",
  "Bacterial Blight": "जीवाणु झुलसा (Bacterial Blight)",
  "Powdery Mildew": "चूर्णिल आसिता (Powdery Mildew)",
  "Downy Mildew": "मृदुरोमिल आसिता (Downy Mildew)",
  "Common Rust": "गेरुई / सामान्य रतुआ (Common Rust)",
  "Rust": "गेरुई / रतुआ (Rust)",
  "Brown Rust": "भूरा रतुआ (Brown Rust)",
  "Yellow Rust": "पीला रतुआ (Yellow Rust)",
  "Yellow Leaf Curl Virus": "पीली पत्ती मरोड़ विषाणु (Yellow Leaf Curl Virus)",
  "Mosaic Virus": "मोज़ेक विषाणु (Mosaic Virus)",
  "Leaf Spot": "पत्ती धब्बा रोग (Leaf Spot)",
  "Bacterial Spot": "जीवाणु धब्बा रोग (Bacterial Spot)",
  "Rotten": "सड़ांध / कटाई उपरांत क्षति (Produce Decay)",
  "Post-Harvest Produce Decay": "कटाई उपरांत उत्पाद सड़न (Post-Harvest Produce Decay)",
  "Black Rot": "काला सड़न रोग (Black Rot)",
  "Scab": "पपड़ी रोग (Apple Scab)",
  "Northern Leaf Blight": "उत्तरी पत्ती झुलसा (Northern Leaf Blight)",
  "Gray Leaf Spot": "धूसर पत्ती धब्बा (Gray Leaf Spot)",
  "Leaf Mold": "पत्ती फफूंद (Leaf Mold)",
  "Septoria Leaf Spot": "सेप्टोरिया पत्ती धब्बा (Septoria Leaf Spot)",
  "Spider Mites": "लाल मकड़ी कीट (Spider Mites)",
  "Target Spot": "टार्गेट स्पॉट (Target Spot)",
  "Red Rot": "लाल सड़न रोग (Red Rot)",
  "Red Stripe": "लाल धारी रोग (Red Stripe)",
  "Leaf Scorch": "पत्ती झुलसा (Leaf Scorch)",
  "Anthracnose": "एन्थ्रेक्नोज़ रोग (Anthracnose)"
};

/**
 * Translate crop name to Hindi if verified, preserving original text as fallback.
 */
function translateCrop(cropName, lang = currentLang) {
  if (!cropName || typeof cropName !== "string") return cropName || "";
  if (lang !== "hi") return cropName;
  const key = cropName.trim();
  if (CROP_TRANSLATIONS[key]) {
    return CROP_TRANSLATIONS[key];
  }
  const lower = key.toLowerCase();
  for (const [k, v] of Object.entries(CROP_TRANSLATIONS)) {
    if (k.toLowerCase() === lower) {
      return v;
    }
  }
  // Safe fallback to original text
  return cropName;
}

/**
 * Translate disease/condition name to Hindi if verified, preserving original text as fallback.
 */
function translateDisease(diseaseName, lang = currentLang) {
  if (!diseaseName || typeof diseaseName !== "string") return diseaseName || "";
  if (lang !== "hi") return diseaseName;
  const key = diseaseName.trim();
  if (DISEASE_TRANSLATIONS[key]) {
    return DISEASE_TRANSLATIONS[key];
  }
  const withSpaces = key.replace(/_/g, " ");
  if (DISEASE_TRANSLATIONS[withSpaces]) {
    return DISEASE_TRANSLATIONS[withSpaces];
  }
  const lower = withSpaces.toLowerCase();
  for (const [k, v] of Object.entries(DISEASE_TRANSLATIONS)) {
    if (k.toLowerCase() === lower) {
      return v;
    }
  }
  // Safe fallback to original text
  return diseaseName;
}


// ---------------- LANGUAGE STATE & PERSISTENCE ----------------

/**
 * Safely retrieve persisted language from browser localStorage.
 */
function getStoredLanguage() {
  try {
    if (typeof localStorage !== "undefined" && localStorage) {
      const stored = localStorage.getItem("cropsense_lang");
      if (stored === "hi" || stored === "en") return stored;
    }
  } catch (e) {
    // Local storage restricted or unavailable
  }
  return "en";
}

/**
 * Get active language code ("en" or "hi").
 */
function getLanguage() {
  return currentLang;
}

/**
 * Update static text elements in the DOM.
 */
function updateStaticText(lang = currentLang) {
  if (typeof document === "undefined") return;
  const l = (lang === "hi") ? "hi" : "en";
  const dict = I18N[l];
  if (!dict) return;

  const appTitle = document.getElementById("appTitle");
  if (appTitle) appTitle.textContent = dict.appTitle;

  const appDesc = document.getElementById("appDescription");
  if (appDesc) appDesc.textContent = dict.appDescription;

  const navAnalysis = document.getElementById("navAnalysisText");
  if (navAnalysis) navAnalysis.textContent = dict.navAnalysisText;

  const navSupported = document.getElementById("navSupportedText");
  if (navSupported) navSupported.textContent = dict.navSupportedText;

  const navHistory = document.getElementById("navHistoryText");
  if (navHistory) navHistory.textContent = dict.navHistoryText;

  const uploadBtnText = document.getElementById("uploadBtnText");
  if (uploadBtnText) uploadBtnText.textContent = dict.uploadBtnText;

  const uploadHintText = document.getElementById("uploadHintText");
  if (uploadHintText && dict.uploadHintText) uploadHintText.textContent = dict.uploadHintText;

  const capturePhotoText = document.getElementById("capturePhotoText");
  if (capturePhotoText) capturePhotoText.textContent = dict.capturePhotoText;

  const chooseFileText = document.getElementById("chooseFileText");
  if (chooseFileText) chooseFileText.textContent = dict.chooseFileText;

  const takePhotoText = document.getElementById("takePhotoText");
  if (takePhotoText) takePhotoText.textContent = dict.takePhotoText;

  const analyseBtnText = document.getElementById("analyseBtnText");
  if (analyseBtnText) analyseBtnText.textContent = dict.analyseBtnText;

  const historyTitleText = document.getElementById("historyTitleText");
  if (historyTitleText) historyTitleText.textContent = dict.historyTitleText;

  const refreshHistoryText = document.getElementById("refreshHistoryText");
  if (refreshHistoryText) refreshHistoryText.textContent = dict.refreshHistoryText;

  const backToAnalysisText = document.getElementById("backToAnalysisText");
  if (backToAnalysisText) backToAnalysisText.textContent = dict.backToAnalysisText;

  const historyPrivacyBannerText = document.getElementById("historyPrivacyBannerText");
  if (historyPrivacyBannerText) historyPrivacyBannerText.innerHTML = dict.historyPrivacyBannerHtml;

  const screeningSummaryText = document.getElementById("screeningSummaryText");
  if (screeningSummaryText && dict.screeningSummaryHtml) screeningSummaryText.innerHTML = dict.screeningSummaryHtml;

  const screeningBannerText = document.getElementById("screeningBannerText");
  if (screeningBannerText && dict.screeningBannerHtml) screeningBannerText.innerHTML = dict.screeningBannerHtml;

  const supportedTitleText = document.getElementById("supportedTitleText");
  if (supportedTitleText && dict.supportedTitleText) supportedTitleText.textContent = dict.supportedTitleText;

  const backFromSupportedText = document.getElementById("backFromSupportedText");
  if (backFromSupportedText && dict.backToAnalysisText) backFromSupportedText.textContent = dict.backToAnalysisText;

  const supportedSubtitleText = document.getElementById("supportedSubtitleText");
  if (supportedSubtitleText && dict.supportedSubtitleText) supportedSubtitleText.textContent = dict.supportedSubtitleText;

  const supportedDisclaimerText = document.getElementById("supportedDisclaimerText");
  if (supportedDisclaimerText && dict.supportedDisclaimerHtml) supportedDisclaimerText.innerHTML = dict.supportedDisclaimerHtml;

  const searchEl = document.getElementById("cropSearchInput");
  if (searchEl && dict.cropSearchPlaceholder) searchEl.placeholder = dict.cropSearchPlaceholder;

  const toggleAllText = document.getElementById("toggleAllCropsText");
  if (toggleAllText) {
    toggleAllText.textContent = supportedExpandAll ? dict.collapseAllCrops : dict.expandAllCrops;
  }

  const guideSuitableTitle = document.getElementById("guideSuitableTitle");
  if (guideSuitableTitle && dict.guideSuitableTitle) guideSuitableTitle.textContent = dict.guideSuitableTitle;

  const guideSuitableList = document.getElementById("guideSuitableList");
  if (guideSuitableList && dict.guideSuitableItemsHtml) guideSuitableList.innerHTML = dict.guideSuitableItemsHtml;

  const guideRejectTitle = document.getElementById("guideRejectTitle");
  if (guideRejectTitle && dict.guideRejectTitle) guideRejectTitle.textContent = dict.guideRejectTitle;

  const guideRejectList = document.getElementById("guideRejectList");
  if (guideRejectList && dict.guideRejectItemsHtml) guideRejectList.innerHTML = dict.guideRejectItemsHtml;
}

/**
 * Switch active language immediately without page reloads.
 * Persists choice and re-renders active result/history panels.
 */
function setLanguage(lang) {
  const targetLang = (lang === "hi") ? "hi" : "en";
  currentLang = targetLang;

  try {
    if (typeof localStorage !== "undefined" && localStorage) {
      localStorage.setItem("cropsense_lang", targetLang);
    }
  } catch (e) {
    // Continue gracefully if storage is restricted
  }

  if (typeof document !== "undefined") {
    if (document.documentElement) {
      document.documentElement.lang = targetLang;
    }
    const enBtn = document.getElementById("langEnBtn");
    const hiBtn = document.getElementById("langHiBtn");
    if (enBtn) {
      enBtn.classList.toggle("active", targetLang === "en");
      enBtn.setAttribute("aria-pressed", String(targetLang === "en"));
    }
    if (hiBtn) {
      hiBtn.classList.toggle("active", targetLang === "hi");
      hiBtn.setAttribute("aria-pressed", String(targetLang === "hi"));
    }
    updateStaticText(targetLang);
  }

  // Re-render currently displayed prediction result if present
  if (lastPredictionData && resultBox) {
    renderPredictionResult(lastPredictionData, resultBox, targetLang);
  }

  // Re-render currently displayed history list if present
  if (lastHistoryData && historyContent) {
    renderHistoryList(lastHistoryData, historyContent, targetLang);
  }

  // Re-render currently displayed supported crops catalog if present
  if (lastCatalogData && supportedCropsList) {
    renderSupportedCrops(lastCatalogData, supportedCropsList, targetLang, supportedSearchQuery, supportedExpandAll);
  }

  return targetLang;
}

/**
 * Attach click handlers to language toggle buttons safely without duplicate listeners.
 */
function wireLanguageButtons() {
  const enBtn = document.getElementById("langEnBtn");
  const hiBtn = document.getElementById("langHiBtn");
  if (enBtn && !enBtn.dataset.langBound) {
    enBtn.dataset.langBound = "true";
    enBtn.addEventListener("click", () => setLanguage("en"));
  }
  if (hiBtn && !hiBtn.dataset.langBound) {
    hiBtn.dataset.langBound = "true";
    hiBtn.addEventListener("click", () => setLanguage("hi"));
  }
}

// Initialize language on startup
const initialLang = getStoredLanguage();
currentLang = initialLang;
if (typeof document !== "undefined") {
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => {
      setLanguage(initialLang);
      wireLanguageButtons();
    });
  } else {
    setLanguage(initialLang);
    wireLanguageButtons();
  }
}


// ---------------- SECURITY HELPERS ----------------
/**
 * Safely escape HTML to prevent XSS injection from untrusted API or user text.
 */
function escapeHtml(text) {
  if (text === null || text === undefined) return "";
  return String(text)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

/**
 * Validate that a URL strictly begins with http:// or https://.
 */
function safeUrl(url) {
  if (!url || typeof url !== "string") return null;
  const trimmed = url.trim();
  if (trimmed.startsWith("http://") || trimmed.startsWith("https://")) {
    return trimmed;
  }
  return null;
}


// ---------------- SHOW/HIDE UPLOAD OPTIONS ----------------
if (openUploadOptions) {
  openUploadOptions.addEventListener("click", () => {
    if (uploadOptions) {
      uploadOptions.style.display =
        uploadOptions.style.display === "flex" ? "none" : "flex";
    }
  });
}


// ---------------- CAMERA SHUTDOWN HELPER ----------------
function stopCamera() {
  if (stream) {
    try {
      stream.getTracks().forEach(track => track.stop());
    } catch (e) {
      console.warn("Error stopping camera tracks:", e);
    }
    stream = null;
  }
  if (cameraStream) {
    cameraStream.srcObject = null;
    cameraStream.classList.remove("show");
  }
  if (takePhotoBtn) {
    takePhotoBtn.classList.remove("show");
  }
}


// ---------------- SELECT FILE ----------------
if (chooseFileBtn) {
  chooseFileBtn.addEventListener("click", () => {
    stopCamera();
    if (fileInput) fileInput.click();
  });
}

if (fileInput) {
  fileInput.addEventListener("change", () => {
    stopCamera();
    if (fileInput.files && fileInput.files.length > 0) {
      selectedFile = fileInput.files[0];
      showPreview(URL.createObjectURL(selectedFile));
      if (uploadOptions) uploadOptions.style.display = "none";
    }
  });
}


// ---------------- CAMERA CAPTURE (With Graceful File Upload Fallback) ----------------
if (capturePhotoBtn) {
  capturePhotoBtn.addEventListener("click", async () => {
    const hasCameraApi =
      typeof navigator !== "undefined" &&
      navigator.mediaDevices &&
      typeof navigator.mediaDevices.getUserMedia === "function";

    if (!hasCameraApi) {
      const alertMsg = (currentLang === "hi") ? I18N.hi.cameraBlockedAlert : I18N.en.cameraBlockedAlert;
      const fallbackMsg = (currentLang === "hi")
        ? `${alertMsg} कृपया इसके बजाय फ़ाइल चुनें।`
        : `${alertMsg} Camera is unavailable on this browser — please choose a file instead.`;
      alert(fallbackMsg);
      if (fileInput) fileInput.click();
      return;
    }

    try {
      if (uploadOptions) uploadOptions.style.display = "none";

      stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "environment" }
      });

      if (cameraStream) {
        cameraStream.srcObject = stream;
        cameraStream.classList.add("show");
      }
      if (takePhotoBtn) {
        takePhotoBtn.classList.add("show");
      }

    } catch (err) {
      const alertMsg = (currentLang === "hi") ? I18N.hi.cameraBlockedAlert : I18N.en.cameraBlockedAlert;
      const fallbackMsg = (currentLang === "hi")
        ? `${alertMsg} कृपया फ़ाइल अपलोड का उपयोग करें।`
        : `${alertMsg} You can choose an image file instead.`;
      alert(fallbackMsg);
      if (fileInput) fileInput.click();
      console.error(err);
    }
  });
}

if (takePhotoBtn) {
  takePhotoBtn.addEventListener("click", () => {
    if (!cameraStream) return;
    const canvas = document.createElement("canvas");
    canvas.width = cameraStream.videoWidth;
    canvas.height = cameraStream.videoHeight;

    const ctx = canvas.getContext("2d");
    ctx.drawImage(cameraStream, 0, 0, canvas.width, canvas.height);

    canvas.toBlob((blob) => {
      selectedFile = new File([blob], "captured.jpg", { type: "image/jpeg" });
      showPreview(URL.createObjectURL(selectedFile));
    });

    stopCamera();
  });
}


// ---------------- SHOW PREVIEW ----------------
function showPreview(url) {
  stopCamera();
  if (preview) preview.innerHTML = `<img src="${url}" alt="Preview Image" />`;
  if (resultBox) resultBox.innerHTML = "";
  if (analyseBtn) analyseBtn.classList.add("show");
}


// ---------------- ACCORDION TOGGLE HELPER ----------------
function initAccordionControls(container, lang = currentLang) {
  const root = container || (typeof document !== "undefined" ? document : null);
  if (!root) return;

  const toggleBtn = root.querySelector ? (root.querySelector("#toggleAllAccordions") || root.querySelector("#toggleAccordionsBtn")) : null;
  if (!toggleBtn) return;

  const accordions = root.querySelectorAll(".guidance-accordion");
  if (!accordions.length) return;

  const isHindi = lang === "hi";
  const collapseLabel = isHindi ? "सभी बंद करें" : "Collapse All";
  const expandLabel = isHindi ? "सभी खोलें" : "Expand All";

  const updateToggleBtnText = () => {
    const allOpen = Array.from(accordions).every(acc => acc.open);
    toggleBtn.textContent = allOpen ? collapseLabel : expandLabel;
    toggleBtn.setAttribute("aria-expanded", String(allOpen));
  };

  updateToggleBtnText();

  toggleBtn.addEventListener("click", () => {
    const hasClosed = Array.from(accordions).some(acc => !acc.open);
    accordions.forEach(acc => {
      acc.open = hasClosed;
    });
    updateToggleBtnText();
  });

  accordions.forEach(acc => {
    acc.addEventListener("toggle", updateToggleBtnText);
  });
}


// ---------------- RENDER PREDICTION RESULT ----------------
/**
 * Renders the farmer-friendly prediction result panel with Hindi & English localization.
 * Returns the generated HTML string and safely updates targetElement if provided.
 */
function renderPredictionResult(data, targetElement = null, lang = currentLang) {
  const target = targetElement || (typeof document !== "undefined" ? document.getElementById("result") : null);
  const activeLang = (lang === "hi") ? "hi" : "en";
  const isHindi = activeLang === "hi";

  if (!data || typeof data !== "object") {
    const errHTML = `<p class="error">❌ ${isHindi ? "अमान्य पूर्वानुमान प्रतिक्रिया प्राप्त हुई।" : "Invalid prediction response received."}</p>`;
    if (target) target.innerHTML = errHTML;
    return errHTML;
  }

  // Cache latest prediction data for instant re-rendering upon language toggle
  lastPredictionData = data;

  const confidenceVal = typeof data.confidence === "number" ? data.confidence : 0;
  const confidence = confidenceVal.toFixed(1);

  // 1. Low Confidence, Unsuitable Input, or Abstained Diagnosis
  const isAbstained = data.is_suitable === false || confidenceVal < 60 || data.plant === "Unknown" || data.disease === "Not detected";
  if (isAbstained) {
    let topPredsHTML = "";
    if (Array.isArray(data.top_predictions) && data.top_predictions.length > 0) {
      topPredsHTML = data.top_predictions
        .filter(pred => pred && typeof pred === "object")
        .map((pred, i) => {
          const rawLbl = String(pred.label || "").replace(/_/g, " ");
          const lblDisplay = isHindi ? translateDisease(rawLbl, "hi") : rawLbl;
          const lbl = escapeHtml(lblDisplay);
          const c = typeof pred.confidence === "number" ? pred.confidence.toFixed(1) : "0.0";
          return `
            <div class="pred-row">
              <span class="pred-label">${i + 1}. ${lbl}</span>
              <span class="pred-conf">${c}%</span>
            </div>
          `;
        }).join("");
    }

    const isUnsuitable = data.is_suitable === false;
    let badgeLabel = "";
    let verifLabel = "";
    let titleText = "";

    if (isHindi) {
      badgeLabel = isUnsuitable ? "⚠️ अनुपयुक्त छवि (Image Unsuitable)" : "⚠️ फसल पहचानी नहीं गई (Plant Not Recognized)";
      verifLabel = isUnsuitable ? "निदान रोक दिया गया (Diagnosis Abstained)" : `कम विश्वास (${confidence}%) (Low Confidence)`;
      titleText = isUnsuitable ? "गैर-पत्ती या अनुपयुक्त छवि (Unsuitable Image)" : "अस्पष्ट या गैर-फसल पत्तियां (Unclear Foliage)";
    } else {
      badgeLabel = isUnsuitable ? "⚠️ Image Unsuitable" : "⚠️ Plant Not Recognized";
      verifLabel = isUnsuitable ? "Diagnosis Abstained" : `Low Confidence (${confidence}%)`;
      titleText = isUnsuitable ? "Non-Foliar or Unsuitable Image" : "Unclear or Non-Crop Foliage";
    }

    const assessmentNoteLabel = isHindi ? "मूल्यांकन नोट:" : "Assessment Note:";
    const reasonHTML = data.abstention_reason
      ? `<div class="abstention-reason-box"><strong>${assessmentNoteLabel}</strong> ${escapeHtml(data.abstention_reason)}</div>`
      : "";

    const defaultExplText = isHindi
      ? "कृपया फसल की पत्ती की अधिक स्पष्ट और प्राकृतिक रोशनी वाली तस्वीर अपलोड करें।"
      : "Please upload a clearer, well-lit crop leaf photo.";

    const photoTipsTitle = isHindi ? "💡 सटीक निदान के लिए फोटो खींचने के सुझाव:" : "💡 Photography Tips for Accurate Diagnosis:";
    const photoTip1 = isHindi ? "तेज, प्राकृतिक धूप में एक ताजी पत्ती की तस्वीर लें।" : "Photograph a single fresh crop leaf in bright, natural daylight.";
    const photoTip2 = isHindi ? "पत्ती पर स्पष्ट फोकस रखें और कैमरे के हिलने या धुंधलेपन से बचें।" : "Keep the leaf in sharp focus and avoid camera shake or motion blur.";
    const photoTip3 = isHindi ? "परछाई, फ्लैश की चमक या अस्त-व्यस्त पृष्ठभूमि से बचें।" : "Avoid shadows, bright camera flash glare, or heavily cluttered backgrounds.";
    const retryBtnText = isHindi ? "📷 नई तस्वीर लें / अपलोड करें" : "📷 Take / Upload New Photo";
    const lowConfAccordionHeader = isHindi ? "🔍 कम विश्वास वाले मॉडल मिलान (Low-Confidence Matches)" : "🔍 Low-Confidence Model Matches";

    const lowConfHTML = `
      <div class="result-card card-unrecognized">
        <div class="result-header">
          <span class="status-badge badge-unverified">${badgeLabel}</span>
          <span class="verif-badge verif-unverified">${verifLabel}</span>
        </div>
        <h3 class="condition-name">${titleText}</h3>
        <p class="explanation-text">${escapeHtml(data.solution || defaultExplText)}</p>
        ${reasonHTML}
        
        <div class="notice-box notice-unverified">
          <div class="notice-title">${photoTipsTitle}</div>
          <ul class="action-list">
            <li>${photoTip1}</li>
            <li>${photoTip2}</li>
            <li>${photoTip3}</li>
          </ul>
        </div>

        <div class="retry-action-box">
          <button type="button" class="retry-btn" onclick="document.getElementById('openUploadOptions') && document.getElementById('openUploadOptions').click()">${retryBtnText}</button>
        </div>

        ${topPredsHTML ? `
          <details class="guidance-accordion">
            <summary>
              <span class="acc-header"><span class="acc-icon">🔍</span> ${lowConfAccordionHeader}</span>
              <span class="chevron">›</span>
            </summary>
            <div class="accordion-content">
              <div class="top-predictions-container">${topPredsHTML}</div>
            </div>
          </details>
        ` : ""}
      </div>
    `;
    if (target) {
      target.innerHTML = lowConfHTML;
      initAccordionControls(target, activeLang);
    }
    return lowConfHTML;
  }

  const sg = data.structured_guidance;

  // 2. Fallback when structured_guidance is missing or malformed
  if (!sg || typeof sg !== "object") {
    let topPredsHTML = "";
    if (Array.isArray(data.top_predictions) && data.top_predictions.length > 0) {
      topPredsHTML = data.top_predictions
        .filter(pred => pred && typeof pred === "object")
        .map((pred, i) => {
          const rawLbl = String(pred.label || "").replace(/_/g, " ");
          const lblDisplay = isHindi ? translateDisease(rawLbl, "hi") : rawLbl;
          const lbl = escapeHtml(lblDisplay);
          const c = typeof pred.confidence === "number" ? pred.confidence.toFixed(1) : "0.0";
          return `
            <div class="pred-row">
              <span class="pred-label">${i + 1}. ${lbl}</span>
              <span class="pred-conf">${c}%</span>
            </div>
          `;
        }).join("");
    }

    const plantDisplay = isHindi ? translateCrop(data.plant, "hi") : data.plant;
    const diseaseDisplay = isHindi ? translateDisease(data.disease, "hi") : data.disease;
    const summaryBadge = isHindi ? "🌿 निदान सारांश (Diagnosis Summary)" : "🌿 Diagnosis Summary";
    const simLabel = isHindi ? "दृश्य पैटर्न समानता (Visual Similarity):" : "Visual Pattern Similarity:";
    const recHeader = isHindi ? "💡 अनुशंसित मार्गदर्शन (Recommended Guidance)" : "💡 Recommended Guidance";
    const altAccordionHeader = isHindi ? "🔍 वैकल्पिक पूर्वानुमान (Alternative Predictions)" : "🔍 Alternative Predictions";

    const fallbackHTML = `
      <div class="result-card">
        <div class="result-header">
          <span class="status-badge badge-neutral">${summaryBadge}</span>
        </div>
        <h3 class="condition-name">${escapeHtml(plantDisplay)} — ${escapeHtml(diseaseDisplay)}</h3>
        <div class="confidence-container">
          <div class="confidence-info">
            <span>${simLabel}</span>
            <span class="confidence-score">${confidence}%</span>
          </div>
          <div class="confidence-track">
            <div class="confidence-bar" style="width: ${Math.min(Math.max(confidenceVal, 0), 100)}%;"></div>
          </div>
        </div>
        <div class="primary-solution-box">
          <div class="primary-solution-header">${recHeader}</div>
          <p class="primary-solution-text">${escapeHtml(data.solution)}</p>
        </div>
        ${topPredsHTML ? `
          <details class="guidance-accordion">
            <summary>
              <span class="acc-header"><span class="acc-icon">🔍</span> ${altAccordionHeader}</span>
              <span class="chevron">›</span>
            </summary>
            <div class="accordion-content">
              <div class="top-predictions-container">${topPredsHTML}</div>
            </div>
          </details>
        ` : ""}
      </div>
    `;
    if (target) {
      target.innerHTML = fallbackHTML;
      initAccordionControls(target, activeLang);
    }
    return fallbackHTML;
  }

  // 3. Full Structured Guidance Rendering
  const category = sg.category || "unverified";
  const isVerified = Boolean(sg.is_verified);

  const rawCondition = sg.condition || data.disease || "Detected Condition";
  const rawCrop = sg.crop || data.plant || "Crop";
  const conditionDisplay = isHindi ? translateDisease(rawCondition, "hi") : rawCondition;
  const cropDisplay = isHindi ? translateCrop(rawCrop, "hi") : rawCrop;

  const conditionName = escapeHtml(conditionDisplay);
  const cropName = escapeHtml(cropDisplay);
  const symptomsAndCause = escapeHtml(sg.symptoms_and_cause || "");
  const limitations = escapeHtml(sg.limitations || "");
  const verificationDate = escapeHtml(sg.verification_date || "");

  let statusBadge = "";
  let verifBadge = "";
  let categoryBannerHTML = "";

  if (category === "healthy") {
    if (isHindi) {
      statusBadge = `<span class="status-badge badge-healthy"><span class="badge-icon">🌿</span> स्वस्थ फसल (Healthy Crop)</span>`;
      verifBadge = `<span class="verif-badge verif-healthy">ℹ️ रखरखाव मार्गदर्शन (Maintenance Guidance)</span>`;
      categoryBannerHTML = `
        <div class="notice-box notice-healthy">
          <div class="notice-title">🌱 दृश्य पत्ती स्वास्थ्य मूल्यांकन (Visual Assessment)</div>
          <p>मॉडल द्वारा पत्ती पर किसी बीमारी के दृश्य लक्षण नहीं पाए गए। <strong>महत्वपूर्ण नोट:</strong> यह मूल्यांकन केवल पत्ती की छवि पर आधारित है और यह गारंटी नहीं देता कि पौधा पूरी तरह से रोगमुक्त है (जैसे अव्यक्त संक्रमण, जड़ सड़न या सूक्ष्म कीट)।</p>
        </div>
      `;
    } else {
      statusBadge = `<span class="status-badge badge-healthy"><span class="badge-icon">🌿</span> Healthy Crop</span>`;
      verifBadge = `<span class="verif-badge verif-healthy">ℹ️ Maintenance Guidance</span>`;
      categoryBannerHTML = `
        <div class="notice-box notice-healthy">
          <div class="notice-title">🌱 Visual Foliar Health Assessment</div>
          <p>No visible foliar disease symptoms were identified by the model. <strong>Important Note:</strong> This assessment is based on leaf image analysis and does not guarantee the plant is completely disease-free (e.g. latent infections, root rot, or microscopic pests).</p>
        </div>
      `;
    }
  } else if (category === "post_harvest_rotten") {
    if (isHindi) {
      statusBadge = `<span class="status-badge badge-rotten"><span class="badge-icon">⚠️</span> उत्पाद सड़न (Produce Spoilage)</span>`;
      verifBadge = `<span class="verif-badge verif-rotten">🚨 खाद्य सुरक्षा सलाह (Food Safety Advisory)</span>`;
      categoryBannerHTML = `
        <div class="notice-box notice-rotten">
          <div class="notice-title">⚠️ कटाई उपरांत उत्पाद सड़न — खाद्य सुरक्षा सूचना</div>
          <p><strong>यह कटाई के बाद उत्पाद की सड़न या खराबी है, न कि रोकथाम योग्य पत्ती रोग।</strong></p>
          <p><strong>गंभीर चेतावनी:</strong> सड़े हुए, खराब या फफूंद लगे उत्पाद का सेवन न करें क्योंकि इसमें हानिकारक फंगल मायकोटॉक्सिन या रोगजनक हो सकते हैं। खराब उत्पाद को रासायनिक उपचार या पकाने से सुरक्षित नहीं बनाया जा सकता है।</p>
        </div>
      `;
    } else {
      statusBadge = `<span class="status-badge badge-rotten"><span class="badge-icon">⚠️</span> Produce Spoilage</span>`;
      verifBadge = `<span class="verif-badge verif-rotten">🚨 Food Safety Advisory</span>`;
      categoryBannerHTML = `
        <div class="notice-box notice-rotten">
          <div class="notice-title">⚠️ Post-Harvest Produce Decay — Food Safety Notice</div>
          <p><strong>This is post-harvest produce decay or spoilage, NOT a manageable foliar leaf disease.</strong></p>
          <p><strong>Critical Warning:</strong> Do NOT consume rotten, spoiled, or moldy produce as it may harbor harmful fungal mycotoxins or bacterial pathogens. Spoiled produce cannot be restored or made safe by chemical treatment or cooking.</p>
        </div>
      `;
    }
  } else if (category === "verified_disease") {
    if (isHindi) {
      statusBadge = `<span class="status-badge badge-disease"><span class="badge-icon">🔍</span> पहचाना गया फसल रोग — प्रारंभिक दृश्य मूल्यांकन</span>`;
      verifBadge = `<span class="verif-badge verif-verified">✅ सत्यापित कृषि मार्गदर्शन (Verified Guidance)</span>`;
      categoryBannerHTML = `
        <div class="notice-box notice-verified">
          <div class="notice-title">ℹ️ प्रारंभिक दृश्य जांच और सुरक्षा सूचना</div>
          <p>यह मूल्यांकन पत्तियों पर एआई दृश्य लक्षणों की समानता दर्शाता है। <strong>यह एक प्रारंभिक दृश्य जांच है, कोई पुष्ट नैदानिक या प्रयोगशाला निदान नहीं।</strong> रासायनिक कीटनाशक खरीदने या छिड़कने से पहले हमेशा कृषि विस्तार अधिकारी (जैसे कृषि विज्ञान केंद्र - KVK) से परामर्श लें।</p>
        </div>
      `;
    } else {
      statusBadge = `<span class="status-badge badge-disease"><span class="badge-icon">🔍</span> Identified Crop Disease — Preliminary Visual Assessment</span>`;
      verifBadge = `<span class="verif-badge verif-verified">✅ Verified Agricultural Guidance</span>`;
      categoryBannerHTML = `
        <div class="notice-box notice-verified">
          <div class="notice-title">ℹ️ Preliminary Visual Screening &amp; Safety Notice</div>
          <p>This assessment reflects AI visual symptom resemblance on foliage. <strong>It is a preliminary visual screening, not a confirmed clinical or laboratory diagnosis.</strong> Always consult an agricultural extension officer (e.g., KVK) before purchasing or applying chemical pesticides.</p>
        </div>
      `;
    }
  } else {
    // Unverified
    if (isHindi) {
      statusBadge = `<span class="status-badge badge-unverified"><span class="badge-icon">❓</span> असत्यापित स्थिति (Unverified Condition)</span>`;
      verifBadge = `<span class="verif-badge verif-unverified">⏳ विशेषज्ञ परामर्श आवश्यक (Consultation Required)</span>`;
      categoryBannerHTML = `
        <div class="notice-box notice-unverified">
          <div class="notice-title">⚠️ विश्वसनीय उपचार मार्गदर्शन अभी सत्यापित नहीं है</div>
          <p>इस स्थिति के लिए आधिकारिक, सत्यापित प्रबंधन प्रोटोकॉल अभी मैप नहीं किए गए हैं। फसल के नुकसान या कीटनाशक प्रतिरोध को रोकने के लिए, <strong>असत्यापित रासायनिक उपचार का प्रयोग न करें।</strong></p>
          <div class="next-steps-guide">
            <p><strong>अनुशंसित अगले कदम:</strong></p>
            <ol>
              <li>प्राकृतिक धूप में प्रभावित पत्तियों की स्पष्ट और अच्छी रोशनी वाली तस्वीरें लें।</li>
              <li>संभावित फैलाव को सीमित करने के लिए रोगग्रस्त पौधों को अलग करें या प्रभावित पत्तियों को हटा दें।</li>
              <li>विशेषज्ञ निदान के लिए पत्तियों के नमूने एक साफ सीलबंद प्लास्टिक बैग में अपने नजदीकी <strong>कृषि विज्ञान केंद्र (KVK)</strong> या राज्य कृषि विस्तार कार्यालय में ले जाएं।</li>
            </ol>
          </div>
        </div>
      `;
    } else {
      statusBadge = `<span class="status-badge badge-unverified"><span class="badge-icon">❓</span> Unverified Condition</span>`;
      verifBadge = `<span class="verif-badge verif-unverified">⏳ Expert Consultation Required</span>`;
      categoryBannerHTML = `
        <div class="notice-box notice-unverified">
          <div class="notice-title">⚠️ Reliable Treatment Guidance Not Yet Verified</div>
          <p>Authoritative, verified management protocols are currently unmapped for this condition. To prevent crop injury or pesticide resistance, <strong>do NOT apply unverified chemical treatments.</strong></p>
          <div class="next-steps-guide">
            <p><strong>Recommended next steps:</strong></p>
            <ol>
              <li>Take clearer, well-lit photos of individual affected leaves under natural sunlight.</li>
              <li>Isolate symptomatic plants or remove affected leaves to limit potential spread.</li>
              <li>Take leaf specimens in a clean sealed plastic bag to your nearest <strong>Krishi Vigyan Kendra (KVK)</strong> or State Agriculture Extension Office for expert diagnosis.</li>
            </ol>
          </div>
        </div>
      `;
    }
  }

  // Build Accordion Sections
  let accordionHTML = "";

  // A. Immediate Actions
  if (Array.isArray(sg.immediate_actions) && sg.immediate_actions.length > 0) {
    const immediateItems = sg.immediate_actions.map(act => `<li>${escapeHtml(act)}</li>`).join("");
    const immediateTitle = isHindi ? "📋 तत्काल कम-जोखिम वाले कदम (Immediate Actions)" : "📋 Immediate Low-Risk Actions";
    accordionHTML += `
      <details class="guidance-accordion" open>
        <summary>
          <span class="acc-header"><span class="acc-icon">📋</span> ${immediateTitle}</span>
          <span class="chevron">›</span>
        </summary>
        <div class="accordion-content">
          <ul class="action-list">${immediateItems}</ul>
        </div>
      </details>
    `;
  }

  // B. Prevention & Cultural Care
  if (Array.isArray(sg.prevention_guidance) && sg.prevention_guidance.length > 0) {
    const prevItems = sg.prevention_guidance.map(act => `<li>${escapeHtml(act)}</li>`).join("");
    const prevTitle = isHindi ? "🛡️ रोकथाम एवं सस्य प्रबंधन (Prevention & Cultural Care)" : "🛡️ Prevention & Cultural Care";
    accordionHTML += `
      <details class="guidance-accordion">
        <summary>
          <span class="acc-header"><span class="acc-icon">🛡️</span> ${prevTitle}</span>
          <span class="chevron">›</span>
        </summary>
        <div class="accordion-content">
          <ul class="prevention-list">${prevItems}</ul>
        </div>
      </details>
    `;
  }

  // C. Biological & Organic Options (Only when available and supported)
  if (Array.isArray(sg.biological_management) && sg.biological_management.length > 0) {
    const bioItems = sg.biological_management.map(act => `<li>${escapeHtml(act)}</li>`).join("");
    const bioTitle = isHindi ? "🌿 जैविक एवं प्राकृतिक विकल्प (Biological Options)" : "🌿 Biological & Organic Options";
    accordionHTML += `
      <details class="guidance-accordion">
        <summary>
          <span class="acc-header"><span class="acc-icon">🌿</span> ${bioTitle}</span>
          <span class="chevron">›</span>
        </summary>
        <div class="accordion-content">
          <ul class="bio-list">${bioItems}</ul>
        </div>
      </details>
    `;
  }

  // D. Chemical Management & Statutory Safety Caveats (SAFETY GATED!)
  // Requires: verified disease, suitable image, and strong visual similarity (confidence >= 70.0%).
  // CRITICAL: Original pesticide active ingredients & dosages are NEVER machine-translated or guessed.
  const canShowChemical = category === "verified_disease" &&
    isVerified &&
    data.is_suitable !== false &&
    confidenceVal >= 70.0 &&
    Array.isArray(sg.chemical_guidance) &&
    sg.chemical_guidance.length > 0;

  if (canShowChemical) {
    const chemItems = sg.chemical_guidance.map(act => `<li>${escapeHtml(act)}</li>`).join("");
    const chemTitle = isHindi ? "🧪 रासायनिक उपचार एवं सुरक्षा सावधानियां (Chemical Treatment & Safety)" : "🧪 Chemical Treatment &amp; Safety Caveats";
    const safetyBoxTitle = isHindi ? "⚠️ अनिवार्य कीटनाशक सुरक्षा एवं कानूनी अनुपालन" : "⚠️ Mandatory Pesticide Safety &amp; Legal Compliance";
    
    let p1 = "", p2 = "", p3 = "", p4 = "", p5 = "";
    if (isHindi) {
      p1 = "केवल केंद्रीय कीटनाशी बोर्ड एवं पंजीकरण समिति (CIBRC / DPPQS) या स्थानीय नियामक बोर्ड द्वारा आधिकारिक रूप से अनुमोदित रसायनों का ही उपयोग करें।";
      p2 = "खुराक, छिड़काव की मात्रा और कटाई-पूर्व अंतराल (PHI) के लिए लेबल निर्देशों का कड़ाई से पालन करें।";
      p3 = "हमेशा व्यक्तिगत सुरक्षा उपकरण (PPE) पहनें: रासायनिक प्रतिरोधी दस्ताने, मास्क और आंखों की सुरक्षा।";
      p4 = "तेज हवा, अत्यधिक गर्मी या बारिश से ठीक पहले छिड़काव न करें; खुले जल स्रोतों के पास छिड़काव से बचें।";
      p5 = "कीटनाशक प्रतिरोध को रोकने के लिए विभिन्न क्रिया-विधि (Mode of Action) वाले कवकनाशी/कीटनाशक का बारी-बारी से उपयोग करें।";
    } else {
      p1 = "Only apply chemicals officially approved by the Directorate of Plant Protection, Quarantine & Storage (DPPQS / CIBRC) or local regulatory board.";
      p2 = "Strictly follow label claims for crop dosage, spray volume, and Pre-Harvest Intervals (PHI).";
      p3 = "Always wear personal protective equipment (PPE): chemical-resistant gloves, face mask, and eye protection.";
      p4 = "Do not spray during high winds, extreme heat, or before rains; avoid spraying near open water.";
      p5 = "Rotate fungicide/insecticide classes with different modes of action to prevent resistance.";
    }

    accordionHTML += `
      <details class="guidance-accordion">
        <summary>
          <span class="acc-header"><span class="acc-icon">🧪</span> ${chemTitle}</span>
          <span class="chevron">›</span>
        </summary>
        <div class="accordion-content">
          <div class="chemical-safety-box">
            <div class="safety-title">${safetyBoxTitle}</div>
            <ul class="safety-points">
              <li>${p1}</li>
              <li>${p2}</li>
              <li>${p3}</li>
              <li>${p4}</li>
              <li>${p5}</li>
            </ul>
          </div>
          <ul class="chemical-list">${chemItems}</ul>
        </div>
      </details>
    `;
  }

  // E. Sources & Limitations
  const hasSources = Array.isArray(sg.sources) && sg.sources.length > 0;
  if (hasSources || limitations) {
    let sourcesHTML = "";
    if (hasSources) {
      sourcesHTML = sg.sources
        .filter(s => s != null)
        .map(s => {
          if (typeof s === "string") {
            const url = safeUrl(s);
            const title = escapeHtml(s);
            if (url) {
              return `<li class="source-item"><a href="${url}" target="_blank" rel="noopener noreferrer" class="source-link">${title} <span class="ext-icon">↗</span></a></li>`;
            }
            return `<li class="source-item">${title}</li>`;
          }
          if (typeof s === "object") {
            const url = safeUrl(s.url);
            const defaultSourceTitle = isHindi ? "कृषि संदर्भ" : "Agricultural Reference";
            const title = escapeHtml(s.title || (url ? defaultSourceTitle : ""));
            if (!title && !url) return "";
            if (url) {
              return `<li class="source-item"><a href="${url}" target="_blank" rel="noopener noreferrer" class="source-link">${title || defaultSourceTitle} <span class="ext-icon">↗</span></a></li>`;
            }
            return `<li class="source-item">${title}</li>`;
          }
          return "";
        })
        .filter(Boolean)
        .join("");
    }

    const sourcesTitle = isHindi ? "📚 प्रामाणिक स्रोत एवं सीमाएं (Sources & Limitations)" : "📚 Authoritative Sources & Limitations";
    const verifDateLabel = isHindi ? "🗓️ सत्यापन तिथि:" : "🗓️ Verification Date:";
    const limitationsLabel = isHindi ? "प्रयोज्यता एवं सीमाएं (Limitations):" : "Applicability & Limitations:";

    accordionHTML += `
      <details class="guidance-accordion">
        <summary>
          <span class="acc-header"><span class="acc-icon">📚</span> ${sourcesTitle}</span>
          <span class="chevron">›</span>
        </summary>
        <div class="accordion-content">
          ${sourcesHTML ? `<ul class="sources-list">${sourcesHTML}</ul>` : ""}
          ${verificationDate ? `<p class="verif-date-tag">${verifDateLabel} <strong>${verificationDate}</strong></p>` : ""}
          ${limitations ? `<div class="limitations-box"><p><strong>${limitationsLabel}</strong> ${limitations}</p></div>` : ""}
        </div>
      </details>
    `;
  }

  // F. Alternative Predictions (Uncertainty transparency)
  if (Array.isArray(data.top_predictions) && data.top_predictions.length > 0) {
    const validPreds = data.top_predictions.filter(pred => pred && typeof pred === "object");
    if (validPreds.length > 0) {
      const topPredsHTML = validPreds.map((pred, i) => {
        const rawLbl = String(pred.label || "").replace(/_/g, " ");
        const lblDisplay = isHindi ? translateDisease(rawLbl, "hi") : rawLbl;
        const lbl = escapeHtml(lblDisplay);
        const c = typeof pred.confidence === "number" ? pred.confidence.toFixed(1) : "0.0";
        return `
          <div class="pred-row">
            <span class="pred-label">${i + 1}. ${lbl}</span>
            <span class="pred-conf">${c}%</span>
          </div>
        `;
      }).join("");

      const otherPredsTitle = isHindi ? `🔍 अन्य संभावित मिलान (${validPreds.length}) (Alternative Predictions)` : `🔍 Other Possible Predictions (${validPreds.length})`;
      const predIntroText = isHindi ? "दृश्य संभावना के आधार पर अन्य संभावित रोग वर्ग:" : "Alternative condition classes ranked by visual probability:";

      if (topPredsHTML) {
        accordionHTML += `
          <details class="guidance-accordion">
            <summary>
              <span class="acc-header"><span class="acc-icon">🔍</span> ${otherPredsTitle}</span>
              <span class="chevron">›</span>
            </summary>
            <div class="accordion-content">
              <p class="pred-intro">${predIntroText}</p>
              <div class="top-predictions-container">${topPredsHTML}</div>
            </div>
          </details>
        `;
      }
    }
  }

  const cropLabel = isHindi ? "फसल:" : "Crop:";
  const simLabel = isHindi ? "दृश्य पैटर्न समानता (Visual Similarity):" : "Visual Pattern Similarity:";
  const symptomsTitle = isHindi ? "🔍 देखे गए लक्षण और कारण (Observed Symptoms & Cause)" : "🔍 Observed Symptoms & Cause";
  const recommendationHeader = isHindi ? "💡 मुख्य कृषि अनुशंसा (Key Recommendation)" : "💡 Key Agricultural Recommendation";
  const protocolHeader = isHindi ? "विस्तृत मार्गदर्शन एवं फील्ड प्रोटोकॉल" : "Detailed Guidance & Field Protocol";
  const toggleBtnText = isHindi ? "सभी खोलें/बंद करें" : "Toggle All";
  const viewHistoryText = isHindi ? "📜 इतिहास लॉग में पूर्वानुमान देखें" : "📜 View Prediction in History Log";

  // Assemble Complete Farmer Result Screen
  const finalHTML = `
    <div class="result-card category-${category}">
      <!-- Header with Status and Verification Badges -->
      <div class="result-header">
        ${statusBadge}
        ${verifBadge}
      </div>

      <!-- Detected Crop & Condition Title -->
      <div class="condition-headline">
        <h2 class="condition-name">${conditionName}</h2>
        <div class="crop-tag">${cropLabel} <strong>${cropName}</strong></div>
      </div>

      <!-- Visual Similarity Meter -->
      <div class="confidence-container">
        <div class="confidence-info">
          <span>${simLabel}</span>
          <span class="confidence-score">${confidence}%</span>
        </div>
        <div class="confidence-track">
          <div class="confidence-bar" style="width: ${Math.min(Math.max(confidenceVal, 0), 100)}%;"></div>
        </div>
      </div>

      <!-- Category Context Banner -->
      ${categoryBannerHTML}

      <!-- Symptoms & Cause (if verified & available) -->
      ${symptomsAndCause ? `
        <div class="symptoms-box">
          <div class="symptoms-title">${symptomsTitle}</div>
          <p>${symptomsAndCause}</p>
        </div>
      ` : ""}

      <!-- Primary Farmer Solution (Always Visible Without Expanding Accordions) -->
      <div class="primary-solution-box">
        <div class="primary-solution-header">${recommendationHeader}</div>
        <p class="primary-solution-text">${escapeHtml(data.solution)}</p>
      </div>

      <!-- Accordion Header with Toggle All -->
      <div class="accordion-section-header">
        <span class="section-title">${protocolHeader}</span>
        <button type="button" class="accordion-toggle-btn" id="toggleAllAccordions">${toggleBtnText}</button>
      </div>

      <!-- Expandable Accordion Group -->
      <div class="accordion-group">
        ${accordionHTML}
      </div>

      <!-- Optional View in History Link Button -->
      ${data.saved_to_history ? `
        <button type="button" class="view-history-link-btn" id="viewHistoryFromPredictionBtn">
          ${viewHistoryText}
        </button>
      ` : ''}
    </div>
  `;

  if (target) {
    target.innerHTML = finalHTML;
    initAccordionControls(target, activeLang);

    const viewHistoryBtn = target.querySelector("#viewHistoryFromPredictionBtn");
    if (viewHistoryBtn) {
      viewHistoryBtn.addEventListener("click", () => {
        showSection("history");
        loadHistory();
      });
    }
  }

  return finalHTML;
}


// ---------------- ANALYZE BUTTON ----------------
if (analyseBtn) {
  analyseBtn.addEventListener("click", async () => {
    if (!selectedFile) {
      const alertMsg = (currentLang === "hi") ? I18N.hi.uploadFirstAlert : I18N.en.uploadFirstAlert;
      alert(alertMsg);
      return;
    }

    if (resultBox) {
      const spinnerMsg = (currentLang === "hi") ? I18N.hi.analyzingSpinner : I18N.en.analyzingSpinner;
      resultBox.innerHTML = `
        <div class="analyzing-spinner">
          <div class="spinner-icon">🌱</div>
          <p>${spinnerMsg}</p>
        </div>
      `;
    }

    const formData = new FormData();
    formData.append("file", selectedFile);

    try {
      const response = await fetch(`${BACKEND_URL}/predict`, {
        method: "POST",
        body: formData
      });

      let data = null;
      try {
        data = await response.json();
      } catch (parseErr) {
        // Non-JSON response (e.g. 502/504 proxy error)
      }

      if (!response.ok || (data && data.error)) {
        let errorMsg = (currentLang === "hi") ? "सर्वर त्रुटि" : "Server error";
        if (data) {
          if (typeof data.detail === "string") {
            errorMsg = data.detail;
          } else if (Array.isArray(data.detail) && data.detail.length > 0) {
            errorMsg = data.detail.map(d => d.msg || JSON.stringify(d)).join("; ");
          } else if (data.error) {
            errorMsg = data.error;
          } else if (data.message) {
            errorMsg = data.message;
          }
        } else {
          errorMsg = (currentLang === "hi") ? `सर्वर त्रुटि (${response.status})` : `Server error (${response.status})`;
        }

        if (resultBox) {
          resultBox.innerHTML = `<p class="error">❌ ${escapeHtml(errorMsg)}</p>`;
        }
        return;
      }

      // Render Farmer-Friendly Structured Prediction Result
      renderPredictionResult(data, null, currentLang);

    } catch (err) {
      if (resultBox) {
        const connErrPrefix = (currentLang === "hi") ? "कनेक्शन त्रुटि:" : "Connection error:";
        resultBox.innerHTML = `<p class="error">❌ ${connErrPrefix} ${escapeHtml(err.message)}</p>`;
      }
      console.error(err);
    }
  });
}


// ---------------- HISTORY & NAVIGATION LOGIC ----------------

/**
 * Return an appropriate, safe emoji glyph for a given crop name.
 * Avoids broken external image URLs and server filesystem paths.
 */
function getCropGlyph(cropName) {
  if (!cropName) return "🌿";
  const c = String(cropName).toLowerCase();
  if (c.includes("rice") || c.includes("wheat") || c.includes("paddy")) return "🌾";
  if (c.includes("corn") || c.includes("maize")) return "🌽";
  if (c.includes("potato")) return "🥔";
  if (c.includes("tomato")) return "🍅";
  if (c.includes("apple")) return "🍎";
  if (c.includes("grape")) return "🍇";
  if (c.includes("cherry")) return "🍒";
  if (c.includes("chili") || c.includes("chilli") || c.includes("pepper")) return "🌶️";
  if (c.includes("peach")) return "🍑";
  if (c.includes("orange") || c.includes("citrus")) return "🍊";
  if (c.includes("strawberry")) return "🍓";
  if (c.includes("soybean") || c.includes("bean")) return "🌱";
  return "🌿";
}

/**
 * Format ISO datetime string into human-friendly, localized display.
 */
function formatTimestamp(isoString, lang = currentLang) {
  if (!isoString) return (lang === "hi") ? "तारीख अज्ञात" : "Date unknown";
  try {
    const d = new Date(isoString);
    if (isNaN(d.getTime())) return escapeHtml(String(isoString));
    const locale = (lang === "hi") ? "hi-IN" : "en-US";
    return d.toLocaleString(locale, {
      year: "numeric",
      month: "short",
      day: "numeric",
      hour: "numeric",
      minute: "2-digit",
      hour12: true
    });
  } catch (e) {
    return escapeHtml(String(isoString));
  }
}

/**
 * Switch views between Leaf Analysis, Supported Crops, and Prediction History.
 */
function showSection(sectionName) {
  const sections = {
    analysis: { el: analysisSection, btn: navAnalysisBtn },
    supported: { el: supportedSection, btn: navSupportedBtn },
    history: { el: historySection, btn: navHistoryBtn }
  };
  const target = sections[sectionName] ? sectionName : "analysis";
  Object.entries(sections).forEach(([key, pair]) => {
    const active = key === target;
    if (pair.el) pair.el.style.display = active ? "block" : "none";
    if (pair.btn) {
      pair.btn.classList.toggle("active", active);
      pair.btn.setAttribute("aria-selected", String(active));
    }
  });
}

/**
 * Render prediction history records into responsive cards with Hindi & English support.
 * - Enforces newest-first sorting by timestamp.
 * - Safely handles missing/null fields and prevents XSS.
 * - Renders clear empty state when no items exist.
 * - Never discloses server filesystem paths.
 */
function renderHistoryList(historyData, targetElement = null, lang = currentLang) {
  const activeLang = (lang === "hi") ? "hi" : "en";
  const isHindi = activeLang === "hi";

  // Cache history data for immediate re-rendering on language switch
  if (Array.isArray(historyData)) {
    lastHistoryData = historyData;
  }

  if (!historyData || !Array.isArray(historyData) || historyData.length === 0) {
    const emptyTitle = isHindi ? I18N.hi.emptyHistoryTitle : I18N.en.emptyHistoryTitle;
    const emptyDesc = isHindi ? I18N.hi.emptyHistoryDesc : I18N.en.emptyHistoryDesc;
    const emptyHint = isHindi ? I18N.hi.emptyHistoryHint : I18N.en.emptyHistoryHint;
    const startBtnText = isHindi ? I18N.hi.startNewAnalysisBtn : I18N.en.startNewAnalysisBtn;

    const emptyHTML = `
      <div class="history-empty-state">
        <div class="empty-icon" aria-hidden="true">📂</div>
        <h3 class="empty-title">${emptyTitle}</h3>
        <p class="empty-desc">${emptyDesc}</p>
        <p class="empty-hint">${emptyHint}</p>
        <button id="emptyStateStartBtn" class="main-upload-btn btn-sm">
          <span>${startBtnText}</span>
        </button>
      </div>
    `;
    if (targetElement) {
      targetElement.innerHTML = emptyHTML;
      const emptyBtn = targetElement.querySelector("#emptyStateStartBtn");
      if (emptyBtn) {
        emptyBtn.addEventListener("click", () => showSection("analysis"));
      }
    }
    return emptyHTML;
  }

  // Defensive sort newest first (descending timestamp)
  const sorted = [...historyData].sort((a, b) => {
    const tA = (a && a.created_at) ? new Date(a.created_at).getTime() : 0;
    const tB = (b && b.created_at) ? new Date(b.created_at).getTime() : 0;
    return (isNaN(tB) ? 0 : tB) - (isNaN(tA) ? 0 : tA);
  });

  const cardsHTML = sorted.map(item => {
    if (!item || typeof item !== "object") return "";

    const rawCrop = item.crop_name || "Unknown Crop";
    const cropDisplay = isHindi ? translateCrop(rawCrop, "hi") : rawCrop;
    const cropName = escapeHtml(cropDisplay);

    const rawDisease = (item.disease_name || "").trim();
    const isHealthy = rawDisease.toLowerCase() === "none" || rawDisease.toLowerCase() === "healthy";
    
    let conditionDisplay = "";
    if (isHealthy) {
      conditionDisplay = isHindi ? "स्वस्थ पत्तियां (Healthy Foliage)" : "Healthy Foliage";
    } else {
      const cleanDisease = rawDisease ? rawDisease.replace(/_/g, " ") : "Unspecified Condition";
      const translatedDisease = isHindi ? translateDisease(cleanDisease, "hi") : cleanDisease;
      conditionDisplay = escapeHtml(translatedDisease);
      if (!isHindi) {
        conditionDisplay = conditionDisplay.charAt(0).toUpperCase() + conditionDisplay.slice(1);
      }
    }

    const confidenceVal = (typeof item.confidence === "number" && !isNaN(item.confidence))
      ? item.confidence.toFixed(1)
      : "0.0";
    
    const formattedTime = formatTimestamp(item.created_at, activeLang);
    const filenameDisplay = escapeHtml(item.filename || (isHindi ? "अपलोड की गई तस्वीर" : "Uploaded image"));
    const idDisplay = escapeHtml(item.id || "N/A");
    const hasGuidance = Boolean(item.has_guidance);
    const cropGlyph = getCropGlyph(item.crop_name);

    const matchBadgeText = isHindi ? `📊 <strong>${confidenceVal}%</strong> दृश्य समानता` : `📊 <strong>${confidenceVal}%</strong> Visual Similarity`;
    const assessmentBadgeText = isHindi ? "प्रारंभिक जांच (Preliminary Screening)" : "Preliminary Screening";
    const guidanceBadgeText = hasGuidance
      ? (isHindi ? "✓ संरचित मार्गदर्शन" : "✓ Structured Guidance")
      : (isHindi ? "ℹ️ सामान्य सलाह" : "ℹ️ General Advisory");

    const similarityNoteText = isHindi
      ? "दृश्य समानता मॉडल के पैटर्न मिलान को दर्शाती है, यह पुष्ट नैदानिक निश्चितता नहीं है।"
      : "Visual similarity reflects model pattern match, not diagnostic certainty.";

    const drawerSummaryText = isHindi ? "पूर्वानुमान विवरण और नोट्स" : "Prediction Details & Notes";
    const labelFile = isHindi ? "विश्लेषित फ़ाइल:" : "File Analyzed:";
    const labelAssessment = isHindi ? "मूल्यांकन परिणाम:" : "Assessment Result:";
    const labelGuidance = isHindi ? "मार्गदर्शन उपलब्धता:" : "Guidance Availability:";
    const labelRecord = isHindi ? "रिकॉर्ड संदर्भ:" : "Record Reference:";

    let assessmentVal = "";
    if (isHealthy) {
      assessmentVal = isHindi
        ? "स्वस्थ पत्तियां — जांच के दौरान पत्तियों पर कोई दृश्य घाव या लक्षण नहीं पाए गए।"
        : "Healthy Foliage — No visible foliar lesions detected during screening.";
    } else {
      assessmentVal = isHindi
        ? "रोग पैटर्न पाया गया — जांच में दृश्य लक्षणों की पहचान की गई।"
        : "Disease Pattern Detected — Screening identified visual symptoms.";
    }

    let guidanceVal = "";
    if (hasGuidance) {
      guidanceVal = isHindi
        ? "इस स्थिति के लिए सत्यापित कृषि प्रबंधन मार्गदर्शन उपलब्ध है।"
        : "Verified agronomic management guidance is available for this condition.";
    } else {
      guidanceVal = isHindi
        ? "सामान्य सलाह। मानक कृषि विस्तार अधिकारी (KVK) से परामर्श अनुशंसित है।"
        : "General advisory. Standard agricultural extension consultation recommended.";
    }

    let adviceText = "";
    if (isHealthy) {
      adviceText = isHindi
        ? "नियमित फसल निगरानी, संतुलित पोषण और उचित जल निकासी बनाए रखें। एआई जांच अव्यक्त संक्रमणों की पूर्ण अनुपस्थिति की गारंटी नहीं देती है।"
        : "Maintain standard crop scouting, balanced fertilization, and good field drainage. AI screening does not guarantee complete absence of latent infections.";
    } else {
      adviceText = isHindi
        ? "रासायनिक उपचार लागू करने से पहले हमेशा स्थानीय कृषि विस्तार अधिकारी (कृषि विज्ञान केंद्र - KVK) से एआई जांच परिणामों की पुष्टि करें।"
        : "Always cross-verify AI screening results with a local agricultural extension officer (KVK) before applying chemical treatments.";
    }

    return `
      <article class="history-card ${isHealthy ? 'history-card-healthy' : 'history-card-diseased'}" data-id="${idDisplay}">
        <div class="history-card-header">
          <div class="history-thumbnail-avatar" aria-hidden="true">${cropGlyph}</div>
          <div class="history-header-meta">
            <span class="history-crop-badge">${cropName}</span>
            <h3 class="history-condition-title">${conditionDisplay}</h3>
            <div class="history-timestamp">
              <span class="icon" aria-hidden="true">🕒</span>
              <time datetime="${escapeHtml(item.created_at || '')}">${formattedTime}</time>
            </div>
          </div>
        </div>

        <div class="history-badges-row">
          <span class="history-badge match-badge" title="Model similarity score">
            ${matchBadgeText}
          </span>
          <span class="history-badge assessment-badge">
            ${assessmentBadgeText}
          </span>
          <span class="history-badge ${hasGuidance ? 'guidance-avail-badge' : 'guidance-gen-badge'}">
            ${guidanceBadgeText}
          </span>
        </div>

        <p class="history-similarity-note">
          ${similarityNoteText}
        </p>

        <details class="history-details-drawer">
          <summary class="history-details-summary">
            <span>${drawerSummaryText}</span>
            <span class="accordion-arrow" aria-hidden="true">▾</span>
          </summary>
          <div class="history-details-body">
            <div class="history-detail-row">
              <span class="detail-label">${labelFile}</span>
              <span class="detail-value">${filenameDisplay}</span>
            </div>
            <div class="history-detail-row">
              <span class="detail-label">${labelAssessment}</span>
              <span class="detail-value">${assessmentVal}</span>
            </div>
            <div class="history-detail-row">
              <span class="detail-label">${labelGuidance}</span>
              <span class="detail-value">${guidanceVal}</span>
            </div>
            <div class="history-detail-row">
              <span class="detail-label">${labelRecord}</span>
              <span class="detail-value mono-text">${idDisplay}</span>
            </div>
            <div class="history-action-advice">
              <span class="icon" aria-hidden="true">💡</span>
              <div class="advice-text">
                ${adviceText}
              </div>
            </div>
          </div>
        </details>
      </article>
    `;
  }).join("");

  const countBarText = isHindi
    ? `<span>${sorted.length} सहेजे गए पूर्वानुमान दिखाए जा रहे हैं (नवीनतम पहले)</span>`
    : `<span>Showing ${sorted.length} saved prediction${sorted.length === 1 ? '' : 's'} (newest first)</span>`;

  const finalHTML = `
    <div class="history-count-bar">
      ${countBarText}
    </div>
    <div class="history-list" role="list">
      ${cardsHTML}
    </div>
  `;

  if (targetElement) {
    targetElement.innerHTML = finalHTML;
  }

  return finalHTML;
}

/**
 * Fetch prediction history from backend API and render list.
 */
async function loadHistory() {
  if (!historyContent) return;

  const isHindi = currentLang === "hi";
  const loadingMsg = isHindi ? I18N.hi.loadingHistory : I18N.en.loadingHistory;

  historyContent.innerHTML = `
    <div class="history-loading">
      <div class="spinner-icon" aria-hidden="true">🌱</div>
      <p>${loadingMsg}</p>
    </div>
  `;

  try {
    const response = await fetch(`${BACKEND_URL}/history`);
    if (response.status === 403) {
      const restrictedMsg = isHindi
        ? "सार्वजनिक तैनाती में साझा पूर्वानुमान इतिहास प्रतिबंधित है क्योंकि व्यक्तिगत उपयोगकर्ता खाते सक्रिय नहीं हैं।"
        : "Shared prediction history is restricted in this public deployment because individual user accounts are not enabled.";
      throw new Error(restrictedMsg);
    }
    if (!response.ok) {
      const errFail = isHindi ? `इतिहास लोड करने में विफल (${response.status})` : `Failed to load history (${response.status})`;
      throw new Error(errFail);
    }
    const data = await response.json();
    renderHistoryList(data, historyContent, currentLang);
  } catch (err) {
    const unableTitle = isHindi ? I18N.hi.unableHistoryTitle : I18N.en.unableHistoryTitle;
    const retryText = isHindi ? I18N.hi.retryBtn : I18N.en.retryBtn;
    const connErrMsg = isHindi ? "कनेक्शन त्रुटि" : "Connection error";

    historyContent.innerHTML = `
      <div class="history-error">
        <div class="error-icon" aria-hidden="true">⚠️</div>
        <h3>${unableTitle}</h3>
        <p class="error-detail">${escapeHtml(err.message || connErrMsg)}</p>
        <button id="retryHistoryBtn" class="btn-retry">${retryText}</button>
      </div>
    `;
    const retryBtn = historyContent.querySelector("#retryHistoryBtn");
    if (retryBtn) {
      retryBtn.addEventListener("click", () => loadHistory());
    }
  }
}

/**
 * Filter supported crops catalog by crop name, condition, or alias (English & Hindi).
 */
function filterSupportedCrops(crops, query = "", lang = currentLang) {
  if (!Array.isArray(crops)) return [];
  const q = String(query || "").trim().toLowerCase();
  if (!q) return crops;

  const isHindi = lang === "hi";
  return crops.reduce((acc, cropEntry) => {
    if (!cropEntry || typeof cropEntry !== "object") return acc;
    const rawCrop = String(cropEntry.crop || "");
    const cropDisplay = isHindi ? translateCrop(rawCrop, "hi") : rawCrop;
    const cropMatches = rawCrop.toLowerCase().includes(q) || cropDisplay.toLowerCase().includes(q);

    const conditions = Array.isArray(cropEntry.conditions) ? cropEntry.conditions : [];
    if (cropMatches) {
      acc.push(cropEntry);
      return acc;
    }

    const matchingConditions = conditions.filter((cond) => {
      if (!cond || typeof cond !== "object") return false;
      const condName = String(cond.condition || "");
      const condDisplay = isHindi ? translateDisease(condName, "hi") : condName;
      const canonical = String(cond.canonical_label || "");
      const aliases = Array.isArray(cond.aliases) ? cond.aliases.join(" ") : "";
      return (
        condName.toLowerCase().includes(q) ||
        condDisplay.toLowerCase().includes(q) ||
        canonical.toLowerCase().includes(q) ||
        aliases.toLowerCase().includes(q)
      );
    });

    if (matchingConditions.length > 0) {
      acc.push({
        ...cropEntry,
        conditions: matchingConditions
      });
    }
    return acc;
  }, []);
}

/**
 * Render the Supported Crops & Diseases summary metrics and expandable crop-wise list.
 * - Safe against XSS and null/malformed fields.
 * - Displays grouped duplicate aliases transparently.
 * - Supports live English/Hindi switching and search filtering.
 */
function renderSupportedCrops(catalogData, targetElement = null, lang = currentLang, query = "", expandAll = false, statsElement = supportedStats) {
  const activeLang = (lang === "hi") ? "hi" : "en";
  const isHindi = activeLang === "hi";
  const dict = I18N[activeLang];

  if (catalogData && typeof catalogData === "object") {
    lastCatalogData = catalogData;
  }

  const crops = (catalogData && Array.isArray(catalogData.crops)) ? catalogData.crops : [];
  const rawCount = (catalogData && typeof catalogData.raw_class_count === "number") ? catalogData.raw_class_count : 0;
  const canonicalCount = (catalogData && typeof catalogData.canonical_class_count === "number") ? catalogData.canonical_class_count : 0;
  const aliasPairsCount = (catalogData && typeof catalogData.duplicate_alias_pairs_count === "number") ? catalogData.duplicate_alias_pairs_count : 0;
  const cropCount = (catalogData && typeof catalogData.crop_count === "number") ? catalogData.crop_count : crops.length;

  const statsHTML = `
    <div class="stat-pill">
      <span class="stat-value">${escapeHtml(String(cropCount))}</span>
      <span class="stat-label">${escapeHtml(dict.statCrops)}</span>
    </div>
    <div class="stat-pill">
      <span class="stat-value">${escapeHtml(String(canonicalCount))}</span>
      <span class="stat-label">${escapeHtml(dict.statCanonical)}</span>
    </div>
    <div class="stat-pill">
      <span class="stat-value">${escapeHtml(String(rawCount))}</span>
      <span class="stat-label">${escapeHtml(dict.statRaw)}</span>
    </div>
    <div class="stat-pill">
      <span class="stat-value">${escapeHtml(String(aliasPairsCount))}</span>
      <span class="stat-label">${escapeHtml(dict.statAliases)}</span>
    </div>
  `;

  if (statsElement) {
    statsElement.innerHTML = statsHTML;
  }

  const filtered = filterSupportedCrops(crops, query, activeLang);
  const autoOpen = Boolean(expandAll || String(query || "").trim().length > 0);

  let listHTML = "";
  if (filtered.length === 0) {
    listHTML = `
      <div class="history-empty">
        <p>${escapeHtml(dict.noMatchingCrops)}</p>
      </div>
    `;
  } else {
    listHTML = filtered.map((cropEntry) => {
      const rawCrop = String(cropEntry.crop || "Unknown");
      const cropLabel = escapeHtml(isHindi ? translateCrop(rawCrop, "hi") : rawCrop);
      const glyph = getCropGlyph(rawCrop);
      const conditions = Array.isArray(cropEntry.conditions) ? cropEntry.conditions : [];
      const countText = `${conditions.length} ${dict.conditionsCountSuffix}`;
      const rawCropCount = (typeof cropEntry.raw_count === "number" && cropEntry.raw_count !== cropEntry.canonical_count)
        ? ` · ${cropEntry.raw_count} raw`
        : "";

      const itemsHTML = conditions.map((cond) => {
        const rawCond = String(cond.condition || "Unknown");
        const displayCond = isHindi ? translateDisease(rawCond, "hi") : rawCond;
        const badgeClass = cond.is_healthy ? "cond-badge-healthy" : (cond.is_rotten ? "cond-badge-rotten" : "cond-badge-disease");
        const badgeText = cond.is_healthy ? dict.healthyTag : (cond.is_rotten ? dict.rottenTag : dict.diseaseTag);
        const aliases = Array.isArray(cond.aliases) ? cond.aliases.filter(Boolean) : [];
        const aliasHTML = aliases.length > 0
          ? `<div class="crop-alias-note">${escapeHtml(dict.aliasMergedLabel)} <code>${escapeHtml(aliases.join(", "))}</code></div>`
          : "";
        return `
          <li class="crop-condition-item">
            <div class="crop-condition-main">
              <span class="crop-condition-name">${escapeHtml(displayCond)}</span>
              <span class="crop-condition-badge ${badgeClass}">${escapeHtml(badgeText)}</span>
            </div>
            ${aliasHTML}
          </li>
        `;
      }).join("");

      return `
        <details class="crop-accordion"${autoOpen ? " open" : ""}>
          <summary class="crop-accordion-summary">
            <span class="crop-summary-left">
              <span class="crop-glyph" aria-hidden="true">${glyph}</span>
              <span class="crop-summary-name">${cropLabel}</span>
            </span>
            <span class="crop-summary-count">${escapeHtml(countText + rawCropCount)}</span>
          </summary>
          <ul class="crop-condition-list">
            ${itemsHTML}
          </ul>
        </details>
      `;
    }).join("");
  }

  if (targetElement) {
    targetElement.innerHTML = listHTML;
  }
  return { statsHTML, listHTML, matchCount: filtered.length };
}

/**
 * Fetch supported crops catalog from backend and cache for instant language switching.
 */
async function loadSupportedCrops() {
  if (!supportedCropsList) return;
  if (lastCatalogData) {
    renderSupportedCrops(lastCatalogData, supportedCropsList, currentLang, supportedSearchQuery, supportedExpandAll);
    return;
  }

  const isHindi = currentLang === "hi";
  const loadingMsg = isHindi ? I18N.hi.loadingCatalog : I18N.en.loadingCatalog;
  supportedCropsList.innerHTML = `
    <div class="history-loading">
      <div class="spinner-icon" aria-hidden="true">🌱</div>
      <p>${escapeHtml(loadingMsg)}</p>
    </div>
  `;

  try {
    const response = await fetch(`${BACKEND_URL}/supported-crops`);
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    const data = await response.json();
    renderSupportedCrops(data, supportedCropsList, currentLang, supportedSearchQuery, supportedExpandAll);
  } catch (err) {
    const unableTitle = isHindi ? I18N.hi.unableCatalogTitle : I18N.en.unableCatalogTitle;
    const retryText = isHindi ? I18N.hi.retryBtn : I18N.en.retryBtn;
    supportedCropsList.innerHTML = `
      <div class="history-error">
        <div class="error-icon" aria-hidden="true">⚠️</div>
        <h3>${escapeHtml(unableTitle)}</h3>
        <p class="error-detail">${escapeHtml(err.message || "Connection error")}</p>
        <button id="retryCatalogBtn" class="btn-retry">${escapeHtml(retryText)}</button>
      </div>
    `;
    const retryBtn = supportedCropsList.querySelector("#retryCatalogBtn");
    if (retryBtn) {
      retryBtn.addEventListener("click", () => loadSupportedCrops());
    }
  }
}

// Attach Navigation Event Listeners
const navTabOrder = [navAnalysisBtn, navSupportedBtn, navHistoryBtn].filter(Boolean);
if (navTabOrder.length > 0) {
  navTabOrder.forEach((btn, idx) => {
    btn.addEventListener("keydown", (e) => {
      let nextIdx = null;
      if (e.key === "ArrowRight") nextIdx = (idx + 1) % navTabOrder.length;
      else if (e.key === "ArrowLeft") nextIdx = (idx - 1 + navTabOrder.length) % navTabOrder.length;
      else if (e.key === "Home") nextIdx = 0;
      else if (e.key === "End") nextIdx = navTabOrder.length - 1;
      if (nextIdx !== null) {
        e.preventDefault();
        const targetBtn = navTabOrder[nextIdx];
        targetBtn.focus();
        targetBtn.click();
      }
    });
  });
}

if (navAnalysisBtn) {
  navAnalysisBtn.addEventListener("click", () => showSection("analysis"));
}
if (navSupportedBtn) {
  navSupportedBtn.addEventListener("click", () => {
    showSection("supported");
    loadSupportedCrops();
  });
}
if (backFromSupportedBtn) {
  backFromSupportedBtn.addEventListener("click", () => showSection("analysis"));
}
if (cropSearchInput) {
  cropSearchInput.addEventListener("input", (e) => {
    supportedSearchQuery = e.target.value || "";
    if (lastCatalogData && supportedCropsList) {
      renderSupportedCrops(lastCatalogData, supportedCropsList, currentLang, supportedSearchQuery, supportedExpandAll);
    }
  });
}
if (toggleAllCropsBtn) {
  toggleAllCropsBtn.addEventListener("click", () => {
    supportedExpandAll = !supportedExpandAll;
    const dict = I18N[currentLang] || I18N.en;
    const labelEl = document.getElementById("toggleAllCropsText");
    if (labelEl) {
      labelEl.textContent = supportedExpandAll ? dict.collapseAllCrops : dict.expandAllCrops;
    }
    if (lastCatalogData && supportedCropsList) {
      renderSupportedCrops(lastCatalogData, supportedCropsList, currentLang, supportedSearchQuery, supportedExpandAll);
    }
  });
}
if (navHistoryBtn) {
  navHistoryBtn.addEventListener("click", () => {
    showSection("history");
    loadHistory();
  });
}
if (refreshHistoryBtn) {
  refreshHistoryBtn.addEventListener("click", () => loadHistory());
}
if (backToAnalysisBtn) {
  backToAnalysisBtn.addEventListener("click", () => showSection("analysis"));
}

// Export for headless testing in Node.js
if (typeof module !== "undefined" && module.exports) {
  module.exports = {
    escapeHtml,
    safeUrl,
    renderPredictionResult,
    initAccordionControls,
    renderHistoryList,
    filterSupportedCrops,
    renderSupportedCrops,
    formatTimestamp,
    getCropGlyph,
    showSection,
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
  };
}
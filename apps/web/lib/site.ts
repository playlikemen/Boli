export const API_BASE = process.env.PUBLIC_API_BASE_URL ?? "https://boli.campusloop.space";
export const REPO_URL = "https://github.com/playlikemen/Boli";

export const VOICES = [
  { id: "preset_meera", name: "Meera", lang: "Hindi", gender: "female" },
  { id: "preset_kavya", name: "Kavya", lang: "Hindi", gender: "female" },
  { id: "preset_arjun", name: "Arjun", lang: "Hindi", gender: "male" },
  { id: "preset_rohan", name: "Rohan", lang: "Hindi", gender: "male" },
  { id: "preset_aria", name: "Aria", lang: "English (US)", gender: "female" },
  { id: "preset_james", name: "James", lang: "English (UK)", gender: "male" },
] as const;

export const MODELS = [{ id: "boli-flash-1", label: "boli-flash-1" }] as const;

// PRD section 10.6. Change the PRD first.
export const PLANS = [
  { name: "Free", price: "$0", chars: "20,000", rate: "-", overage: "Blocked", rpm: "10", clones: "0" },
  { name: "Starter", price: "$9", chars: "500,000", rate: "$18.00", overage: "$12", rpm: "60", clones: "1" },
  { name: "Creator", price: "$29", chars: "2,000,000", rate: "$14.50", overage: "$10", rpm: "180", clones: "3" },
  { name: "Pro Developer", price: "$99", chars: "10,000,000", rate: "$9.90", overage: "$8", rpm: "600", clones: "10" },
  { name: "Business", price: "$399", chars: "60,000,000", rate: "$6.65", overage: "$6", rpm: "1,800", clones: "30" },
] as const;

// Inline expression tags understood by POST /v1/audio/speech (mirrors GET /v1/expressions).
export const EXPRESSION_TAGS = {
  Delivery: ["excited", "happy", "whispers", "sad", "angry", "shouts", "calm", "serious", "nervous", "slow", "fast", "normal"],
  Reactions: ["laughs", "chuckles", "giggles", "sighs", "gasps", "hmm", "clears throat", "um", "wow", "oh", "aww"],
  Pauses: ["short pause", "pause", "long pause", "pause 2s"],
} as const;

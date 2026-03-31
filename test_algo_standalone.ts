
function humanizeAlgorithm(text: string): string {
  // 1. Synonym Replacement (Increasing Perplexity)
  const synonyms = {
    "Moreover": ["Also", "Additionally", "What's more", "Plus"],
    "Furthermore": ["In addition", "Also", "Not only that, but", "On top of that"],
    "However": ["But", "Yet", "Though", "On the other hand"],
    "Therefore": ["So", "Thus", "Consequently", "Because of this"],
    "utilize": ["use", "make use of", "apply"],
    "facilitate": ["help", "make easier", "assist"],
    "comprehensive": ["thorough", "complete", "wide-ranging"],
    "significant": ["important", "major", "notable"],
    "indicate": ["show", "suggest", "point out"],
    "consequently": ["so", "as a result", "therefore"],
    "In conclusion": ["To wrap up", "Finally", "In short", "Ultimately"],
    "essential": ["key", "crucial", "must-have", "vital"],
  };

  let transformed = text;
  Object.keys(synonyms).forEach(word => {
    const regex = new RegExp(`\\b${word}\\b`, 'gi');
    transformed = transformed.replace(regex, () => {
      const choices = synonyms[word as keyof typeof synonyms];
      return choices[Math.floor(Math.random() * choices.length)];
    });
  });

  // 2. Sentence Restructuring & Burstiness Injection
  const sentences = transformed.split(/(?<=[.!?])\s+/);
  const processedSentences = sentences.map((s, i) => {
    let modified = s.trim();
    if (!modified) return "";

    // Occasional "human noise" or fillers (Flavoring)
    if (Math.random() > 0.8) {
      const fillers = ["Basically, ", "Actually, ", "In a way, ", "To be honest, ", "Interestingly, "];
      modified = fillers[Math.floor(Math.random() * fillers.length)] + modified.charAt(0).toLowerCase() + modified.slice(1);
    }

    // Varying sentence structure: Simple Passive to Active attempt
    modified = modified.replace(/\bis being\b/g, 'is');
    modified = modified.replace(/\bhas been\b/g, 'was');

    return modified;
  });

  return processedSentences.filter(s => s).join(' ');
}

const testText = `Furthermore, AI models are becoming significantly more comprehensive in their ability to utilize human data. Moreover, they indicate essential trends in technology. However, it is being observed that some models facilitate faster learning. In conclusion, it is essential to facilitate human-AI collaboration.`;

console.log("Original Text:");
console.log(testText);
console.log("\n--- Humanizing ---");
const result = humanizeAlgorithm(testText);
console.log("\nHumanized Output:");
console.log(result);

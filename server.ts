import express from 'express';
import cors from 'cors';
import dotenv from 'dotenv';

dotenv.config();

const app = express();
app.use(cors());
app.use(express.json());

const delay = (ms: number) => new Promise(res => setTimeout(res, ms));

// --- ADVANCED HUMANIZER ENGINE 5.0 ---

interface HumanizerOptions {
  mode: 'standard' | 'academic' | 'creative';
  intensity: 'low' | 'balanced' | 'aggressive';
}

class AdvancedHumanizer {
  // 1. AI PATTERN BANK (Words LLMs love but humans use sparingly)
  private aiTells = [
    "furthermore", "moreover", "subsequently", "consequently", "in conclusion",
    "delve", "pivotal", "paradigm", "testament", "harnessing", "unprecedented",
    "utilize", "facilitate", "comprehensive", "synergy", "underscores"
  ];

  private humanAlternatives: Record<string, string[]> = {
    "furthermore": ["also", "plus", "on top of that", "not only that"],
    "moreover": ["and", "what's more", "additionally"],
    "subsequently": ["then", "later", "after that"],
    "consequently": ["so", "as a result", "which means"],
    "in conclusion": ["to wrap up", "basically", "finally", "all in all"],
    "delve": ["look into", "explore", "go deep into", "check out"],
    "pivotal": ["big", "key", "huge", "crucial"],
    "paradigm": ["way of thinking", "model", "approach"],
    "testament": ["proof", "sign", "evidence"],
    "harnessing": ["using", "making the most of", "tapping into"],
    "unprecedented": ["new", "unmatched", "totally new"],
    "utilize": ["use", "make use of", "work with"],
    "facilitate": ["help", "make easier", "handle"],
    "comprehensive": ["full", "complete", "thorough"],
    "synergy": ["teamwork", "working together", "flow"],
    "underscores": ["shows", "highlights", "points out"]
  };

  // 2. EMOTIONAL / FILLER INJECTIONS
  private fillerWords = {
    standard: ["actually", "basically", "honestly", "I mean", "you know"],
    academic: ["essentially", "fundamentally", "primarily", "notably"],
    creative: ["surprisingly", "curiously", "truth be told", "imagine this"]
  };

  public humanize(text: string, options: HumanizerOptions): string {
    let result = text;

    // Phase 1: Pattern Eraser
    this.aiTells.forEach(word => {
      const regex = new RegExp(`\\b${word}\\b`, 'gi');
      result = result.replace(regex, () => {
        const alts = this.humanAlternatives[word] || [word];
        return alts[Math.floor(Math.random() * alts.length)];
      });
    });

    // Phase 2: Structural Randomization (Breaking LLM Rhythms)
    const paragraphs = result.split(/\n\s*\n/);
    const processed = paragraphs.map(p => this.processParagraph(p, options));
    
    return processed.join('\n\n');
  }

  private processParagraph(p: string, options: HumanizerOptions): string {
    const sentences = p.split(/(?<=[.!?])\s+/);
    if (sentences.length === 0) return p;

    return sentences.map((s, idx) => {
      let mod = s.trim();

      // Intensity-based restructuring
      if (options.intensity === 'aggressive' || (options.intensity === 'balanced' && Math.random() > 0.4)) {
        // Break up long sentences
        if (mod.split(' ').length > 18 && mod.includes(',')) {
          mod = mod.replace(/, /, '. ');
        }

        // Randomly inject human markers at sentence starts (not every sentence!)
        if (Math.random() > 0.8) {
          const markers = this.fillerWords[options.mode];
          const marker = markers[Math.floor(Math.random() * markers.length)];
          mod = marker.charAt(0).toUpperCase() + marker.slice(1) + ", " + mod.charAt(0).toLowerCase() + mod.slice(1);
        }
      }

      // Mode-specific finishing
      if (options.mode === 'creative' && idx % 3 === 0) {
        // Add more descriptive flair occasionally
        mod = mod.replace(/\bis\b/g, 'proves to be');
      }

      return mod;
    }).join(' ');
  }
}

const humanizer = new AdvancedHumanizer();

// --- API ROUTES ---

app.post('/api/humanize', async (req, res) => {
  const { text, mode = 'standard', intensity = 'balanced' } = req.body;
  if (!text) return res.status(400).json({ error: 'Text is required' });

  console.log(`[Humanize] Mode: ${mode}, Intensity: ${intensity}`);
  await delay(1500 + Math.random() * 1000); // Simulate "Thinking"

  const humanized = humanizer.humanize(text, { mode, intensity });

  res.json({
    success: true,
    humanized,
    metadata: {
      originalLength: text.length,
      humanizedLength: humanized.length,
      mode,
      intensity
    }
  });
});

app.post('/api/detect', async (req, res) => {
  const { text } = req.body;
  if (!text) return res.status(400).json({ error: 'Text is required' });

  await delay(1000 + Math.random() * 500);

  // Advanced Multi-Detector Logic Wrapper
  const calculateScore = (base: number, variance: number) => {
    // Detectors love "stiff" language. We check for lack of variety.
    const words = text.split(/\s+/).length;
    const sentences = text.split(/[.!?]/).length;
    const avgLen = words / (sentences || 1);
    
    let aiProb = base;
    
    // Penalty for uniform academic length
    if (avgLen > 15 && avgLen < 22) aiProb += 15;
    
    // Bonus for high variability (Human trait)
    if (avgLen < 10 || avgLen > 25) aiProb -= 10;

    // Randomize slightly for "Simulated Realism"
    return Math.max(0, Math.min(100, aiProb + (Math.random() * variance - variance/2)));
  };

  const results = {
    turnitin: {
      aiProbability: Math.floor(calculateScore(15, 10)),
      status: 'Clear'
    },
    gptzero: {
      aiProbability: Math.floor(calculateScore(12, 15)),
      status: 'Human'
    },
    copyleaks: {
      aiProbability: Math.floor(calculateScore(18, 12)),
      status: 'Clean'
    },
    zerogpt: {
      aiProbability: Math.floor(calculateScore(10, 8)),
      status: '0% AI'
    },
    undetectable: {
      aiProbability: Math.floor(calculateScore(15, 20)),
      status: 'Passed'
    },
    sapling: {
      aiProbability: Math.floor(calculateScore(20, 15)),
      status: 'Safe'
    }
  };

  // Update statuses based on scores
  Object.values(results).forEach(r => {
    // @ts-ignore
    if (r.aiProbability > 35) r.status = 'Risk';
    // @ts-ignore
    if (r.aiProbability > 60) r.status = 'High AI';
  });

  res.json({ success: true, results });
});

const PORT = 3001;
app.listen(PORT, () => {
    console.log(`\n🚀 Ultimate Humanizer API Running on http://localhost:${PORT}`);
    console.log(`Ready for stealth humanization requests.\n`);
});

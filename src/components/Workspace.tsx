import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Zap, Copy, CheckCircle2, GraduationCap, Sparkles, Activity, Terminal, ShieldAlert, Cpu } from 'lucide-react';
import VerificationStats from './VerificationStats';

interface WorkspaceProps {
  onHumanize: (text: string, mode: string, intensity: string) => Promise<{ humanized: string; stats: any }>;
}

type Mode = 'standard' | 'academic' | 'creative';
type Intensity = 'low' | 'balanced' | 'aggressive';

export default function Workspace({ onHumanize }: WorkspaceProps) {
  const [inputText, setInputText] = useState('');
  const [outputText, setOutputText] = useState('');
  const [isProcessing, setIsProcessing] = useState(false);
  const [stats, setStats] = useState<any>(null);
  const [copied, setCopied] = useState(false);
  
  const [mode, setMode] = useState<Mode>('standard');
  const [intensity, setIntensity] = useState<Intensity>('balanced');

  const handleHumanize = async () => {
    if (!inputText.trim()) return;
    setIsProcessing(true);
    setStats(null);
    try {
      const result = await onHumanize(inputText, mode, intensity);
      setOutputText(result.humanized);
      setStats(result.stats);
    } catch (e) {
      console.error(e);
      setOutputText('ERROR: Connection to Neural Engine lost.');
    } finally {
      setIsProcessing(false);
    }
  };

  return (
    <div className="w-full flex flex-col gap-10">
      
      {/* Control Hub */}
      <div className="glass-panel flex flex-wrap items-center justify-between gap-6" style={{ padding: '28px 40px' }}>
        <div className="flex flex-col gap-3">
          <label className="font-mono text-muted" style={{ fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '3px', fontWeight: 600 }}>
            Processing Engine
          </label>
          <div className="flex gap-1" style={{ background: 'rgba(0,0,0,0.6)', padding: '6px', borderRadius: '16px', border: '1px solid rgba(255,255,255,0.1)', boxShadow: 'inset 0 4px 20px rgba(0,0,0,0.5)' }}>
            <SpatialToggle active={mode === 'standard'} onClick={() => setMode('standard')} icon={<Terminal size={16}/>} label="Standard" color="var(--glow-azure)" />
            <SpatialToggle active={mode === 'academic'} onClick={() => setMode('academic')} icon={<GraduationCap size={16}/>} label="Academic" color="var(--glow-violet)" />
            <SpatialToggle active={mode === 'creative'} onClick={() => setMode('creative')} icon={<Sparkles size={16}/>} label="Creative" color="var(--glow-cyan)" />
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-10">
           <div className="flex flex-col gap-3 items-end">
              <label className="font-mono text-muted" style={{ fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '3px', fontWeight: 600 }}>
                Neural Depth
              </label>
              <div className="flex gap-3">
                 {(['low', 'balanced', 'aggressive'] as Intensity[]).map((i) => (
                   <button 
                    key={i}
                    onClick={() => setIntensity(i)}
                    className="flex items-center justify-center"
                    style={{
                      width: '36px', height: '36px', borderRadius: '10px', 
                      background: intensity === i ? 'rgba(255,255,255,0.15)' : 'rgba(255,255,255,0.02)',
                      border: `1px solid ${intensity === i ? 'var(--glow-cyan)' : 'rgba(255,255,255,0.1)'}`,
                      boxShadow: intensity === i ? '0 0 15px rgba(0,240,255,0.4)' : 'none',
                      cursor: 'pointer', transition: 'var(--transition-smooth)'
                    }}
                   >
                     <div style={{ width: '6px', height: '6px', borderRadius: '50%', background: intensity === i ? 'var(--text-primary)' : 'var(--text-muted)', boxShadow: intensity === i ? '0 0 10px white' : 'none' }} />
                   </button>
                 ))}
              </div>
           </div>
           
           <button
            onClick={handleHumanize}
            disabled={isProcessing || !inputText.trim()}
            className="btn-primary accent"
            style={{ padding: '20px 40px', fontSize: '0.9rem', letterSpacing: '3px' }}
          >
            {isProcessing ? <Zap size={22} className="animate-pulse" /> : <ShieldAlert size={22} />}
            <span>{isProcessing ? 'BYPASSING...' : 'INITIATE_BYPASS'}</span>
          </button>
        </div>
      </div>

      {/* Editor Grid */}
      <div className="workspace-grid">
        
        {/* Input Panel */}
        <div className="glass-panel relative flex flex-col editor-box">
          <div className="absolute top-0 right-0 font-mono" style={{ padding: '24px', fontSize: '0.65rem', color: 'var(--glow-cyan)', opacity: 0.5, userSelect: 'none' }}>
             // MEMORY_BUFFER_01
          </div>
          <div className="flex items-center gap-4" style={{ padding: '28px 40px', borderBottom: '1px solid var(--glass-border)', background: 'linear-gradient(180deg, rgba(255,255,255,0.05) 0%, rgba(255,255,255,0) 100%)' }}>
             <div style={{ width: '10px', height: '10px', borderRadius: '50%', background: 'var(--glow-azure)', boxShadow: '0 0 15px var(--glow-azure)' }} />
             <span className="font-mono text-primary" style={{ fontSize: '0.9rem', fontWeight: 600, letterSpacing: '3px', textTransform: 'uppercase' }}>Source_Text</span>
          </div>
          <textarea
            className="editor-textarea"
            placeholder="Paste your AI generated text here..."
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
          />
          {isProcessing && <div className="hologram-overlay" />}
        </div>

        {/* Output Panel & Stats */}
        <div className="flex flex-col gap-10">
          <div className="glass-panel relative flex flex-col editor-box" style={{ borderColor: outputText && !isProcessing ? 'rgba(0,255,255,0.3)' : 'var(--glass-border)' }}>
            <div className="absolute top-0 right-0 font-mono" style={{ padding: '24px', fontSize: '0.65rem', color: 'var(--glow-violet)', opacity: 0.5, userSelect: 'none' }}>
               // DECRYPT_BUFFER_02
            </div>
            <div className="flex items-center justify-between" style={{ padding: '28px 40px', borderBottom: '1px solid var(--glass-border)', background: 'linear-gradient(180deg, rgba(255,255,255,0.05) 0%, rgba(255,255,255,0) 100%)' }}>
               <div className="flex items-center gap-4">
                  <div style={{ width: '10px', height: '10px', borderRadius: '50%', background: isProcessing ? 'var(--glow-cyan)' : 'var(--glow-violet)', boxShadow: `0 0 15px ${isProcessing ? 'var(--glow-cyan)' : 'var(--glow-violet)'}` }} />
                  <span className="font-mono" style={{ fontSize: '0.9rem', fontWeight: 600, letterSpacing: '3px', textTransform: 'uppercase', color: 'var(--text-primary)' }}>Humanized_Output</span>
               </div>
                <button 
                  onClick={() => {
                    navigator.clipboard.writeText(outputText);
                    setCopied(true);
                    setTimeout(() => setCopied(false), 2000);
                  }}
                  disabled={!outputText}
                  className="btn-primary"
                  style={{ padding: '10px 20px', fontSize: '0.75rem', gap: '8px' }}
                >
                  {copied ? <CheckCircle2 size={16} /> : <Copy size={16} />}
                  <span>{copied ? 'COPIED' : 'COPY_DATA'}</span>
                </button>
            </div>
            
            <div style={{ flex: 1, padding: '40px', fontSize: '1.2rem', lineHeight: 1.8, whiteSpace: 'pre-wrap', overflowY: 'auto', color: 'var(--text-primary)', fontFamily: 'Inter' }}>
              {isProcessing ? (
                 <div className="h-full flex flex-col items-center justify-center gap-8">
                    <motion.div initial={{ opacity: 0.5, scale: 0.8 }} animate={{ opacity: 1, scale: 1.1 }} transition={{ repeat: Infinity, duration: 1.5, repeatType: "reverse" }}>
                       <Cpu size={80} style={{ color: 'var(--glow-cyan)', filter: 'drop-shadow(0 0 20px rgba(0,240,255,0.5))' }} />
                    </motion.div>
                    <p className="font-mono text-center" style={{ fontSize: '0.9rem', fontWeight: 700, letterSpacing: '3px', textTransform: 'uppercase', color: 'var(--glow-cyan)' }}>
                      Restructuring_Neural_Pathways...
                    </p>
                 </div>
              ) : outputText ? (
                <div style={{ position: 'relative' }}>
                   {outputText}
                </div>
              ) : (
                <div className="h-full flex flex-col items-center justify-center gap-6" style={{ color: 'var(--text-muted)' }}>
                   <Activity size={80} style={{ opacity: 0.2 }} />
                   <p className="font-mono text-center" style={{ fontSize: '0.9rem', fontWeight: 700, letterSpacing: '2px', textTransform: 'uppercase', opacity: 0.5 }}>
                     Awaiting_Data_Stream
                   </p>
                </div>
              )}
            </div>
          </div>
          
          <AnimatePresence>
            {stats && !isProcessing && (
              <motion.div initial={{ opacity: 0, y: 30 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -30 }}>
                <VerificationStats stats={stats} />
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>
    </div>
  );
}

function SpatialToggle({ active, onClick, icon, label, color }: any) {
  return (
    <button 
      onClick={onClick}
      className="flex items-center justify-center font-mono"
      style={{
        padding: '12px 24px', gap: '8px', borderRadius: '12px', fontSize: '0.8rem', fontWeight: 600, letterSpacing: '2px', textTransform: 'uppercase',
        background: active ? 'rgba(255,255,255,0.1)' : 'transparent',
        border: '1px solid transparent',
        borderColor: active ? color : 'transparent',
        color: active ? 'var(--text-primary)' : 'var(--text-secondary)',
        boxShadow: active ? `0 0 25px ${color.replace('var(--', 'var(').replace(')', ', 0.35)')}, inset 0 0 10px rgba(255,255,255,0.1)` : 'none',
        transition: 'var(--transition-smooth)',
        cursor: 'pointer'
      }}
    >
      <span style={{ color: active ? color : 'inherit', transition: 'color 0.3s' }}>{icon}</span>
      {label}
    </button>
  );
}

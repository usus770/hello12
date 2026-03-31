import { ShieldAlert, Fingerprint, Lock, Cpu, Globe, Zap, Database, ShieldCheck } from 'lucide-react';
import { motion } from 'framer-motion';

interface VerificationStatsProps {
  stats: Record<string, { aiProbability: number; status: string }>;
}

export default function VerificationStats({ stats }: VerificationStatsProps) {
  const detectorNames: Record<string, { label: string; icon: any; color: string }> = {
    turnitin: { label: 'CORE_ENGINE', icon: <ShieldCheck size={16}/>, color: 'var(--glow-azure)' },
    gptzero: { label: 'PULSE_RADAR', icon: <Zap size={16}/>, color: 'var(--glow-violet)' },
    copyleaks: { label: 'DATA_MATRIX', icon: <Database size={16}/>, color: 'var(--glow-cyan)' },
    zerogpt: { label: 'SYNAPSE_API', icon: <Cpu size={16}/>, color: 'var(--glow-magenta)' },
    undetectable: { label: 'GHOST_PROTOCOL', icon: <Lock size={16}/>, color: 'var(--glow-cyan)' },
    sapling: { label: 'GLOBAL_NET', icon: <Globe size={16}/>, color: 'var(--glow-azure)' }
  };

  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '24px' }}>
      <div className="glass-panel col-span-full flex items-center justify-between" style={{ gridColumn: '1 / -1', padding: '24px 32px', background: 'rgba(0,0,0,0.6)' }}>
        <div className="flex items-center gap-6">
           <div className="btn-icon" style={{ width: '48px', height: '48px', border: '1px solid var(--glow-cyan)', boxShadow: '0 0 15px rgba(0, 240, 255, 0.2)', color: 'var(--glow-cyan)' }}>
              <ShieldAlert size={24} />
           </div>
           <div>
              <h3 className="font-mono" style={{ fontSize: '0.8rem', fontWeight: 700, letterSpacing: '3px', textTransform: 'uppercase', color: 'var(--text-primary)' }}>Telemetry_Analysis_Complete</h3>
              <p className="font-mono" style={{ fontSize: '0.65rem', color: 'var(--glow-cyan)', fontWeight: 700, marginTop: '8px', letterSpacing: '2px' }}>STATUS: EVASION_SUCCESSFUL</p>
           </div>
        </div>
        <div className="flex items-center gap-6 hidden md:flex" style={{ display: typeof window !== 'undefined' && window.innerWidth > 768 ? 'flex' : 'none' }}>
           <div style={{ height: '32px', width: '1px', background: 'rgba(255,255,255,0.1)' }} />
           <div className="flex flex-col items-end font-mono">
              <span className="text-[8px] font-bold text-white/30 tracking-widest" style={{ fontSize: '0.6rem', color: 'var(--text-muted)', letterSpacing: '2px' }}>ENCRYPTION_HASH</span>
              <span className="text-[10px] font-bold" style={{ fontSize: '0.75rem', color: 'var(--glow-violet)', letterSpacing: '1px', marginTop: '4px' }}>HEX-99-BYPASS</span>
           </div>
        </div>
      </div>

      {Object.entries(stats).map(([key, data]) => {
        const config = detectorNames[key.toLowerCase()] || { label: key, icon: <Fingerprint size={16}/>, color: 'var(--glow-azure)' };
        const isSafe = data.aiProbability < 30;
        const color = isSafe ? config.color : 'var(--glow-magenta)';
        
        return (
          <motion.div 
            key={key}
            whileHover={{ y: -4, scale: 1.02 }}
            className="glass-panel flex flex-col relative"
            style={{ padding: '24px', gap: '16px', background: 'rgba(10,12,16,0.5)', overflow: 'hidden' }}
          >
            <div style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '2px', background: color, boxShadow: `0 0 15px ${color}`, opacity: 0.5 }} />
            
            <div className="flex items-center justify-between">
               <div style={{ padding: '8px', borderRadius: '12px', background: 'rgba(255,255,255,0.05)', color: color }}>
                  {config.icon}
               </div>
               <div className="font-mono" style={{ padding: '6px 12px', borderRadius: '6px', fontSize: '0.6rem', fontWeight: 700, letterSpacing: '1px', textTransform: 'uppercase', background: isSafe ? 'rgba(0,240,255,0.1)' : 'rgba(255,0,255,0.1)', border: `1px solid ${isSafe ? 'rgba(0,240,255,0.2)' : 'rgba(255,0,255,0.2)'}`, color: color }}>
                  {data.status}
               </div>
            </div>
            
            <div className="flex flex-col mt-2">
               <span className="font-mono" style={{ fontSize: '0.65rem', fontWeight: 700, letterSpacing: '2px', textTransform: 'uppercase', color: 'var(--text-muted)' }}>{config.label}</span>
               <div className="flex items-baseline gap-2 mt-2">
                  <span className="font-mono" style={{ fontSize: '2rem', fontWeight: 700, letterSpacing: '-2px', color: color }}>{100 - data.aiProbability}%</span>
                  <span className="font-mono" style={{ fontSize: '0.7rem', fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-muted)', letterSpacing: '1px' }}>Human</span>
               </div>
            </div>
            
            <div style={{ position: 'relative', width: '100%', height: '4px', background: 'rgba(255,255,255,0.05)', borderRadius: '4px', overflow: 'hidden', marginTop: '8px' }}>
               <motion.div 
                  initial={{ width: 0 }}
                  animate={{ width: `${100 - data.aiProbability}%` }}
                  transition={{ duration: 1.5, ease: [0.16, 1, 0.3, 1] }}
                  style={{ position: 'absolute', top: 0, left: 0, height: '100%', borderRadius: '4px', background: color, boxShadow: `0 0 10px ${color}` }}
               />
            </div>
          </motion.div>
        );
      })}
    </div>
  );
}

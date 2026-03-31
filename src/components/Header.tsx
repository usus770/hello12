import { Fingerprint, Github, Shield, Radio, Sparkles } from 'lucide-react';
import '../index.css';

export default function Header() {
  return (
    <header className="w-full flex justify-center" style={{ padding: '24px', position: 'sticky', top: '0', zIndex: 50 }}>
      <div className="w-full glass-panel flex items-center justify-between" style={{ maxWidth: '1200px', padding: '16px 32px' }}>
        
        {/* Logo Section */}
        <div className="flex items-center gap-4 group" style={{ cursor: 'pointer' }}>
          <div className="relative">
            <div className="btn-icon" style={{ width: '48px', height: '48px', border: '1px solid var(--glow-azure)', boxShadow: '0 0 15px rgba(0, 102, 255, 0.4)' }}>
              <Fingerprint size={24} style={{ color: 'var(--glow-cyan)' }} />
            </div>
          </div>
          <div className="flex flex-col">
            <h1 style={{ fontSize: '1.25rem', fontWeight: 700, letterSpacing: '-0.5px', margin: 0 }}>
              Human<span className="gradient-text">AI</span>zer
            </h1>
            <div className="flex items-center gap-2 font-mono" style={{ fontSize: '0.65rem', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '2px', marginTop: '2px' }}>
              <Radio size={10} style={{ color: 'var(--glow-cyan)' }} /> SYSTEM_ONLINE
            </div>
          </div>
        </div>
        
        {/* Navigation */}
        <div className="flex items-center gap-8 hidden lg:flex">
          <nav className="flex items-center gap-8 font-mono" style={{ fontSize: '0.75rem', fontWeight: 500, letterSpacing: '1px' }}>
            <a href="#" className="flex items-center gap-2" style={{ color: 'var(--text-secondary)', textDecoration: 'none', transition: 'var(--transition-smooth)' }} onMouseOver={e => e.currentTarget.style.color = 'var(--text-primary)'} onMouseOut={e => e.currentTarget.style.color = 'var(--text-secondary)'}>
              <Shield size={14} style={{ color: 'var(--glow-violet)' }} /> ENGINE
            </a>
            <a href="#" className="flex items-center gap-2" style={{ color: 'var(--text-secondary)', textDecoration: 'none', transition: 'var(--transition-smooth)' }} onMouseOver={e => e.currentTarget.style.color = 'var(--text-primary)'} onMouseOut={e => e.currentTarget.style.color = 'var(--text-secondary)'}>
              <Sparkles size={14} style={{ color: 'var(--glow-cyan)' }} /> UPGRADE
            </a>
          </nav>
          
          <div style={{ height: '24px', width: '1px', background: 'rgba(255,255,255,0.1)' }}></div>
          
          <button className="flex items-center gap-2 font-mono" style={{ background: 'transparent', border: 'none', color: 'var(--text-secondary)', fontSize: '0.75rem', fontWeight: 600, letterSpacing: '1px', cursor: 'pointer', transition: 'var(--transition-smooth)' }} onMouseOver={e => e.currentTarget.style.color = 'var(--glow-azure)'} onMouseOut={e => e.currentTarget.style.color = 'var(--text-secondary)'}>
            <Github size={16} />
            <span>GITHUB</span>
          </button>
        </div>
        
      </div>
    </header>
  );
}


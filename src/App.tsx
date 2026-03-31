import Header from './components/Header';
import Workspace from './components/Workspace';
import './index.css';

function App() {
  const handleHumanizeText = async (text: string, mode: string = 'standard', intensity: string = 'balanced') => {
    try {
      const response = await fetch('http://localhost:8001/api/humanize', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ text, mode, intensity }),
      });
      
      const data = await response.json();
      
      if (!data.success) throw new Error(data.error);

      // Call the detector proxy to get comprehensive scores
      const detectRes = await fetch('http://localhost:8001/api/detect', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ text: data.humanized }),
      });
      
      const detectData = await detectRes.json();

      return {
        humanized: data.humanized,
        stats: detectData.results
      };

    } catch (err: any) {
      console.error(err);
      return {
        humanized: 'An error occurred connecting to the Python backend. Make sure uvicorn is running on port 8001.',
        stats: null
      };
    }
  };

  return (
    <>
      <div className="spatial-background">
        <div className="orb orb-1"></div>
        <div className="orb orb-2"></div>
        <div className="orb orb-3"></div>
      </div>
      
      <div className="flex flex-col relative" style={{ zIndex: 1, minHeight: '100vh' }}>
        <Header />
        
        <main className="container flex flex-col items-center" style={{ flex: 1, paddingTop: '4rem', paddingBottom: '8rem' }}>
          <div className="text-center" style={{ maxWidth: '900px', marginBottom: '4rem' }}>
            <h2 className="hero-title">
              Evade AI Detection <br/>
              <span className="gradient-text">Like Magic</span>
            </h2>
            <p style={{ color: 'var(--text-secondary)', fontSize: '1.25rem', lineHeight: 1.6, maxWidth: '700px', margin: '0 auto', fontWeight: 400 }}>
              Our multi-layered heuristic engine seamlessly humanizes AI-generated text to bypass high-precision detection algorithms like Turnitin and GPTZero.
            </p>
          </div>
          
          <Workspace onHumanize={handleHumanizeText} />
        </main>
        
        <footer className="text-center" style={{ padding: '32px 0', borderTop: '1px solid var(--glass-border)', color: 'var(--text-muted)', fontSize: '0.85rem', background: 'rgba(0,0,0,0.5)', backdropFilter: 'blur(20px)' }}>
          <span className="font-mono" style={{ textTransform: 'uppercase', letterSpacing: '1px' }}>
            &copy; {new Date().getFullYear()} HumanAIzer Interactive Engine. Build v6.0.0
          </span>
        </footer>
      </div>
    </>
  );
}

export default App;

import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Globe, Layout, Smartphone, Mail, Search, Share2, Copy, Check, Twitter, Instagram } from 'lucide-react';
import LoadingWorkspace from './LoadingWorkspace';

interface DashboardProps {
  targetUrl: string;
}

export default function Dashboard({ targetUrl }: DashboardProps) {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'social' | 'website'>('social');
  const [copied, setCopied] = useState<string | null>(null);

  useEffect(() => {
    if (!targetUrl) return;

    const fetchData = async () => {
      console.log(`[DEBUG] 🚀 Pipeline starting for: ${targetUrl}`);
      console.log(`[DEBUG] Fetching relative endpoint: /api/generate`);
      
      try {
        const response = await fetch('/api/generate', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ url: targetUrl }),
        });
        
        console.log(`[DEBUG] Backend response received. Status: ${response.status}`);
        
        if (!response.ok) {
          const errText = await response.text();
          console.error(`[DEBUG] Server returned error: ${errText}`);
          throw new Error(`Server Error (${response.status}): ${errText}`);
        }
        
        const result = await response.json();
        console.log(`[DEBUG] Generation successful:`, result);
        setData(result);
      } catch (err: any) {
        console.error(`[DEBUG] 🔥 Fetch failed:`, err);
        setError(err.message || 'An error occurred during generation.');
      }
    };

    fetchData();
  }, [targetUrl]);

  const handleCopy = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopied(id);
    setTimeout(() => setCopied(null), 2000);
  };

  const renderContent = (item: any) => {
    if (!item) return 'No content generated';
    if (typeof item === 'string') return item;
    
    // If it's a structured object (e.g. from a Recipe), pick the most relevant field
    try {
      if (item.body) return typeof item.body === 'string' ? item.body : JSON.stringify(item.body);
      if (item.content) return typeof item.content === 'string' ? item.content : JSON.stringify(item.content);
      if (item.caption) return typeof item.caption === 'string' ? item.caption : JSON.stringify(item.caption);
      if (item.hook) return typeof item.hook === 'string' ? item.hook : JSON.stringify(item.hook);
      if (item.text) return typeof item.text === 'string' ? item.text : JSON.stringify(item.text);
      return JSON.stringify(item);
    } catch (e) {
      return String(item);
    }
  };

  const renderHashtags = (hashtags: any) => {
    if (!hashtags) return null;
    const tagsArray = Array.isArray(hashtags) ? hashtags : (typeof hashtags === 'string' ? hashtags.split(/[\s,]+/) : []);
    
    return tagsArray.map((tag: string, i: number) => (
      <span key={i} className="text-xs font-mono text-white/40 bg-white/5 px-2 py-1 rounded-md">
        {tag.startsWith('#') ? tag : `#${tag}`}
      </span>
    ));
  };

  if (error) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center p-12 text-center h-screen bg-black">
        <div className="liquid-glass p-8 rounded-2xl max-w-lg border border-red-500/20">
          <h2 className="text-red-400 text-xl font-semibold mb-4">Scan Failed</h2>
          <p className="text-white/60 text-sm mb-6">{error}</p>
          <button onClick={() => window.location.reload()} className="bg-white text-black px-6 py-2 rounded-full font-medium">Return Home</button>
        </div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="flex h-screen bg-[#09090b]">
        {/* Sidebar Placeholder */}
        <div className="w-64 border-r border-white/5 flex flex-col">
          <div className="p-6 flex items-center gap-2 border-b border-white/5">
            <Globe className="w-6 h-6 text-white" />
            <span className="text-white font-semibold tracking-tight">CASVU</span>
          </div>
          <div className="p-6">
            <div className="h-4 bg-white/5 rounded w-3/4 mb-4 animate-pulse" />
            <div className="h-4 bg-white/5 rounded w-1/2 animate-pulse" />
          </div>
        </div>
        <div className="flex-1 overflow-y-auto">
          <LoadingWorkspace />
        </div>
      </div>
    );
  }

  const { brand, content } = data;

  return (
    <div className="flex h-screen bg-[#09090b] overflow-hidden text-sm">
      {/* Sidebar */}
      <aside className="w-64 border-r border-white/5 bg-black flex flex-col z-20">
        <div className="p-6 border-b border-white/5 flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-purple-600 to-blue-600 flex items-center justify-center shadow-lg">
            <Globe className="w-4 h-4 text-white" />
          </div>
          <div>
            <span className="text-white font-semibold tracking-tight block leading-none">CASVU</span>
            <span className="text-white/40 text-[10px] tracking-widest uppercase">GEO Engine</span>
          </div>
        </div>
        
        <nav className="p-4 space-y-1 flex-1">
          <button 
            onClick={() => setActiveTab('social')}
            className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl transition-all ${activeTab === 'social' ? 'bg-white/10 text-white' : 'text-white/50 hover:bg-white/5 hover:text-white'}`}
          >
            <Smartphone className="w-4 h-4" />
            <span className="font-medium">Social Transcreation</span>
          </button>
          <button 
            onClick={() => setActiveTab('website')}
            className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl transition-all ${activeTab === 'website' ? 'bg-white/10 text-white' : 'text-white/50 hover:bg-white/5 hover:text-white'}`}
          >
            <Layout className="w-4 h-4" />
            <span className="font-medium">Website Copy</span>
          </button>
          <button 
            disabled
            className="w-full flex items-center gap-3 px-4 py-3 rounded-xl text-white/20 cursor-not-allowed"
          >
            <Mail className="w-4 h-4" />
            <span className="font-medium">Email Campaigns</span>
          </button>
          <button 
            disabled
            className="w-full flex items-center gap-3 px-4 py-3 rounded-xl text-white/20 cursor-not-allowed"
          >
            <Search className="w-4 h-4" />
            <span className="font-medium">SEO Metadata</span>
          </button>
        </nav>
        
        <div className="p-6 border-t border-white/5">
          <div className="liquid-glass p-4 rounded-xl border border-white/5">
            <p className="text-white/40 text-[10px] uppercase tracking-wider mb-1">Target URL</p>
            <p className="text-white font-medium truncate" title={targetUrl}>{targetUrl}</p>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 flex flex-col relative">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,_rgba(124,58,237,0.05)_0%,_transparent_60%)] pointer-events-none" />
        
        {/* Header Bar */}
        <header className="h-20 border-b border-white/5 bg-black/50 backdrop-blur-md flex items-center justify-between px-8 z-10 sticky top-0">
          <div className="flex items-center gap-6">
            <div className="flex items-center gap-3 bg-white/5 px-4 py-2 rounded-full border border-white/10">
              <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />
              <span className="text-white font-medium">Scan Complete</span>
            </div>
            
            <div className="h-5 w-px bg-white/10" />
            
            <div className="flex gap-4">
              <div>
                <span className="text-white/40 text-[10px] uppercase tracking-widest block leading-none mb-1">Industry</span>
                <span className="text-white">{brand?.industry || 'Technology'}</span>
              </div>
              <div>
                <span className="text-white/40 text-[10px] uppercase tracking-widest block leading-none mb-1">Persona</span>
                <span className="text-white">{brand?.personas?.[0]?.name || 'Product Manager'}</span>
              </div>
            </div>
          </div>
          
          <div className="flex items-center gap-6">
            <div className="text-right">
              <span className="text-white/40 text-[10px] uppercase tracking-widest block leading-none mb-1">Citability</span>
              <span className="text-emerald-400 font-bold font-mono">95/100</span>
            </div>
          </div>
        </header>

        {/* Scrollable Area */}
        <div className="flex-1 overflow-y-auto p-8 relative z-10">
          <div className="max-w-4xl mx-auto">
            
            <AnimatePresence mode="wait">
              {activeTab === 'social' && (
                <motion.div
                  key="social"
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -10 }}
                  className="space-y-6"
                >
                  <div className="flex items-end justify-between mb-8">
                    <div>
                      <h2 className="text-3xl text-white tracking-tight mb-2">Social Transcreation</h2>
                      <p className="text-white/50">Platform-optimized content engineered for the <i>"{brand.personas[0]?.name || 'Product Manager'}"</i> persona.</p>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 gap-6">
                    {/* LinkedIn */}
                    <div className="liquid-glass rounded-2xl p-6 border border-white/5 shadow-xl">
                      <div className="flex items-center justify-between mb-6">
                        <div className="flex items-center gap-3">
                          <div className="p-2 bg-[#0077B5]/10 rounded-lg"><Twitter className="w-5 h-5 text-[#0077B5]" /></div>
                          <span className="text-white font-medium">LinkedIn Strategy</span>
                        </div>
                        <button 
                          onClick={() => handleCopy(renderContent(content.linkedin), 'li')}
                          className="liquid-glass px-4 py-2 rounded-lg flex items-center gap-2 hover:bg-white/10 transition-colors"
                        >
                          {copied === 'li' ? <><Check className="w-4 h-4 text-green-400"/> Copied</> : <><Copy className="w-4 h-4"/> Copy Text</>}
                        </button>
                      </div>
                      
                      <div className="bg-black/40 rounded-xl p-5 mb-4 text-white/80 leading-relaxed font-light whitespace-pre-wrap text-sm border border-white/5">
                        {renderContent(content.linkedin)}
                      </div>

                      <div className="flex flex-wrap gap-2">
                        {renderHashtags(content.linkedin?.hashtags)}
                      </div>
                    </div>

                    {/* Instagram */}
                    <div className="liquid-glass rounded-2xl p-6 border border-white/5 shadow-xl">
                      <div className="flex items-center justify-between mb-6">
                        <div className="flex items-center gap-3">
                          <div className="p-2 bg-pink-500/10 rounded-lg"><Instagram className="w-5 h-5 text-pink-500" /></div>
                          <span className="text-white font-medium">Instagram Caption</span>
                        </div>
                        <button 
                          onClick={() => handleCopy(renderContent(content.instagram), 'ig')}
                          className="liquid-glass px-4 py-2 rounded-lg flex items-center gap-2 hover:bg-white/10 transition-colors"
                        >
                          {copied === 'ig' ? <><Check className="w-4 h-4 text-green-400"/> Copied</> : <><Copy className="w-4 h-4"/> Copy Text</>}
                        </button>
                      </div>
                      
                      <div className="bg-black/40 rounded-xl p-5 mb-4 text-white/80 leading-relaxed font-light whitespace-pre-wrap text-sm border border-white/5">
                        {renderContent(content.instagram)}
                      </div>

                      <div className="flex flex-wrap gap-2">
                        {renderHashtags(content.instagram?.hashtags)}
                      </div>
                    </div>
                  </div>
                </motion.div>
              )}

              {activeTab === 'website' && (
                <motion.div
                  key="website"
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -10 }}
                  className="space-y-6"
                >
                  <div className="flex items-end justify-between mb-8">
                    <div>
                      <h2 className="text-3xl text-white tracking-tight mb-2">GEO Website Copy</h2>
                      <p className="text-white/50">Simulated Citability-focused passages. (Pipeline generated social primarily for this demo)</p>
                    </div>
                  </div>
                  
                  <div className="liquid-glass rounded-2xl p-8 border border-white/5 text-center">
                    <p className="text-white/40 italic">Website copy module is currently running standard transcreation. See Social tab for generated content.</p>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
            
          </div>
        </div>
      </main>
    </div>
  );
}

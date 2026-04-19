import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Plus, X, List, History, Globe, Stars, AlertCircle, CheckCircle2, Loader2, ArrowRight } from 'lucide-react';

export default function Automations() {
  const [monitoredSites, setMonitoredSites] = useState<string[]>([]);
  const [historyFiles, setHistoryFiles] = useState<string[]>([]);
  const [newUrl, setNewUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedHistory, setSelectedHistory] = useState<any>(null);

  useEffect(() => {
    fetchMonitoring();
    fetchHistory();
  }, []);

  const fetchMonitoring = async () => {
    try {
      const resp = await fetch('/api/monitoring');
      const data = await resp.json();
      setMonitoredSites(data || []);
    } catch (e) { console.error(e); }
  };

  const fetchHistory = async () => {
    try {
      const resp = await fetch('/api/history');
      const data = await resp.json();
      setHistoryFiles(data || []);
    } catch (e) { console.error(e); }
  };

  const handleAddSite = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newUrl) return;
    setLoading(true);
    try {
      const resp = await fetch('/api/monitoring/add', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url: newUrl }),
      });
      if (resp.ok) {
        setNewUrl('');
        fetchMonitoring();
      }
    } catch (e) { setError('Failed to add site'); }
    setLoading(false);
  };

  const handleRemoveSite = async (url: string) => {
    try {
      const resp = await fetch('/api/monitoring/remove', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url }),
      });
      if (resp.ok) fetchMonitoring();
    } catch (e) { console.error(e); }
  };

  const handleViewHistory = async (filename: string) => {
    try {
      const resp = await fetch(`/api/history/${filename}`);
      const data = await resp.json();
      setSelectedHistory(data);
    } catch (e) { console.error(e); }
  };

  return (
    <div className="space-y-8 pb-20">
      <header>
        <h2 className="text-3xl text-white tracking-tight mb-2">Autonomous Monitoring</h2>
        <p className="text-white/50 italic">CASVU scans these sites every 24 hours to ensure brand-aligned growth.</p>
      </header>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        {/* Left: Sites Management */}
        <div className="lg:col-span-2 space-y-6">
          <div className="liquid-glass rounded-2xl p-6 border border-white/5 shadow-xl">
            <div className="flex items-center gap-3 mb-6">
              <div className="p-2 bg-blue-500/10 rounded-lg"><Globe className="w-5 h-5 text-blue-400" /></div>
              <h3 className="text-white font-semibold">Active Watchlist</h3>
            </div>

            <form onSubmit={handleAddSite} className="flex gap-2 mb-6">
              <input 
                type="url"
                value={newUrl}
                onChange={(e) => setNewUrl(e.target.value)}
                placeholder="https://acme.com"
                className="flex-1 bg-white/5 border border-white/10 rounded-xl px-4 py-2 text-white focus:outline-none focus:ring-2 focus:ring-blue-500/20"
              />
              <button 
                type="submit" 
                disabled={loading}
                className="bg-blue-600 hover:bg-blue-500 text-white px-4 py-2 rounded-xl flex items-center gap-2 transition-all disabled:opacity-50"
              >
                {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
                Monitor
              </button>
            </form>

            <div className="space-y-2">
              {monitoredSites.map((site) => (
                <div key={site} className="flex items-center justify-between p-3 bg-black/40 rounded-xl border border-white/5 group">
                  <div className="flex items-center gap-3">
                    <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                    <span className="text-white/80">{site}</span>
                  </div>
                  <button 
                    onClick={() => handleRemoveSite(site)}
                    className="p-1 hover:bg-red-500/20 rounded-md text-white/20 hover:text-red-400 transition-all opacity-0 group-hover:opacity-100"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>
              ))}
              {monitoredSites.length === 0 && (
                <div className="text-center py-8 text-white/20 italic">No sites monitored.</div>
              )}
            </div>
          </div>

          {selectedHistory && (
            <motion.div 
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="liquid-glass rounded-2xl p-6 border border-blue-500/20 shadow-2xl"
            >
              <div className="flex items-center justify-between mb-4 border-b border-white/5 pb-4">
                <div>
                  <h4 className="text-white font-bold">{selectedHistory.brand_name} Daily Drop</h4>
                  <p className="text-white/40 text-xs">{new Date(selectedHistory.timestamp).toLocaleString()}</p>
                </div>
                <button onClick={() => setSelectedHistory(null)} className="text-white/40 hover:text-white"><X className="w-5 h-5"/></button>
              </div>
              
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="p-4 bg-white/5 rounded-xl border border-white/5">
                  <span className="text-blue-400 text-[10px] font-mono uppercase tracking-widest block mb-1">LinkedIn</span>
                  <p className="text-white/80 line-clamp-4 text-sm">{selectedHistory.content?.linkedin?.body || 'No content'}</p>
                </div>
                <div className="p-4 bg-white/5 rounded-xl border border-white/5">
                  <span className="text-emerald-400 text-[10px] font-mono uppercase tracking-widest block mb-1">Website Copy</span>
                  <p className="text-white/80 line-clamp-4 text-sm">{selectedHistory.content?.website?.hero_headline || 'No content'}</p>
                </div>
              </div>
              <div className="mt-4 flex justify-end">
                <button className="flex items-center gap-2 text-blue-400 hover:text-blue-300 text-xs font-medium uppercase tracking-wider">
                  View Full Detail <ArrowRight className="w-3 h-3"/>
                </button>
              </div>
            </motion.div>
          )}
        </div>

        {/* Right: History Feed */}
        <div className="space-y-6">
          <div className="liquid-glass rounded-2xl p-6 border border-white/5 shadow-xl">
            <div className="flex items-center gap-3 mb-6">
              <div className="p-2 bg-purple-500/10 rounded-lg"><History className="w-5 h-5 text-purple-400" /></div>
              <h3 className="text-white font-semibold">Morning Drops</h3>
            </div>

            <div className="space-y-3">
              {historyFiles.map((file) => (
                <button 
                  key={file}
                  onClick={() => handleViewHistory(file)}
                  className="w-full text-left p-4 bg-white/5 hover:bg-white/10 rounded-xl border border-white/5 transition-all group"
                >
                  <div className="flex justify-between items-start mb-1">
                    <span className="text-white font-medium group-hover:text-purple-400 transition-colors truncate pr-2">
                      Drop: {file.split('_')[0]}
                    </span>
                    <Stars className="w-3 h-3 text-purple-400 animate-pulse" />
                  </div>
                  <span className="text-[10px] text-white/30 font-mono">
                    {file.split('_')[1]?.replace('.json', '')}
                  </span>
                </button>
              ))}
              {historyFiles.length === 0 && (
                <div className="text-center py-8">
                  <AlertCircle className="w-8 h-8 text-white/10 mx-auto mb-2" />
                  <p className="text-white/20 text-xs italic text-center">No drops generated yet.</p>
                </div>
              )}
            </div>
          </div>
        </div>

      </div>
    </div>
  );
}

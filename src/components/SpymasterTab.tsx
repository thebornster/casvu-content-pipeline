import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { Search, Eye, Loader2, Check, Copy, Stars, Globe, Share2 } from 'lucide-react';

interface SpymasterTabProps {
  targetUrl: string;
}

export default function SpymasterTab({ targetUrl }: SpymasterTabProps) {
  const [competitorUrls, setCompetitorUrls] = useState<string[]>(['', '', '']);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<any>(null);
  const [copied, setCopied] = useState(false);

  const handleUrlChange = (index: number, value: string) => {
    const newUrls = [...competitorUrls];
    newUrls[index] = value;
    setCompetitorUrls(newUrls);
  };

  const handleAnalyze = async () => {
    const urls = competitorUrls.filter(u => u.trim() !== '');
    if (urls.length === 0) {
      setError("Please add at least one competitor URL.");
      return;
    }
    
    setIsAnalyzing(true);
    setError(null);
    setResult(null);

    try {
      const response = await fetch('/api/spymaster', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          competitor_urls: urls,
          sme_url: targetUrl
        })
      });

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(errorText || "Analysis failed");
      }

      const data = await response.json();
      if (data.error) throw new Error(data.error);
      
      setResult(data);
    } catch (err: any) {
      console.error(err);
      setError(err.message || "Failed to analyze competitors.");
    } finally {
      setIsAnalyzing(false);
    }
  };

  const copyCounterPost = () => {
    if (result?.counter_post?.text) {
      navigator.clipboard.writeText(result.counter_post.text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-end justify-between mb-8">
        <div>
          <h2 className="text-3xl text-white tracking-tight mb-2 flex items-center gap-3">
            <Eye className="w-8 h-8 text-red-500" />
            Competitive Arbitrage <span className="text-red-500 font-mono text-sm ml-2 bg-red-500/10 px-2 py-1 rounded">SPYMASTER</span>
          </h2>
          <p className="text-white/50">Analyze competitor content, extract their winning strategies, and automatically generate a high-performing counter-post in your brand voice.</p>
        </div>
      </div>

      {/* Input Section */}
      <div className="liquid-glass rounded-2xl p-6 border border-white/5 shadow-xl">
        <h3 className="text-lg font-medium text-white mb-4 flex items-center gap-2">
          <Globe className="w-5 h-5 text-blue-400" /> Target Competitors
        </h3>
        
        <div className="space-y-3 mb-6">
          {competitorUrls.map((url, i) => (
            <div key={i} className="flex relative">
              <div className="absolute inset-y-0 left-0 pl-4 flex items-center pointer-events-none">
                <Search className="h-4 w-4 text-white/30" />
              </div>
              <input
                type="url"
                value={url}
                onChange={(e) => handleUrlChange(i, e.target.value)}
                placeholder={`Competitor URL ${i + 1}`}
                className="w-full bg-black/40 border border-white/10 rounded-xl py-3 pl-10 pr-4 text-white placeholder-white/30 focus:outline-none focus:ring-2 focus:ring-red-500/50 focus:border-red-500/50 transition-all text-sm"
              />
            </div>
          ))}
        </div>

        {error && (
          <div className="mb-4 p-4 bg-red-500/10 border border-red-500/30 rounded-xl flex items-center gap-3 text-red-400 text-sm">
            <Search className="w-5 h-5 flex-shrink-0" />
            <p>{error}</p>
          </div>
        )}

        <button
          onClick={handleAnalyze}
          disabled={isAnalyzing}
          className="w-full relative group overflow-hidden rounded-xl p-px"
        >
          <div className="absolute inset-0 bg-gradient-to-r from-red-600 via-orange-500 to-red-600 opacity-70 group-hover:opacity-100 bg-[length:200%_100%] animate-gradient transition-opacity duration-300"></div>
          <div className="relative bg-black text-white px-6 py-4 rounded-xl flex items-center justify-center gap-3 w-full transition-colors group-hover:bg-black/90">
            {isAnalyzing ? (
              <><Loader2 className="w-5 h-5 animate-spin" /> Infiltrating & Analyzing...</>
            ) : (
              <><Eye className="w-5 h-5 group-hover:text-red-400 transition-colors" /> Run Spymaster Pipeline</>
            )}
          </div>
        </button>
      </div>

      {/* Results Section */}
      {isAnalyzing && !result && (
        <div className="py-20 flex flex-col items-center justify-center space-y-4">
          <div className="relative">
            <div className="w-16 h-16 border-4 border-red-500/20 border-t-red-500 rounded-full animate-spin"></div>
            <Eye className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 w-6 h-6 text-red-500/50" />
          </div>
          <p className="text-white/60 font-mono text-sm tracking-widest uppercase animate-pulse">Extracting Alpha...</p>
        </div>
      )}

      {result && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="grid grid-cols-1 lg:grid-cols-2 gap-6"
        >
          {/* Left Column: Brief */}
          <div className="space-y-6">
            <div className="liquid-glass rounded-2xl p-6 border border-white/5 bg-black/40 shadow-xl overflow-hidden relative">
              <div className="absolute top-0 right-0 w-32 h-32 bg-blue-500/5 rounded-full blur-3xl"></div>
              
              <div className="flex items-center gap-2 mb-6">
                <Globe className="w-5 h-5 text-blue-400" />
                <h3 className="text-white font-semibold">Competitive Brief</h3>
              </div>

              <div className="space-y-5">
                <div>
                  <p className="text-white/40 uppercase tracking-wider text-[10px] mb-1">Winning Topic</p>
                  <p className="text-white font-medium text-lg leading-tight">{result.competitive_brief.core_topic}</p>
                </div>
                
                <div className="grid grid-cols-2 gap-4">
                  <div className="bg-white/5 rounded-xl p-4 border border-white/5">
                    <p className="text-white/40 uppercase tracking-wider text-[10px] mb-1">Emotional Angle</p>
                    <p className="text-white/90 text-sm">{result.competitive_brief.emotional_angle}</p>
                  </div>
                  <div className="bg-white/5 rounded-xl p-4 border border-white/5">
                    <p className="text-white/40 uppercase tracking-wider text-[10px] mb-1">Hook Strategy</p>
                    <p className="text-white/90 text-sm">{result.competitive_brief.hook_strategy}</p>
                  </div>
                </div>

                <div>
                  <p className="text-white/40 uppercase tracking-wider text-[10px] mb-2">High-Engagement Keywords</p>
                  <div className="flex flex-wrap gap-2">
                    {result.competitive_brief.key_phrases?.map((phrase: string, i: number) => (
                      <span key={i} className="px-3 py-1 bg-blue-500/10 border border-blue-500/20 text-blue-300 rounded-full text-xs font-mono">
                        {phrase}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="pt-4 border-t border-white/10">
                  <p className="text-white/40 uppercase tracking-wider text-[10px] mb-2 flex items-center justify-between">
                    Why It Works
                    <span className="text-green-400 font-mono text-[9px] bg-green-400/10 px-2 py-0.5 rounded">VERIFIED ML SIGNAL</span>
                  </p>
                  <p className="text-white/70 text-sm leading-relaxed">{result.competitive_brief.why_it_works}</p>
                </div>
              </div>
            </div>
            
            <div className="liquid-glass rounded-2xl p-6 border border-white/5 flex items-center justify-between text-sm">
              <span className="text-white/50">Top Competitor Source:</span>
              <div className="flex items-center gap-2 max-w-[60%]">
                <span className="text-white font-medium truncate">{result.top_competitor_post?.competitor_name}</span>
                <a href={result.top_competitor_post?.source} target="_blank" rel="noreferrer" className="text-blue-400 hover:text-blue-300">
                  <Share2 className="w-4 h-4" />
                </a>
              </div>
            </div>
          </div>

          {/* Right Column: Counter Post */}
          <div className="liquid-glass rounded-2xl p-0 border border-white/5 shadow-xl flex flex-col overflow-hidden relative">
            <div className="absolute top-0 right-0 w-64 h-64 bg-red-500/5 rounded-full blur-3xl pointer-events-none"></div>
            
            <div className="p-6 border-b border-white/5 flex items-center justify-between bg-black/40 z-10">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-red-500/10 rounded-lg"><Stars className="w-5 h-5 text-red-500" /></div>
                <div>
                  <h3 className="text-white font-semibold flex items-center gap-2">
                    Counter-Post
                    <Stars className="w-3 h-3 text-yellow-400" />
                  </h3>
                  <p className="text-white/40 text-xs">Generated using your Brand Voice Profile</p>
                </div>
              </div>
              <button 
                onClick={copyCounterPost}
                className="bg-white/10 hover:bg-white/20 transition-colors text-white px-3 py-1.5 rounded-lg flex items-center gap-2 text-xs font-medium"
              >
                {copied ? <><Check className="w-3 h-3 text-green-400" /> Copied</> : <><Copy className="w-3 h-3" /> Copy</>}
              </button>
            </div>
            
            <div className="p-6 flex-1 flex flex-col z-10">
              <div className="flex-1 bg-black/60 rounded-xl p-5 text-white/90 leading-relaxed whitespace-pre-wrap font-light text-[15px] border border-white/5 mb-6 overflow-y-auto min-h-[300px]">
                {result.counter_post.text}
              </div>

              {/* Predictor Score Component */}
              <div className="bg-black/40 rounded-xl p-4 border border-white/5">
                <div className="flex justify-between items-center mb-3">
                  <span className="text-white/50 text-xs uppercase tracking-wider font-mono">Predicted ROI</span>
                  <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                    result.counter_post.engagement_tier === 'high' ? 'bg-green-500/20 text-green-400 border border-green-500/20' : 
                    result.counter_post.engagement_tier === 'medium' ? 'bg-yellow-500/20 text-yellow-400 border border-yellow-500/20' : 
                    'bg-red-500/20 text-red-400 border border-red-500/20'
                  }`}>
                    {result.counter_post.engagement_tier.toUpperCase()} TIER
                  </span>
                </div>
                
                <div className="space-y-2 mb-4">
                  <div className="flex justify-between text-xs">
                    <span className="text-white/40">Probability</span>
                    <span className="text-white font-mono">{(result.counter_post.engagement_probability * 100).toFixed(1)}%</span>
                  </div>
                  <div className="w-full bg-white/5 rounded-full h-1.5">
                    <div 
                      className={`h-1.5 rounded-full ${
                        result.counter_post.engagement_tier === 'high' ? 'bg-green-500' : 
                        result.counter_post.engagement_tier === 'medium' ? 'bg-yellow-500' : 'bg-red-500'
                      }`}
                      style={{ width: `${Math.min(100, Math.max(0, result.counter_post.engagement_probability * 100))}%` }}
                    ></div>
                  </div>
                </div>

                {result.counter_post.engagement_advice && (
                  <div className="pt-3 border-t border-white/10 mt-3">
                    <p className="text-white/40 text-xs mb-2">Automated Optimization Advice:</p>
                    <p className="text-white/70 text-xs leading-relaxed italic border-l-2 border-white/20 pl-3">
                      {result.counter_post.engagement_advice}
                    </p>
                  </div>
                )}
              </div>
            </div>
          </div>
        </motion.div>
      )}
    </div>
  );
}

import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Globe, Layout, Smartphone, Mail, Search, Share2, Copy, Check, Twitter, Instagram, Image, Stars, Loader2, Download, Activity, Palette, Eye } from 'lucide-react';
import LoadingWorkspace from './LoadingWorkspace';
import Automations from './Automations';
import BrandKit from './BrandKit';
import SpymasterTab from './SpymasterTab';

interface DashboardProps {
  targetUrl: string;
}

export default function Dashboard({ targetUrl }: DashboardProps) {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'social' | 'website' | 'automation' | 'brandkit' | 'spymaster'>('social');
  const [copied, setCopied] = useState<string | null>(null);

  // Image generation state
  const [generatingImage, setGeneratingImage] = useState<string | null>(null); // 'linkedin' | 'instagram' | 'hero' | null
  const [generatedImages, setGeneratedImages] = useState<Record<string, { base64: string; mime: string; caption?: string }>>({});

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

  const handleGenerateImage = async (context: string, prompt: string, aspect: string = '1:1') => {
    if (!data?.brand) return;
    setGeneratingImage(context);

    try {
      const response = await fetch('/api/generate-image', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          brand_name: data.brand.brand_name,
          industry: data.brand.industry || 'Technology',
          visual_prompt: prompt,
          aspect_ratio: aspect,
          visual_profile: data.brand.visual,
        }),
      });

      if (!response.ok) throw new Error('Image generation failed');

      const result = await response.json();
      setGeneratedImages(prev => ({
        ...prev,
        [context]: {
          base64: result.image_base64,
          mime: result.mime_type,
          caption: result.caption,
        }
      }));
    } catch (err: any) {
      console.error(`Image generation error:`, err);
    } finally {
      setGeneratingImage(null);
    }
  };

  const renderContent = (item: any) => {
    if (!item) return 'No content generated';
    
    // Case 1: Raw String
    if (typeof item === 'string') return item;
    
    try {
      let data = item.content || item;

      // HARDENING: If data is a string that looks like JSON, try to parse it
      if (typeof data === 'string' && data.trim().startsWith('{')) {
        try {
          const parsed = JSON.parse(data.trim());
          if (typeof parsed === 'object') data = parsed;
        } catch (e) {
          // Not valid JSON, keep as is
        }
      }

      // Detect Structured Social Object (Hook, Body, CTA)
      if (typeof data === 'object' && (data.hook || data.body || data.cta)) {
        const parts = [];
        if (data.hook) parts.push(data.hook);
        if (data.body) parts.push(data.body);
        if (data.cta) parts.push(data.cta);
        return parts.join('\n\n');
      } 
      
      // Fallbacks
      if (typeof data === 'string') return data;
      return JSON.stringify(data, null, 2);
    } catch (e) {
      return String(item);
    }
  };

  const StrategistInsight = ({ item }: { item: any }) => {
    if (!item) return null;
    const notes = item.transcreation_notes || item.notes;
    const score = item.citability_score || item.score;
    
    if (!notes && !score) return null;

    return (
      <div className="pt-4 border-t border-white/10 mt-4 opacity-70 text-[11px] leading-relaxed">
        <div className="flex items-center gap-2 mb-2">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
          <span className="uppercase tracking-widest font-semibold text-white/50">Strategist Insight</span>
          {score && <span className="ml-auto text-emerald-400 font-mono">Citability: {score}/100</span>}
        </div>
        {notes && <p className="italic text-white/40">{notes}</p>}
      </div>
    );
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

  const ImageCard = ({ context, prompt, aspect = '1:1', label }: { context: string; prompt: string; aspect?: string; label: string }) => {
    const img = generatedImages[context];
    const isLoading = generatingImage === context;

    return (
      <div className="liquid-glass rounded-2xl p-6 border border-white/5 shadow-xl">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-violet-500/10 rounded-lg"><Image className="w-5 h-5 text-violet-400" /></div>
            <span className="text-white font-medium">{label}</span>
          </div>
          {!img && (
            <button
              onClick={() => handleGenerateImage(context, prompt, aspect)}
              disabled={isLoading}
              className="flex items-center gap-2 px-4 py-2 rounded-xl bg-gradient-to-r from-violet-600 to-blue-600 text-white text-sm font-medium hover:from-violet-500 hover:to-blue-500 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isLoading ? (
                <><Loader2 className="w-4 h-4 animate-spin" /> Generating...</>
              ) : (
                <><Stars className="w-4 h-4" /> Generate Visual</>
              )}
            </button>
          )}
        </div>

        {img ? (
          <div className="space-y-3">
            <div className="rounded-xl overflow-hidden border border-white/10">
              <img
                src={`data:${img.mime};base64,${img.base64}`}
                alt={label}
                className="w-full object-cover"
              />
            </div>
            {img.caption && (
              <p className="text-white/50 text-xs italic">{img.caption}</p>
            )}
            <button
              onClick={() => {
                const link = document.createElement('a');
                link.href = `data:${img.mime};base64,${img.base64}`;
                link.download = `${data?.brand?.brand_name || 'casvu'}_${context}.png`;
                link.click();
              }}
              className="flex items-center gap-2 text-sm text-white/60 hover:text-white transition-colors"
            >
              <Download className="w-4 h-4" /> Download
            </button>
          </div>
        ) : !isLoading ? (
          <div className="bg-black/40 rounded-xl p-8 border border-white/5 flex flex-col items-center justify-center text-center min-h-[200px]">
            <Image className="w-10 h-10 text-white/10 mb-3" />
            <p className="text-white/30 text-sm">Click "Generate Visual" to create a brand-aligned image</p>
          </div>
        ) : (
          <div className="bg-black/40 rounded-xl p-8 border border-white/5 flex flex-col items-center justify-center text-center min-h-[200px]">
            <Loader2 className="w-10 h-10 text-violet-400 animate-spin mb-3" />
            <p className="text-white/50 text-sm">Generating with Nano Banana...</p>
            <p className="text-white/30 text-xs mt-1">This may take 10-15 seconds</p>
          </div>
        )}
      </div>
    );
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
          {[
            { id: 'social', icon: Smartphone, label: 'Social Transcreation' },
            { id: 'website', icon: Globe, label: 'GEO Website Copy' },
            { id: 'spymaster', icon: Eye, label: 'Competitor Arbitrage', highlight: true },
          ].map((item: any) => (
            <button 
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl transition-all ${
                activeTab === item.id 
                  ? (item.highlight ? 'bg-red-500/10 text-red-400' : 'bg-white/10 text-white') 
                  : 'text-white/50 hover:bg-white/5 hover:text-white'
              }`}
            >
              <item.icon className={`w-4 h-4 ${activeTab === item.id && item.highlight ? 'text-red-400' : ''}`} />
              <span className="font-medium">{item.label}</span>
            </button>
          ))}
          
          <div className="my-4 border-t border-white/5 mx-4" />
          
          {[
            { id: 'automation', icon: Activity, label: 'Daily Automation' },
            { id: 'brandkit', icon: Palette, label: 'Brand Kit' },
          ].map((item: any) => (
            <button 
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl transition-all ${
                activeTab === item.id ? 'bg-white/10 text-white' : 'text-white/50 hover:bg-white/5 hover:text-white'
              }`}
            >
              <item.icon className="w-4 h-4" />
              <span className="font-medium">{item.label}</span>
            </button>
          ))}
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
                        <StrategistInsight item={content.linkedin} />
                      </div>

                      {content.linkedin?.engagement && content.linkedin.engagement.tier !== 'unknown' && (
                        <div className="mb-4 p-4 rounded-xl border border-white/5 bg-black/20">
                          <div className="flex justify-between items-center mb-2">
                             <span className="text-white/50 text-xs uppercase tracking-wider font-mono">Predicted ROI</span>
                             <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                                content.linkedin.engagement.tier === 'high' ? 'bg-green-500/20 text-green-400 border border-green-500/20' : 
                                content.linkedin.engagement.tier === 'medium' ? 'bg-yellow-500/20 text-yellow-400 border border-yellow-500/20' : 
                                'bg-red-500/20 text-red-400 border border-red-500/20'
                              }`}>
                                {content.linkedin.engagement.tier.toUpperCase()} TIER
                              </span>
                          </div>
                          {content.linkedin.engagement.probabilities && content.linkedin.engagement.probabilities.high !== undefined && (
                            <div className="flex items-center gap-3 mt-2">
                              <span className="text-white/40 text-xs w-16">High Prob</span>
                              <div className="flex-1 bg-white/5 rounded-full h-1.5">
                                <div className="bg-green-500 h-1.5 rounded-full" style={{ width: `${Math.min(100, Math.max(0, content.linkedin.engagement.probabilities.high * 100))}%` }}></div>
                              </div>
                              <span className="text-white/80 text-xs font-mono">{(content.linkedin.engagement.probabilities.high * 100).toFixed(1)}%</span>
                            </div>
                          )}
                          {content.linkedin.engagement.advice && content.linkedin.engagement.needs_review && (
                             <div className="mt-3 pt-3 border-t border-white/5">
                               <p className="text-xs text-white/50 mb-1">LinkedIn Optimization:</p>
                               <p className="text-xs text-white/70 italic border-l-2 border-white/20 pl-2">{content.linkedin.engagement.advice}</p>
                             </div>
                          )}
                        </div>
                      )}

                      <div className="flex flex-wrap gap-2 mb-6">
                        {renderHashtags(content.linkedin?.hashtags)}
                      </div>

                      <ImageCard
                        context="linkedin"
                        label="LinkedIn Post Visual"
                        aspect="1:1"
                        prompt={`A professional thought-leadership visual for a LinkedIn post by ${brand?.brand_name}. Topic: ${renderContent(content.linkedin).substring(0, 100)}. Modern, premium corporate aesthetic.`}
                      />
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
                        <StrategistInsight item={content.instagram} />
                      </div>

                      {content.instagram?.engagement && content.instagram.engagement.tier !== 'unknown' && (
                        <div className="mb-4 p-4 rounded-xl border border-white/5 bg-black/20">
                          <div className="flex justify-between items-center mb-2">
                             <span className="text-white/50 text-xs uppercase tracking-wider font-mono">Predicted ROI</span>
                             <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                                content.instagram.engagement.tier === 'high' ? 'bg-green-500/20 text-green-400 border border-green-500/20' : 
                                content.instagram.engagement.tier === 'medium' ? 'bg-yellow-500/20 text-yellow-400 border border-yellow-500/20' : 
                                'bg-red-500/20 text-red-400 border border-red-500/20'
                              }`}>
                                {content.instagram.engagement.tier.toUpperCase()} TIER
                              </span>
                          </div>
                          {content.instagram.engagement.probabilities && content.instagram.engagement.probabilities.high !== undefined && (
                            <div className="flex items-center gap-3 mt-2">
                              <span className="text-white/40 text-xs w-16">High Prob</span>
                              <div className="flex-1 bg-white/5 rounded-full h-1.5">
                                <div className="bg-green-500 h-1.5 rounded-full" style={{ width: `${Math.min(100, Math.max(0, content.instagram.engagement.probabilities.high * 100))}%` }}></div>
                              </div>
                              <span className="text-white/80 text-xs font-mono">{(content.instagram.engagement.probabilities.high * 100).toFixed(1)}%</span>
                            </div>
                          )}
                          {content.instagram.engagement.advice && content.instagram.engagement.needs_review && (
                             <div className="mt-3 pt-3 border-t border-white/5">
                               <p className="text-xs text-white/50 mb-1">Instagram Optimization:</p>
                               <p className="text-xs text-white/70 italic border-l-2 border-white/20 pl-2">{content.instagram.engagement.advice}</p>
                             </div>
                          )}
                        </div>
                      )}

                      <div className="flex flex-wrap gap-2 mb-6">
                        {renderHashtags(content.instagram?.hashtags)}
                      </div>

                      <ImageCard
                        context="instagram"
                        label="Instagram Post Visual"
                        aspect="1:1"
                        prompt={`A vibrant, eye-catching Instagram visual for ${brand?.brand_name}. Context: ${renderContent(content.instagram).substring(0, 100)}. Lifestyle-oriented, bold colors.`}
                      />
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
                      <p className="text-white/50">Citability-focused landing page sections optimized for AI search engines.</p>
                    </div>
                  </div>

                  {content.website ? (
                    <div className="space-y-6">
                      {/* Hero Section */}
                      <div className="liquid-glass rounded-2xl p-8 border border-white/5 shadow-xl">
                        <span className="text-violet-400 text-xs font-mono uppercase tracking-widest mb-4 block">Hero Section</span>
                        <h3 className="text-2xl text-white font-bold mb-2">
                          {content.website.hero_headline || content.website.headline || 'Your Headline Here'}
                        </h3>
                        <p className="text-white/60 text-base mb-6">
                          {content.website.hero_subheadline || content.website.subheadline || ''}
                        </p>
                        <button 
                          onClick={() => handleCopy(
                            `${content.website.hero_headline || ''}\n${content.website.hero_subheadline || ''}`, 'hero'
                          )}
                          className="liquid-glass px-4 py-2 rounded-lg flex items-center gap-2 hover:bg-white/10 transition-colors text-white/60 text-sm"
                        >
                          {copied === 'hero' ? <><Check className="w-4 h-4 text-green-400"/> Copied</> : <><Copy className="w-4 h-4"/> Copy Hero</>}
                        </button>
                      </div>

                      {/* About Section */}
                      <div className="liquid-glass rounded-2xl p-8 border border-white/5 shadow-xl">
                        <div className="flex items-center justify-between mb-4">
                          <span className="text-emerald-400 text-xs font-mono uppercase tracking-widest">About Section <span className="text-white/30">(134-167 word citability block)</span></span>
                          <button 
                            onClick={() => handleCopy(content.website.about_section || '', 'about')}
                            className="liquid-glass px-4 py-2 rounded-lg flex items-center gap-2 hover:bg-white/10 transition-colors text-white/60 text-sm"
                          >
                            {copied === 'about' ? <><Check className="w-4 h-4 text-green-400"/> Copied</> : <><Copy className="w-4 h-4"/> Copy</>}
                          </button>
                        </div>
                        <div className="bg-black/40 rounded-xl p-6 text-white/80 leading-relaxed font-light text-sm border border-white/5">
                          {content.website.about_section || content.website.about || 'About section content.'}
                        </div>
                      </div>

                      {/* Features */}
                      {content.website.features && Array.isArray(content.website.features) && (
                        <div className="liquid-glass rounded-2xl p-8 border border-white/5 shadow-xl">
                          <span className="text-blue-400 text-xs font-mono uppercase tracking-widest mb-6 block">Features</span>
                          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                            {content.website.features.map((feature: any, i: number) => (
                              <div key={i} className="bg-black/40 rounded-xl p-5 border border-white/5">
                                <h4 className="text-white font-semibold mb-2">{feature.title || `Feature ${i + 1}`}</h4>
                                <p className="text-white/50 text-sm leading-relaxed">{feature.description || ''}</p>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* CTA + Meta */}
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <div className="liquid-glass rounded-2xl p-6 border border-white/5 shadow-xl">
                          <span className="text-orange-400 text-xs font-mono uppercase tracking-widest mb-3 block">Call To Action</span>
                          <p className="text-white text-lg font-bold">{content.website.cta_text || content.website.cta || ''}</p>
                        </div>
                        <div className="liquid-glass rounded-2xl p-6 border border-white/5 shadow-xl">
                          <span className="text-cyan-400 text-xs font-mono uppercase tracking-widest mb-3 block">SEO Meta</span>
                          <p className="text-white text-sm font-medium mb-1">{content.website.meta_title || ''}</p>
                          <p className="text-white/50 text-xs">{content.website.meta_description || ''}</p>
                        </div>
                      </div>
                    </div>
                  ) : (
                    <div className="flex flex-col items-center justify-center py-20 bg-black/40 rounded-3xl border border-white/5">
                      <div className="w-16 h-16 bg-violet-500/10 rounded-full flex items-center justify-center mb-6">
                        {content.linkedin || content.instagram ? (
                          <div className="text-red-400 font-bold text-2xl">!</div>
                        ) : (
                          <Loader2 className="w-8 h-8 text-violet-400 animate-spin" />
                        )}
                      </div>
                      <h3 className="text-xl text-white font-medium mb-2">
                        {content.linkedin || content.instagram ? 'Website Copy Unavailable' : 'Generating GEO Copy...'}
                      </h3>
                      <p className="text-white/40 text-sm max-w-md text-center">
                        {content.linkedin || content.instagram 
                          ? 'We encountered an issue building the landing page layout for this brand. Try re-scanning or check the backend logs.' 
                          : 'Building citability-optimized landing page sections based on your brand voice.'
                        }
                      </p>
                      {(content.linkedin || content.instagram) && (
                        <button 
                          onClick={() => window.location.reload()}
                          className="mt-6 px-6 py-2 bg-white/10 hover:bg-white/20 text-white rounded-xl transition-all text-sm"
                        >
                          Retry Scan
                        </button>
                      )}
                    </div>
                  )}
                </motion.div>
              )}



              {activeTab === 'automation' && (
                <motion.div
                  key="automation"
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -10 }}
                >
                  <Automations />
                </motion.div>
              )}

              {activeTab === 'brandkit' && (
                <motion.div
                  key="brandkit"
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -10 }}
                >
                  <BrandKit initialData={data?.voice_card_data} />
                </motion.div>
              )}

              {activeTab === 'spymaster' && (
                <motion.div
                  key="spymaster"
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -10 }}
                >
                  <SpymasterTab targetUrl={targetUrl} />
                </motion.div>
              )}
            </AnimatePresence>
            
          </div>
        </div>
      </main>
    </div>
  );
}

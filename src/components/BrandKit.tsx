import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Palette, Plus, X, Check, Upload, FileText, Tag, Trash2 } from 'lucide-react';

interface BrandAssets {
  tagline: string;
  mission: string;
  colors: string[];
  fonts: string;
  tone_keywords: string[];
  avoid_keywords: string[];
  example_copy: string;
  target_audience: string;
  competitor_urls: string[];
}

const DEFAULT_ASSETS: BrandAssets = {
  tagline: '',
  mission: '',
  colors: [],
  fonts: '',
  tone_keywords: [],
  avoid_keywords: [],
  example_copy: '',
  target_audience: '',
  competitor_urls: [],
};

interface BrandKitProps {
  initialData?: Partial<BrandAssets>;
}

export default function BrandKit({ initialData }: BrandKitProps) {
  const [assets, setAssets] = useState<BrandAssets>(DEFAULT_ASSETS);
  const [saved, setSaved] = useState(false);
  const [colorInput, setColorInput] = useState('#');
  const [toneInput, setToneInput] = useState('');
  const [avoidInput, setAvoidInput] = useState('');
  const [competitorInput, setCompetitorInput] = useState('');

  useEffect(() => {
    if (initialData && Object.keys(initialData).length > 0) {
      setAssets(prev => ({ ...prev, ...initialData }));
    }
  }, [initialData]);

  useEffect(() => {
    fetchAssets();
  }, []);

  const fetchAssets = async () => {
    try {
      const resp = await fetch('/api/brand-assets');
      if (resp.ok) {
        const data = await resp.json();
        if (data && Object.keys(data).length > 0) setAssets(data);
      }
    } catch (e) { console.error(e); }
  };

  const saveAssets = async () => {
    try {
      const resp = await fetch('/api/brand-assets', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(assets),
      });
      if (resp.ok) {
        setSaved(true);
        setTimeout(() => setSaved(false), 2000);
      }
    } catch (e) { console.error(e); }
  };

  const addToList = (field: keyof BrandAssets, value: string, setter: (v: string) => void) => {
    if (!value.trim()) return;
    const current = assets[field] as string[];
    if (!current.includes(value.trim())) {
      setAssets({ ...assets, [field]: [...current, value.trim()] });
    }
    setter('');
  };

  const removeFromList = (field: keyof BrandAssets, value: string) => {
    const current = assets[field] as string[];
    setAssets({ ...assets, [field]: current.filter(v => v !== value) });
  };

  return (
    <div className="space-y-8 pb-20">
      <header className="flex items-center justify-between">
        <div>
          <h2 className="text-3xl text-white tracking-tight mb-2">Brand Kit</h2>
          <p className="text-white/50 italic">Define your brand's DNA. Every piece of generated content will align to these guidelines.</p>
        </div>
        <button
          onClick={saveAssets}
          className={`flex items-center gap-2 px-6 py-3 rounded-xl font-medium transition-all ${
            saved
              ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
              : 'bg-blue-600 hover:bg-blue-500 text-white'
          }`}
        >
          {saved ? <><Check className="w-4 h-4" /> Saved</> : 'Save Brand Kit'}
        </button>
      </header>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">

        {/* Tagline */}
        <div className="liquid-glass rounded-2xl p-6 border border-white/5">
          <label className="flex items-center gap-2 text-white font-semibold mb-3">
            <Tag className="w-4 h-4 text-blue-400" /> Tagline / Slogan
          </label>
          <input
            value={assets.tagline}
            onChange={(e) => setAssets({ ...assets, tagline: e.target.value })}
            placeholder='e.g. "Own the Search"'
            className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-white/20 focus:outline-none focus:ring-2 focus:ring-blue-500/30"
          />
        </div>

        {/* Mission Statement */}
        <div className="liquid-glass rounded-2xl p-6 border border-white/5">
          <label className="flex items-center gap-2 text-white font-semibold mb-3">
            <FileText className="w-4 h-4 text-purple-400" /> Mission Statement
          </label>
          <textarea
            value={assets.mission}
            onChange={(e) => setAssets({ ...assets, mission: e.target.value })}
            placeholder="What does your brand stand for? (1-2 sentences)"
            rows={3}
            className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-white/20 focus:outline-none focus:ring-2 focus:ring-purple-500/30 resize-none"
          />
        </div>

        {/* Brand Colors */}
        <div className="liquid-glass rounded-2xl p-6 border border-white/5">
          <label className="flex items-center gap-2 text-white font-semibold mb-3">
            <Palette className="w-4 h-4 text-pink-400" /> Brand Colors
          </label>
          <div className="flex gap-2 mb-3">
            <input
              value={colorInput}
              onChange={(e) => setColorInput(e.target.value)}
              placeholder="#1A1A2E"
              maxLength={7}
              className="flex-1 bg-white/5 border border-white/10 rounded-xl px-4 py-2 text-white placeholder:text-white/20 focus:outline-none focus:ring-2 focus:ring-pink-500/30 font-mono"
            />
            <button
              onClick={() => addToList('colors', colorInput, setColorInput)}
              className="bg-pink-500/20 hover:bg-pink-500/30 text-pink-400 px-3 py-2 rounded-xl transition-all"
            >
              <Plus className="w-4 h-4" />
            </button>
          </div>
          <div className="flex flex-wrap gap-2">
            {assets.colors.map((c) => (
              <div key={c} className="flex items-center gap-2 bg-black/40 px-3 py-1.5 rounded-lg border border-white/5 group">
                <div className="w-4 h-4 rounded-full border border-white/20" style={{ backgroundColor: c }} />
                <span className="text-white/70 text-sm font-mono">{c}</span>
                <button onClick={() => removeFromList('colors', c)} className="text-white/20 hover:text-red-400 opacity-0 group-hover:opacity-100 transition-all">
                  <X className="w-3 h-3" />
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* Fonts */}
        <div className="liquid-glass rounded-2xl p-6 border border-white/5">
          <label className="flex items-center gap-2 text-white font-semibold mb-3">
            <FileText className="w-4 h-4 text-amber-400" /> Typography / Fonts
          </label>
          <input
            value={assets.fonts}
            onChange={(e) => setAssets({ ...assets, fonts: e.target.value })}
            placeholder="e.g. Inter, Outfit, DM Sans"
            className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-white/20 focus:outline-none focus:ring-2 focus:ring-amber-500/30"
          />
        </div>

        {/* Tone Keywords */}
        <div className="liquid-glass rounded-2xl p-6 border border-white/5">
          <label className="flex items-center gap-2 text-white font-semibold mb-3">
            <Check className="w-4 h-4 text-emerald-400" /> Tone: Words We USE
          </label>
          <div className="flex gap-2 mb-3">
            <input
              value={toneInput}
              onChange={(e) => setToneInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && addToList('tone_keywords', toneInput, setToneInput)}
              placeholder="e.g. bold, confident, direct"
              className="flex-1 bg-white/5 border border-white/10 rounded-xl px-4 py-2 text-white placeholder:text-white/20 focus:outline-none focus:ring-2 focus:ring-emerald-500/30"
            />
            <button
              onClick={() => addToList('tone_keywords', toneInput, setToneInput)}
              className="bg-emerald-500/20 hover:bg-emerald-500/30 text-emerald-400 px-3 py-2 rounded-xl transition-all"
            >
              <Plus className="w-4 h-4" />
            </button>
          </div>
          <div className="flex flex-wrap gap-2">
            {assets.tone_keywords.map((w) => (
              <span key={w} className="flex items-center gap-1 bg-emerald-500/10 text-emerald-400 px-3 py-1 rounded-full text-sm border border-emerald-500/20 group cursor-default">
                {w}
                <button onClick={() => removeFromList('tone_keywords', w)} className="opacity-0 group-hover:opacity-100 transition-all">
                  <X className="w-3 h-3" />
                </button>
              </span>
            ))}
          </div>
        </div>

        {/* Avoid Keywords */}
        <div className="liquid-glass rounded-2xl p-6 border border-white/5">
          <label className="flex items-center gap-2 text-white font-semibold mb-3">
            <X className="w-4 h-4 text-red-400" /> Tone: Words We AVOID
          </label>
          <div className="flex gap-2 mb-3">
            <input
              value={avoidInput}
              onChange={(e) => setAvoidInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && addToList('avoid_keywords', avoidInput, setAvoidInput)}
              placeholder="e.g. synergy, revolutionary, game-changer"
              className="flex-1 bg-white/5 border border-white/10 rounded-xl px-4 py-2 text-white placeholder:text-white/20 focus:outline-none focus:ring-2 focus:ring-red-500/30"
            />
            <button
              onClick={() => addToList('avoid_keywords', avoidInput, setAvoidInput)}
              className="bg-red-500/20 hover:bg-red-500/30 text-red-400 px-3 py-2 rounded-xl transition-all"
            >
              <Plus className="w-4 h-4" />
            </button>
          </div>
          <div className="flex flex-wrap gap-2">
            {assets.avoid_keywords.map((w) => (
              <span key={w} className="flex items-center gap-1 bg-red-500/10 text-red-400 px-3 py-1 rounded-full text-sm border border-red-500/20 group cursor-default line-through">
                {w}
                <button onClick={() => removeFromList('avoid_keywords', w)} className="opacity-0 group-hover:opacity-100 transition-all no-underline">
                  <X className="w-3 h-3" />
                </button>
              </span>
            ))}
          </div>
        </div>

        {/* Target Audience */}
        <div className="liquid-glass rounded-2xl p-6 border border-white/5 lg:col-span-2">
          <label className="flex items-center gap-2 text-white font-semibold mb-3">
            <Upload className="w-4 h-4 text-cyan-400" /> Target Audience
          </label>
          <textarea
            value={assets.target_audience}
            onChange={(e) => setAssets({ ...assets, target_audience: e.target.value })}
            placeholder="Describe your ideal customer. e.g. 'SME owners in Finland, 10-50 employees, struggling with marketing ROI, tech-savvy but time-poor.'"
            rows={3}
            className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-white/20 focus:outline-none focus:ring-2 focus:ring-cyan-500/30 resize-none"
          />
        </div>

        {/* Example Copy */}
        <div className="liquid-glass rounded-2xl p-6 border border-white/5 lg:col-span-2">
          <label className="flex items-center gap-2 text-white font-semibold mb-3">
            <FileText className="w-4 h-4 text-indigo-400" /> Example Copy (Content You Love)
          </label>
          <textarea
            value={assets.example_copy}
            onChange={(e) => setAssets({ ...assets, example_copy: e.target.value })}
            placeholder="Paste a LinkedIn post, email, or any marketing copy that represents your ideal tone and style. This becomes the 'north star' for generation."
            rows={5}
            className="w-full bg-white/5 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-white/20 focus:outline-none focus:ring-2 focus:ring-indigo-500/30 resize-none font-mono text-sm"
          />
        </div>

        {/* Competitor URLs */}
        <div className="liquid-glass rounded-2xl p-6 border border-white/5 lg:col-span-2">
          <label className="flex items-center gap-2 text-white font-semibold mb-3">
            <Tag className="w-4 h-4 text-orange-400" /> Competitor URLs (to differentiate from)
          </label>
          <div className="flex gap-2 mb-3">
            <input
              value={competitorInput}
              onChange={(e) => setCompetitorInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && addToList('competitor_urls', competitorInput, setCompetitorInput)}
              placeholder="https://competitor.com"
              className="flex-1 bg-white/5 border border-white/10 rounded-xl px-4 py-2 text-white placeholder:text-white/20 focus:outline-none focus:ring-2 focus:ring-orange-500/30"
            />
            <button
              onClick={() => addToList('competitor_urls', competitorInput, setCompetitorInput)}
              className="bg-orange-500/20 hover:bg-orange-500/30 text-orange-400 px-3 py-2 rounded-xl transition-all"
            >
              <Plus className="w-4 h-4" />
            </button>
          </div>
          <div className="flex flex-wrap gap-2">
            {assets.competitor_urls.map((u) => (
              <span key={u} className="flex items-center gap-2 bg-orange-500/10 text-orange-300 px-3 py-1.5 rounded-lg text-sm border border-orange-500/20 group cursor-default">
                {u}
                <button onClick={() => removeFromList('competitor_urls', u)} className="opacity-0 group-hover:opacity-100 transition-all">
                  <X className="w-3 h-3 text-red-400" />
                </button>
              </span>
            ))}
          </div>
        </div>

      </div>
    </div>
  );
}

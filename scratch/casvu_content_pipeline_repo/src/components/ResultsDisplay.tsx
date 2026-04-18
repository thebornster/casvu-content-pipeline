import { motion } from 'framer-motion';
import { Share2, Copy, Check, Linkedin, Instagram as IgIcon } from 'lucide-react';
import { useState } from 'react';

interface ResultsDisplayProps {
  data: any;
}

export default function ResultsDisplay({ data }: ResultsDisplayProps) {
  const [copied, setCopied] = useState<string | null>(null);

  if (!data) return null;

  const handleCopy = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopied(id);
    setTimeout(() => setCopied(null), 2000);
  };

  const { brand, content } = data;

  return (
    <motion.section 
      initial={{ opacity: 0, y: 100 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true }}
      className="bg-black py-20 px-6 flex justify-center"
    >
      <div className="w-full max-w-6xl">
        <div className="mb-16 flex flex-col md:flex-row md:items-end justify-between gap-8">
          <div>
            <span className="text-white/40 text-xs tracking-widest uppercase mb-4 block">Engine Output</span>
            <h2 className="text-4xl md:text-6xl text-white tracking-tight">Intelligence Scan</h2>
          </div>
          <div className="liquid-glass rounded-2xl px-8 py-4 flex gap-8 items-center">
            <div>
              <p className="text-white/40 text-[10px] uppercase tracking-wider mb-1">Confidence</p>
              <p className="text-white font-semibold">98.2%</p>
            </div>
            <div className="w-px h-8 bg-white/10" />
            <div>
              <p className="text-white/40 text-[10px] uppercase tracking-wider mb-1">Citability</p>
              <p className="text-white font-semibold">95/100</p>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Card 1: LinkedIn */}
          <div className="liquid-glass rounded-3xl p-8 flex flex-col border border-white/5">
            <div className="flex items-center justify-between mb-8">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-[#0077B5]/10 rounded-lg">
                  <Linkedin className="w-5 h-5 text-[#0077B5]" />
                </div>
                <span className="text-white font-medium">LinkedIn Strategy</span>
              </div>
              <button 
                onClick={() => handleCopy(content.linkedin.content, 'li')}
                className="text-white/40 hover:text-white transition-colors p-2"
              >
                {copied === 'li' ? <Check className="w-5 h-5 text-green-400" /> : <Copy className="w-5 h-5" />}
              </button>
            </div>
            
            <div className="flex-1 bg-white/5 rounded-2xl p-6 text-white/80 leading-relaxed text-sm md:text-base mb-6 font-light italic">
              "{content.linkedin.content}"
            </div>

            <div className="flex flex-wrap gap-2 mb-8">
               {(content.linkedin.hashtags || []).map((tag: string, i: number) => (
                 <span key={i} className="text-xs bg-white/5 px-2 py-1 rounded-md text-white/40">{tag}</span>
               ))}
            </div>

            <div className="mt-auto pt-6 border-t border-white/5 flex items-center justify-between">
               <span className="text-[10px] text-white/20 uppercase tracking-widest">Model: Gemini 2.0 Flash</span>
               <button className="flex items-center gap-2 text-white/40 text-xs hover:text-white transition-colors">
                 <Share2 className="w-4 h-4" /> Share Results
               </button>
            </div>
          </div>

          {/* Card 2: Instagram */}
          <div className="liquid-glass rounded-3xl p-8 flex flex-col border border-white/5">
            <div className="flex items-center justify-between mb-8">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-pink-500/10 rounded-lg">
                  <IgIcon className="w-5 h-5 text-pink-500" />
                </div>
                <span className="text-white font-medium">Instagram Transcreation</span>
              </div>
              <button 
                onClick={() => handleCopy(content.instagram.content, 'ig')}
                className="text-white/40 hover:text-white transition-colors p-2"
              >
                {copied === 'ig' ? <Check className="w-5 h-5 text-green-400" /> : <Copy className="w-5 h-5" />}
              </button>
            </div>
            
            <div className="flex-1 bg-white/5 rounded-2xl p-6 text-white/80 leading-relaxed text-sm md:text-base mb-6 font-light">
              {content.instagram.content}
            </div>

            <div className="flex flex-wrap gap-2 mb-8">
               {(content.instagram.hashtags || []).map((tag: string, i: number) => (
                 <span key={i} className="text-xs bg-white/5 px-2 py-1 rounded-md text-white/40">{tag}</span>
               ))}
            </div>

            <div className="mt-auto pt-6 border-t border-white/5 flex items-center justify-between">
               <span className="text-[10px] text-white/20 uppercase tracking-widest">Context: Agentic Pipeline</span>
               <button className="flex items-center gap-2 text-white/40 text-xs hover:text-white transition-colors">
                 <Share2 className="w-4 h-4" /> Preview Visuals
               </button>
            </div>
          </div>
        </div>

        <div className="mt-20 p-10 liquid-glass rounded-3xl border border-white/5">
          <h3 className="text-white text-xl mb-6">VoiceCard Summary</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-8">
            <div>
              <p className="text-white/40 text-xs uppercase tracking-wider mb-2">Industry</p>
              <p className="text-white">{brand.industry}</p>
            </div>
            <div>
              <p className="text-white/40 text-xs uppercase tracking-wider mb-2">Primary Persona</p>
              <p className="text-white">{brand.personas[0]?.name || 'Global Analyst'}</p>
            </div>
            <div>
              <p className="text-white/40 text-xs uppercase tracking-wider mb-2">Tone Profile</p>
              <p className="text-white">Reserved / Bold</p>
            </div>
            <div>
              <p className="text-white/40 text-xs uppercase tracking-wider mb-2">Language</p>
              <p className="text-white">Multilingual (Auto)</p>
            </div>
          </div>
        </div>
      </div>
    </motion.section>
  );
}

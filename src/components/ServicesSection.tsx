import { useRef } from 'react';
import { motion, useInView } from 'framer-motion';
import { ArrowUpRight } from 'lucide-react';

export default function ServicesSection() {
  const ref = useRef<HTMLDivElement>(null);
  const isInView = useInView(ref, { once: true, margin: "-100px" });

  const cards = [
    {
      video: "https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20260314_131748_f2ca2a28-fed7-44c8-b9a9-bd9acdd5ec31.mp4",
      tag: "Strategy",
      title: "Brand DNA Scanning",
      desc: "We dig deep into website semantics and structural data to build a perfectly immutable brand persona."
    },
    {
      video: "https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20260324_151826_c7218672-6e92-402c-9e45-f1e0f454bdc4.mp4",
      tag: "Craft",
      title: "GEO-SEO Generation",
      desc: "Multilingual transcreation and AI-citability scoring to ensure your brand is cited by the agents that rule the web."
    }
  ];

  return (
    <section ref={ref} className="bg-black py-28 md:py-40 px-6 relative flex justify-center overflow-hidden">
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,_rgba(255,255,255,0.02)_0%,_transparent_60%)] pointer-events-none" />
      
      <div className="w-full max-w-6xl relative z-10">
        <motion.div 
          initial={{ opacity: 0, y: 30 }}
          animate={isInView ? { opacity: 1, y: 0 } : { opacity: 0, y: 30 }}
          transition={{ duration: 0.7 }}
          className="flex justify-between items-end mb-12 md:mb-16"
        >
          <h2 className="text-3xl md:text-5xl text-white tracking-tight">The Pipeline</h2>
          <span className="hidden md:inline-block text-white/40 text-sm tracking-widest uppercase mb-2">Our services</span>
        </motion.div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 md:gap-8">
          {cards.map((card, idx) => (
            <motion.div 
              key={idx}
              initial={{ opacity: 0, y: 50 }}
              animate={isInView ? { opacity: 1, y: 0 } : { opacity: 0, y: 50 }}
              transition={{ duration: 0.8, delay: idx * 0.15 }}
              className="liquid-glass rounded-3xl overflow-hidden group flex flex-col"
            >
              <div className="relative aspect-video overflow-hidden bg-white/5">
                <video 
                  src={card.video}
                  muted
                  autoPlay
                  loop
                  playsInline
                  preload="auto"
                  className="w-full h-full object-cover transition-transform duration-700 group-hover:scale-105"
                />
                <div className="absolute inset-0 bg-gradient-to-t from-black/40 to-transparent pointer-events-none" />
              </div>
              <div className="p-6 md:p-8 flex flex-col flex-1 relative bg-black/20">
                <div className="flex justify-between items-start mb-8">
                  <span className="uppercase tracking-widest text-white/40 text-xs">{card.tag}</span>
                  <button className="liquid-glass rounded-full p-2 text-white hover:bg-white/10 transition-colors">
                    <ArrowUpRight className="w-5 h-5" />
                  </button>
                </div>
                <div className="mt-auto">
                  <h3 className="text-white text-xl md:text-2xl mb-3 tracking-tight">{card.title}</h3>
                  <p className="text-white/50 text-sm leading-relaxed">{card.desc}</p>
                </div>
              </div>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}

import { useRef } from 'react';
import { motion, useInView } from 'framer-motion';

export default function PhilosophySection() {
  const ref = useRef<HTMLDivElement>(null);
  const isInView = useInView(ref, { once: true, margin: "-100px" });

  return (
    <section ref={ref} className="bg-black py-28 md:py-40 px-6 overflow-hidden flex justify-center">
      <div className="w-full max-w-6xl">
        <motion.h2 
          initial={{ opacity: 0, y: 40 }}
          animate={isInView ? { opacity: 1, y: 0 } : { opacity: 0, y: 40 }}
          transition={{ duration: 0.8 }}
          className="text-5xl md:text-7xl lg:text-8xl text-white tracking-tight mb-16 md:mb-24"
        >
          Agentic <span style={{ fontFamily: "'Instrument Serif', serif" }} className="italic text-white/40">x</span> Intelligence
        </motion.h2>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-8 md:gap-12">
          <motion.div
            initial={{ opacity: 0, x: -40 }}
            animate={isInView ? { opacity: 1, x: 0 } : { opacity: 0, x: -40 }}
            transition={{ duration: 0.8, delay: 0.2 }}
            className="rounded-3xl overflow-hidden aspect-[4/3] bg-white/5"
          >
            <video 
              src="https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20260307_083826_e938b29f-a43a-41ec-a153-3d4730578ab8.mp4"
              muted
              autoPlay
              loop
              playsInline
              preload="auto"
              className="w-full h-full object-cover"
            />
          </motion.div>

          <motion.div
            initial={{ opacity: 0, x: 40 }}
            animate={isInView ? { opacity: 1, x: 0 } : { opacity: 0, x: 40 }}
            transition={{ duration: 0.8, delay: 0.3 }}
            className="flex flex-col justify-center"
          >
            <div className="pb-10">
              <h3 className="text-white/40 text-xs tracking-widest uppercase mb-4">
                Stage 1: Profiling
              </h3>
              <p className="text-white/70 text-base md:text-lg leading-relaxed">
                We extract the 'Brand DNA' from any URL, mapping tone, vocabulary, and triggers into a structured VoiceCard. This ensures your brand voice is captured with mathematical precision.
              </p>
            </div>
            
            <div className="w-full h-px bg-white/10 my-2" />
            
            <div className="pt-10">
              <h3 className="text-white/40 text-xs tracking-widest uppercase mb-4">
                Stage 2: Generation
              </h3>
              <p className="text-white/70 text-base md:text-lg leading-relaxed">
                Our engine manufactures GEO-optimized passages that hit the 150-word 'Citation Sweet Spot', ensuring your brand is the chosen answer in every agentic search query.
              </p>
            </div>
          </motion.div>
        </div>
      </div>
    </section>
  );
}

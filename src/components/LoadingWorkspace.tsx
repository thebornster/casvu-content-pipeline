import { motion } from 'framer-motion';
import { useEffect, useState } from 'react';

const steps = [
  'Initializing research agents',
  'Scraping web signals via SerpAPI',
  'Filtering brand mentions & signals',
  'Building persona & tone profiles',
  'Engaging core generation engine',
  'Finalizing GEO-optimized suite',
];

export default function LoadingWorkspace() {
  const [activeStep, setActiveStep] = useState(0);

  useEffect(() => {
    // Stage-based progression to match expected research times
    const timers = [
      setTimeout(() => setActiveStep(1), 2000),   // Init
      setTimeout(() => setActiveStep(2), 15000),  // Scraping (long)
      setTimeout(() => setActiveStep(3), 35000),  // Filtering
      setTimeout(() => setActiveStep(4), 55000),  // Building
      setTimeout(() => setActiveStep(5), 75000),  // Generating
    ];

    return () => timers.forEach(clearTimeout);
  }, []);

  return (
    <div className="flex-1 flex flex-col items-center justify-center min-h-[60vh]">
      <motion.div
        initial={{ opacity: 0, scale: 0.9 }}
        animate={{ opacity: 1, scale: 1 }}
        className="liquid-glass p-12 rounded-3xl w-full max-w-xl text-center border border-white/5 shadow-2xl"
      >
        <div className="mb-10 flex justify-center">
          <div className="w-16 h-16 rounded-full border-[3px] border-white/10 border-t-white animate-spin" />
        </div>
        
        <h3 className="text-2xl text-white tracking-tight mb-8">
          {activeStep < steps.length ? steps[activeStep] : 'Finalizing...'}...
        </h3>

        <div className="space-y-4 text-left max-w-md mx-auto">
          {steps.map((step, idx) => (
            <div key={idx} className={`flex items-center gap-4 transition-all duration-300 ${idx === activeStep ? 'opacity-100 transform translate-x-2' : idx < activeStep ? 'opacity-40' : 'opacity-20'}`}>
              <div className={`w-6 h-6 rounded-full flex items-center justify-center flex-shrink-0 ${idx < activeStep ? 'bg-green-500/20 text-green-400' : idx === activeStep ? 'bg-white/10 text-white' : 'bg-transparent border border-white/20 text-transparent'}`}>
                {idx < activeStep ? (
                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" /></svg>
                ) : idx === activeStep ? (
                  <div className="w-2 h-2 rounded-full bg-white animate-pulse" />
                ) : null}
              </div>
              <span className={`text-sm font-medium ${idx === activeStep ? 'text-white' : 'text-white/60'}`}>{step}</span>
            </div>
          ))}
        </div>
      </motion.div>
    </div>
  );
}

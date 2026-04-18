import { useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import Index from './components/Index'
import AboutSection from './components/AboutSection'
import FeaturedVideoSection from './components/FeaturedVideoSection'
import PhilosophySection from './components/PhilosophySection'
import ServicesSection from './components/ServicesSection'
import Dashboard from './components/Dashboard'

function App() {
  const [view, setView] = useState<'landing' | 'dashboard'>('landing');
  const [scrapedUrl, setScrapedUrl] = useState<string>('');

  const handleAuthSuccess = (url: string) => {
    setScrapedUrl(url);
    setView('dashboard');
    window.scrollTo(0, 0);
  };

  return (
    <div className="w-full bg-black min-h-screen text-white">
      <AnimatePresence mode="wait">
        {view === 'landing' ? (
          <motion.div
            key="landing"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0, y: -50 }}
            transition={{ duration: 0.6 }}
          >
            <Index onAuthSuccess={handleAuthSuccess} />
            <AboutSection />
            <FeaturedVideoSection />
            <PhilosophySection />
            <ServicesSection />
          </motion.div>
        ) : (
          <motion.div
            key="dashboard"
            initial={{ opacity: 0, y: 50 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.8 }}
          >
            <Dashboard targetUrl={scrapedUrl} />
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}

export default App

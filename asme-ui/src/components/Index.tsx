import { useRef, useEffect, useState } from 'react';
import { Globe, ArrowRight, Instagram, Twitter, Loader2 } from 'lucide-react';
import AuthModal from './AuthModal';

interface IndexProps {
  onAuthSuccess: (url: string) => void;
}

export default function Index({ onAuthSuccess }: IndexProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [url, setUrl] = useState('');
  const [isAuthModalOpen, setIsAuthModalOpen] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!url) return;
    setIsAuthModalOpen(true);
  };

  const handleAuthComplete = () => {
    setIsAuthModalOpen(false);
    onAuthSuccess(url);
  };

  useEffect(() => {
    const video = videoRef.current;
    if (!video) return;

    let fadeAnimation: number;

    const animateOpacity = (start: number, end: number, duration: number, callback?: () => void) => {
      const startTime = performance.now();
      
      const update = (currentTime: number) => {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        
        if (video) {
          video.style.opacity = (start + (end - start) * progress).toString();
        }

        if (progress < 1) {
          fadeAnimation = requestAnimationFrame(update);
        } else if (callback) {
          callback();
        }
      };
      
      fadeAnimation = requestAnimationFrame(update);
    };

    const handleCanPlay = () => {
      video.play().catch(() => {});
      animateOpacity(0, 1, 500);
    };

    const handleTimeUpdate = () => {
      // Crossfade to black in the last 0.55s
      const remainingTime = video.duration - video.currentTime;
      if (remainingTime <= 0.55 && video.style.opacity === '1') {
        video.style.opacity = '0.99'; // Prevent re-triggering
        animateOpacity(1, 0, 500);
      }
    };

    const handleEnded = () => {
      video.style.opacity = '0';
      setTimeout(() => {
        video.currentTime = 0;
        video.play().catch(() => {});
        animateOpacity(0, 1, 500);
      }, 100);
    };

    video.addEventListener('canplay', handleCanPlay);
    video.addEventListener('timeupdate', handleTimeUpdate);
    video.addEventListener('ended', handleEnded);

    return () => {
      cancelAnimationFrame(fadeAnimation);
      video.removeEventListener('canplay', handleCanPlay);
      video.removeEventListener('timeupdate', handleTimeUpdate);
      video.removeEventListener('ended', handleEnded);
    };
  }, []);

  return (
    <>
      <AuthModal 
        isOpen={isAuthModalOpen} 
        onClose={() => setIsAuthModalOpen(false)} 
        onSuccess={handleAuthComplete}
      />
      
      <section className="min-h-screen overflow-hidden relative flex flex-col">
        <video 
          ref={videoRef}
          src="https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20260405_074625_a81f018a-956b-43fb-9aee-4d1508e30e6a.mp4"
          muted
          playsInline
          preload="auto"
          className="absolute inset-0 w-full h-full object-cover object-bottom transition-opacity"
          style={{ opacity: 0 }}
        />
      
      <div className="relative z-20 px-6 py-6 w-full">
        <nav className="liquid-glass rounded-full max-w-5xl mx-auto px-6 py-3 flex items-center justify-between">
          <div className="flex items-center gap-8">
            <div className="flex items-center gap-2">
              <Globe className="w-6 h-6 text-white" />
              <span className="text-white font-semibold text-lg tracking-tight">CASVU</span>
            </div>
            <div className="hidden md:flex items-center gap-8 ml-8">
              <a href="#" className="text-white/80 hover:text-white text-sm font-medium transition-colors">Generator</a>
              <a href="#" className="text-white/80 hover:text-white text-sm font-medium transition-colors">Pricing</a>
              <a href="#" className="text-white/80 hover:text-white text-sm font-medium transition-colors">Technology</a>
            </div>
          </div>
          <div className="flex items-center gap-6">
            <button className="text-white text-sm font-medium transition-colors hover:text-white/80">
              Sign Up
            </button>
            <button className="liquid-glass rounded-full px-6 py-2 text-white text-sm font-medium hover:bg-white/5 transition-colors">
              Login
            </button>
          </div>
        </nav>
      </div>

      <div className="relative z-10 flex-1 flex flex-col items-center justify-center px-6 py-12 text-center -translate-y-[20%]">
        <h1 className="text-7xl md:text-8xl lg:text-9xl text-white tracking-tight whitespace-nowrap mb-8" style={{ fontFamily: "'Instrument Serif', serif" }}>
          Own the <em className="italic font-normal text-white/90">answer</em>.
        </h1>
        
        <form 
          onSubmit={handleSubmit}
          className="liquid-glass rounded-full max-w-xl w-full pl-6 pr-2 py-2 flex items-center gap-3 mb-6"
        >
          <input 
            type="url" 
            required
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="Paste your brand URL" 
            className="flex-1 bg-transparent border-none outline-none text-white placeholder:text-white/40 text-base"
          />
          <button 
            type="submit" 
            className="bg-white hover:bg-gray-200 transition-colors rounded-full p-3 text-black flex items-center justify-center disabled:opacity-50"
          >
            <ArrowRight className="w-5 h-5" />
          </button>
        </form>

        <p className="text-white text-sm leading-relaxed px-4 max-w-lg mx-auto mb-10 opacity-80">
          Transform raw website data into GEO-optimized citations. Own the answer in the post-search era.
        </p>

        <button className="liquid-glass rounded-full px-8 py-3 text-white text-sm font-medium hover:bg-white/5 transition-colors">
          Manifesto
        </button>
      </div>

      <div className="relative z-10 flex justify-center gap-4 pb-12 mt-auto">
        <button className="liquid-glass rounded-full p-4 text-white/80 hover:text-white hover:bg-white/5 transition-all">
          <Instagram className="w-5 h-5" />
        </button>
        <button className="liquid-glass rounded-full p-4 text-white/80 hover:text-white hover:bg-white/5 transition-all">
          <Twitter className="w-5 h-5" />
        </button>
        <button className="liquid-glass rounded-full p-4 text-white/80 hover:text-white hover:bg-white/5 transition-all">
          <Globe className="w-5 h-5" />
        </button>
      </div>
    </section>
  </>
  );
}

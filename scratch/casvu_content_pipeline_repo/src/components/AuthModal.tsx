import { motion } from 'framer-motion';
import { X, Github, Mail, ArrowRight } from 'lucide-react';
import { useState } from 'react';

interface AuthModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
}

export default function AuthModal({ isOpen, onClose, onSuccess }: AuthModalProps) {
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (!isOpen) return null;

  const handleSimulatedAuth = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    setIsSubmitting(true);
    setTimeout(() => {
      setIsSubmitting(false);
      onSuccess();
    }, 1500); // Simulate network delay
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center px-4">
      <motion.div 
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="absolute inset-0 bg-black/60 backdrop-blur-sm"
        onClick={onClose}
      />
      
      <motion.div
        initial={{ opacity: 0, scale: 0.95, y: 20 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        exit={{ opacity: 0, scale: 0.95, y: 20 }}
        transition={{ type: "spring", duration: 0.5, bounce: 0.3 }}
        className="liquid-glass relative w-full max-w-md rounded-3xl p-8 border border-white/10 shadow-2xl"
      >
        <button 
          onClick={onClose}
          className="absolute top-6 right-6 text-white/40 hover:text-white transition-colors"
        >
          <X className="w-5 h-5" />
        </button>

        <div className="text-center mb-8">
          <h2 className="text-3xl text-white tracking-tight mb-2">Create Account</h2>
          <p className="text-white/60 text-sm">Save your scans and unlock the full Agentic Dashboard.</p>
        </div>

        <form onSubmit={handleSimulatedAuth} className="space-y-4 mb-6">
          <input 
            type="email" 
            placeholder="name@company.com" 
            required
            className="w-full bg-black/50 border border-white/10 rounded-xl px-4 py-3 text-white placeholder:text-white/30 focus:outline-none focus:border-white/30 transition-colors"
          />
          <button 
            type="submit"
            disabled={isSubmitting}
            className="w-full bg-white hover:bg-gray-200 text-black font-semibold py-3 px-4 rounded-xl flex justify-center items-center gap-2 transition-colors disabled:opacity-70"
          >
            {isSubmitting ? (
              <span className="flex items-center gap-2">Authenticating... <div className="w-4 h-4 border-2 border-black/20 border-t-black rounded-full animate-spin"/></span>
            ) : (
              <span className="flex items-center gap-2">Continue with Email <ArrowRight className="w-4 h-4" /></span>
            )}
          </button>
        </form>

        <div className="flex items-center gap-4 mb-6">
          <div className="flex-1 h-px bg-white/10" />
          <span className="text-white/40 text-xs text-uppercase tracking-wider">OR</span>
          <div className="flex-1 h-px bg-white/10" />
        </div>

        <div className="space-y-3">
          <button 
            type="button"
            onClick={() => handleSimulatedAuth()}
            className="w-full liquid-glass hover:bg-white/5 border border-white/10 text-white font-medium py-3 px-4 rounded-xl flex justify-center items-center gap-3 transition-colors"
          >
            <svg viewBox="0 0 24 24" className="w-5 h-5 fill-current"><path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4"/><path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"/><path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" fill="#FBBC05"/><path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335"/><path d="M1 1h22v22H1z" fill="none"/></svg>
            Continue with Google
          </button>
          <button 
            type="button"
            onClick={() => handleSimulatedAuth()}
            className="w-full liquid-glass hover:bg-white/5 border border-white/10 text-white font-medium py-3 px-4 rounded-xl flex justify-center items-center gap-3 transition-colors"
          >
            <Github className="w-5 h-5" />
            Continue with GitHub
          </button>
        </div>

        <p className="text-center text-white/40 text-xs mt-8">
          By continuing, you agree to our Terms of Service and Privacy Policy.
        </p>
      </motion.div>
    </div>
  );
}

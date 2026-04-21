import React from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { ArrowRight, Activity, Database, Lock } from 'lucide-react';
import ThemeToggle from '../components/ThemeToggle';
import { useStore } from '../store/useStore';

export default function Landing() {
  const navigate = useNavigate();
  const { theme } = useStore();

  const isLight = theme === 'light';

  return (
    <div className={`min-h-screen relative overflow-hidden flex flex-col ${isLight ? 'bg-background' : 'bg-background'} transition-colors duration-500`}>
      
      {/* Navbar */}
      <nav className={`w-full px-8 py-5 flex items-center justify-between z-10 ${isLight ? 'bg-surface shadow-[0_4px_30px_rgba(0,0,0,0.05)]' : 'border-b border-borderBase bg-surface/50 backdrop-blur-md'}`}>
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-primary to-blue-400 flex items-center justify-center shadow-lg">
            <Activity className="text-white" />
          </div>
          <span className="text-xl font-bold tracking-tight">DataSage</span>
        </div>
        <div className="flex items-center gap-6">
          <ThemeToggle />
          <button 
            onClick={() => navigate('/auth')}
            className={`font-medium transition-all ${isLight ? 'text-textMuted hover:text-primary' : 'text-textMuted hover:text-white'}`}
          >
            Login
          </button>
          <button 
            onClick={() => navigate('/auth')}
            className={`px-5 py-2.5 rounded-xl font-semibold transition-all ${
              isLight 
              ? 'bg-neumorphDark text-textMain shadow-neumorph-light hover:shadow-neumorph-light-inset' 
              : 'bg-primary text-white hover:bg-primaryHover shadow-[0_0_20px_rgba(59,130,246,0.3)]'
            }`}
          >
            Get Started
          </button>
        </div>
      </nav>

      {/* Hero Section */}
      <main className="flex-1 flex flex-col items-center justify-center text-center px-4 z-10 relative">
        <motion.div
           initial={{ opacity: 0, y: 30 }}
           animate={{ opacity: 1, y: 0 }}
           transition={{ duration: 0.8, ease: "easeOut" }}
           className="max-w-4xl mx-auto flex flex-col items-center"
        >
          {/* Badge */}
          <div className={`inline-flex items-center gap-2 px-4 py-2 rounded-full mb-8 text-sm font-medium ${
            isLight ? 'bg-primary/10 text-primary' : 'bg-primary/10 border border-primary/20 text-primary'
          }`}>
            <span className="relative flex h-2.5 w-2.5">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-primary"></span>
            </span>
            DataSage AI v2.0 is now live
          </div>

          <h1 className="text-5xl md:text-7xl font-extrabold tracking-tight leading-tight mb-6">
            The Intelligent <br/>
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-primary to-cyan-400">
              Analytics OS
            </span>
          </h1>

          <p className="text-lg md:text-xl text-textMuted max-w-2xl mb-12">
            Transform raw data into strategic insights in seconds. DataSage acts as your autonomous AI business analyst, generating reports, spotting anomalies, and predicting trends.
          </p>

          <div className="flex items-center gap-4">
            <button 
              onClick={() => navigate('/auth')}
              className={`group flex items-center gap-3 px-8 py-4 rounded-xl font-bold text-lg transition-all ${
                isLight 
                ? 'bg-primary text-white shadow-lg hover:bg-primaryHover' 
                : 'bg-primary text-white hover:bg-primaryHover hover:shadow-[0_0_30px_rgba(59,130,246,0.5)]'
              }`}
            >
              Start Analyzing Now
              <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
            </button>
          </div>
        </motion.div>
      </main>

      {/* Abstract Background Decoration */}
      {!isLight && (
        <div className="absolute inset-0 z-0 overflow-hidden pointer-events-none">
          <div className="absolute top-[-20%] left-[-10%] w-[50%] h-[50%] bg-primary/20 blur-[120px] rounded-full" />
          <div className="absolute bottom-[-20%] right-[-10%] w-[50%] h-[50%] bg-cyan-500/10 blur-[120px] rounded-full" />
        </div>
      )}
    </div>
  );
}

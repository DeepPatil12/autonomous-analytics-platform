import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useStore } from '../store/useStore';
import { Sparkles, Mail, Lock, ArrowRight } from 'lucide-react';
import { GoogleOAuthProvider, GoogleLogin } from '@react-oauth/google';

// NOTE: Add this to your backend/.env or frontend/.env (REACT_APP_GOOGLE_CLIENT_ID)
const GOOGLE_CLIENT_ID = process.env.REACT_APP_GOOGLE_CLIENT_ID || "204896433776-mhlkhc45eq2hfr4t98jhn8c6jsbo5etf.apps.googleusercontent.com";

const parseJwt = (token) => {
  try {
    const base64Url = token.split('.')[1];
    const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
    const jsonPayload = decodeURIComponent(window.atob(base64).split('').map(function(c) {
        return '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2);
    }).join(''));
    return JSON.parse(jsonPayload);
  } catch (e) {
    console.error("JWT Parse Error:", e);
    return null;
  }
};

export default function Auth() {
  const navigate = useNavigate();
  const { theme, login } = useStore();
  const [isLogin, setIsLogin] = useState(true);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  
  const isLight = theme === 'light';

  const handleEmailAuth = (e) => {
    e.preventDefault();
    if(email && password) {
      login({ name: email.split('@')[0], email, avatar: 'U' });
      navigate('/dashboard');
    }
  };

  const onGoogleSuccess = (credentialResponse) => {
    try {
      const decoded = parseJwt(credentialResponse.credential);
      if (!decoded) throw new Error("Invalid Token payload");
      
      login({ 
        name: decoded.name || 'Google User', 
        email: decoded.email, 
        avatar: decoded.picture 
      });
      navigate('/dashboard');
    } catch (err) {
      console.error(err);
      alert("Failed to decode Google Token: " + err.message);
    }
  };

  const onGoogleError = () => {
    console.error('Google Login Failed');
    alert("Google Authentication failed. Are you sure your REACT_APP_GOOGLE_CLIENT_ID is configured properly?");
  };

  // Mock bypass for development without Client ID
  const handleBypass = () => {
    login({ name: 'Demo User', email: 'demo@datasage.ai', avatar: 'D' });
    navigate('/dashboard');
  };

  return (
    <GoogleOAuthProvider clientId={GOOGLE_CLIENT_ID}>
      <div className={`min-h-screen flex items-center justify-center p-4 relative overflow-hidden ${isLight ? 'bg-background' : 'bg-[#0f1115]'}`}>
        
        {/* Abstract Backgrounds */}
        {!isLight && (
          <>
            <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] bg-primary/20 blur-[120px] rounded-full"></div>
            <div className="absolute bottom-[-10%] right-[-10%] w-[40%] h-[40%] bg-cyan-500/20 blur-[120px] rounded-full"></div>
          </>
        )}

        <div className={`w-full max-w-md p-8 relative rounded-3xl ${
          isLight ? 'bg-surface shadow-neumorph-light border border-borderBase' : 'glass-panel border-white/10 shadow-2xl'
        }`}>
          
          <div className="flex flex-col items-center mb-8">
            <div className="w-14 h-14 rounded-2xl bg-gradient-to-tr from-cyan-500 to-primary flex items-center justify-center text-white mb-4 shadow-lg shadow-primary/30">
              <Sparkles className="w-7 h-7" />
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-center">
              {isLogin ? 'Welcome back' : 'Create an account'}
            </h2>
            <p className="text-sm text-textMuted text-center mt-2">
              Sign in to DataSage to continue analyzing your enterprise data.
            </p>
          </div>

          <div className="flex bg-black/5 dark:bg-black/20 p-1 rounded-xl mb-6">
            <button 
              onClick={() => setIsLogin(true)}
              className={`flex-1 py-2 text-sm font-semibold rounded-lg transition-all ${
                isLogin 
                  ? (isLight ? 'bg-white shadow-sm text-primary' : 'bg-surface text-primary shadow-sm') 
                  : 'text-textMuted'
              }`}
            >
              Log In
            </button>
            <button 
              onClick={() => setIsLogin(false)}
              className={`flex-1 py-2 text-sm font-semibold rounded-lg transition-all ${
                !isLogin 
                  ? (isLight ? 'bg-white shadow-sm text-primary' : 'bg-surface text-primary shadow-sm') 
                  : 'text-textMuted'
              }`}
            >
              Sign Up
            </button>
          </div>

          <form onSubmit={handleEmailAuth} className="space-y-4 mb-6">
            <div className="space-y-1">
              <label className="text-xs font-semibold uppercase tracking-wider text-textMuted">Email Address</label>
              <div className="relative">
                <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-textMuted" />
                <input 
                  type="email" 
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className={`w-full pl-10 pr-4 py-3 rounded-xl text-sm focus:outline-none transition-all ${
                    isLight 
                      ? 'bg-background shadow-neumorph-light-inset border-transparent focus:ring-2 focus:ring-primary/50' 
                      : 'bg-background/80 border border-borderBase focus:border-primary text-white'
                  }`}
                  placeholder="you@company.com"
                  required
                />
              </div>
            </div>

            <div className="space-y-1">
              <label className="text-xs font-semibold uppercase tracking-wider text-textMuted">Password</label>
              <div className="relative">
                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-textMuted" />
                <input 
                  type="password" 
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className={`w-full pl-10 pr-4 py-3 rounded-xl text-sm focus:outline-none transition-all ${
                    isLight 
                      ? 'bg-background shadow-neumorph-light-inset border-transparent focus:ring-2 focus:ring-primary/50' 
                      : 'bg-background/80 border border-borderBase focus:border-primary text-white'
                  }`}
                  placeholder="••••••••"
                  required
                />
              </div>
            </div>

            <button 
              type="submit"
              className="w-full flex items-center justify-center gap-2 py-3 rounded-xl bg-primary text-white font-bold hover:bg-primaryHover transition-colors shadow-lg shadow-primary/30"
            >
              {isLogin ? 'Sign In' : 'Create Account'} <ArrowRight className="w-4 h-4" />
            </button>
          </form>

          <div className="relative flex items-center justify-center mb-6">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-borderBase/50"></div>
            </div>
            <div className={`relative px-4 text-xs ${isLight ? 'bg-surface text-textMuted' : 'bg-[#0f1115] text-textMuted'}`}>
              OR CONTINUE WITH
            </div>
          </div>

          <div className="flex justify-center flex-col items-center gap-3">
             <GoogleLogin 
               onSuccess={onGoogleSuccess} 
               onError={onGoogleError}
               theme={isLight ? "outline" : "filled_black"}
               shape="pill"
               size="large"
               text={isLogin ? "signin_with" : "signup_with"}
             />

             {/* Developer bypass helper */}
             <button onClick={handleBypass} className="text-xs text-textMuted hover:text-primary transition-colors mt-2 underline">
               Skip Auth (Dev Mode)
             </button>
          </div>

        </div>
      </div>
    </GoogleOAuthProvider>
  );
}

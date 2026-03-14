/**
 * App.js — Root Application Component
 */

import React, { useState } from 'react';
import Dashboard from './pages/Dashboard';
import Landing from './pages/Landing';
import { AnimatePresence, motion } from 'framer-motion';

export default function App() {
  const [showDashboard, setShowDashboard] = useState(false);

  return (
    <AnimatePresence mode="wait">
      {!showDashboard ? (
        <motion.div
          key="landing"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0, scale: 0.98 }}
          transition={{ duration: 0.4 }}
          style={{ height: '100vh', width: '100vw' }}
        >
          <Landing onGetStarted={() => setShowDashboard(true)} />
        </motion.div>
      ) : (
        <motion.div
          key="dashboard"
          initial={{ opacity: 0, scale: 1.02 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.4 }}
          style={{ height: '100vh', width: '100vw' }}
        >
          <Dashboard />
        </motion.div>
      )}
    </AnimatePresence>
  );
}

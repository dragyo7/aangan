import type { ReactNode } from 'react';
import { motion } from 'motion/react';

export const AANGAN_EASE = [0.16, 1, 0.3, 1] as const;
export const AANGAN_SPRING = { type: 'spring' as const, stiffness: 420, damping: 32 };

/** Warm expanding halo rendered behind an active recording button (GPU transform/opacity only). */
export function VoicePulseRing({ active, color = '#a6522c' }: { active: boolean; color?: string }) {
  if (!active) return null;
  return (
    <motion.span
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 rounded-2xl"
      style={{ border: `2.5px solid ${color}` }}
      initial={{ opacity: 0.75, scale: 1 }}
      animate={{ opacity: 0, scale: 1.07 }}
      transition={{ duration: 1.25, ease: 'easeOut', repeat: Infinity }}
    />
  );
}

/** Gentle animated waveform bars shown while audio is recording or playing. */
export function AudioBars({ active, color = 'currentColor' }: { active: boolean; color?: string }) {
  if (!active) return null;
  const delays = [0, 0.14, 0.28, 0.1];
  return (
    <span aria-hidden="true" className="inline-flex h-5 items-center gap-[3px]">
      {delays.map((delay, i) => (
        <motion.span
          key={i}
          className="inline-block w-[3px] rounded-full"
          style={{ backgroundColor: color, height: '100%' }}
          initial={{ scaleY: 0.3 }}
          animate={{ scaleY: [0.3, 1, 0.35] }}
          transition={{ duration: 0.85, delay, repeat: Infinity, ease: 'easeInOut' }}
        />
      ))}
    </span>
  );
}

/** Soft celebration pop for confirmation moments (e.g. elder reply sent, memory approved). */
export function SuccessBloom({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.96, y: 6 }}
      animate={{ opacity: 1, scale: 1, y: 0 }}
      exit={{ opacity: 0, scale: 0.98, y: -4 }}
      transition={{ duration: 0.24, ease: AANGAN_EASE }}
      className={className}
    >
      {children}
    </motion.div>
  );
}

/** Tactile spring button wrapper for high-emphasis actions (elder quick replies, listen, voice). */
export function TactilePress({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <motion.div
      whileHover={{ y: -1 }}
      whileTap={{ scale: 0.975 }}
      transition={AANGAN_SPRING}
      className={className}
    >
      {children}
    </motion.div>
  );
}

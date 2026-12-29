import React, { useEffect, useRef, useState } from 'react';
import { Play, Pause, RotateCcw, SkipForward, Activity } from 'lucide-react';

export default function StitchSimulatorPlayer({
    totalStitches = 1000,
    progress: controlledProgress,
    onProgressChange,
    embedded = false
}) {
    const [internalProgress, setInternalProgress] = useState(100);
    const [isPlaying, setIsPlaying] = useState(false);
    const [speed, setSpeed] = useState(5);

    const progress = controlledProgress !== undefined ? controlledProgress : internalProgress;
    const setProgress = (valOrFn) => {
        const next = typeof valOrFn === 'function' ? valOrFn(progress) : valOrFn;
        if (onProgressChange) onProgressChange(next);
        else setInternalProgress(next);
    };

    const currentStitch = Math.round((totalStitches * (progress || 0)) / 100);
    const animFrameRef = useRef(null);
    const lastTimeRef = useRef(null);

    useEffect(() => {
        if (!isPlaying) {
            if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current);
            lastTimeRef.current = null;
            return;
        }

        const animate = (time) => {
            if (lastTimeRef.current != null) {
                const deltaMs = time - lastTimeRef.current;
                const step = (deltaMs / 15000) * 100 * (speed || 5);
                setProgress(prev => {
                    const next = prev + step;
                    if (next >= 100) {
                        setIsPlaying(false);
                        return 100;
                    }
                    return next;
                });
            }
            lastTimeRef.current = time;
            animFrameRef.current = requestAnimationFrame(animate);
        };

        animFrameRef.current = requestAnimationFrame(animate);
        return () => {
            if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current);
        };
    }, [isPlaying, speed]);

    const wrapperClass = embedded
        ? "flex items-center gap-2 bg-slate-800/80 border border-slate-700/60 px-2.5 py-1 rounded-lg text-slate-200"
        : "flex items-center gap-3 bg-slate-900/90 border border-slate-700/80 px-4 py-2 rounded-xl backdrop-blur-md shadow-2xl z-20 text-slate-200";

    return (
        <div className={wrapperClass}>
            <button
                onClick={() => {
                    if (progress >= 100 && !isPlaying) setProgress(0);
                    setIsPlaying(prev => !prev);
                }}
                className="w-7 h-7 rounded-lg bg-sky-500 hover:bg-sky-400 text-slate-950 flex items-center justify-center transition-transform active:scale-95 shadow-sm"
                title={isPlaying ? 'Pause simulation' : 'Play stitch simulation'}
            >
                {isPlaying ? <Pause size={14} /> : <Play size={14} className="ml-0.5" />}
            </button>

            <button
                onClick={() => { setIsPlaying(false); setProgress(0); }}
                className="p-1.5 rounded-md hover:bg-slate-800 text-slate-400 hover:text-slate-200 transition-colors"
                title="Reset to start"
            >
                <RotateCcw size={15} />
            </button>

            <button
                onClick={() => { setIsPlaying(false); setProgress(100); }}
                className="p-1.5 rounded-md hover:bg-slate-800 text-slate-400 hover:text-slate-200 transition-colors"
                title="Show full design"
            >
                <SkipForward size={15} />
            </button>

            <div className="flex items-center gap-2 flex-1 min-w-[140px] max-w-[280px]">
                <input
                    type="range"
                    min="0"
                    max="100"
                    step="0.5"
                    value={progress ?? 100}
                    onChange={(e) => {
                        setIsPlaying(false);
                        setProgress(parseFloat(e.target.value));
                    }}
                    className="w-full h-1.5 bg-slate-700 rounded-lg appearance-none cursor-pointer accent-sky-400"
                />
            </div>

            <div className="flex items-center gap-1.5 font-mono text-xs text-slate-300 min-w-[115px]">
                <Activity size={13} className={isPlaying ? 'text-emerald-400 animate-pulse' : 'text-slate-500'} />
                <span>{currentStitch.toLocaleString()} / {totalStitches.toLocaleString()}</span>
            </div>

            <div className="flex items-center gap-1 bg-slate-800/80 rounded-lg p-0.5 border border-slate-700/60 text-[11px] font-bold">
                {[1, 5, 10, 25].map(spd => (
                    <button
                        key={spd}
                        onClick={() => setSpeed(spd)}
                        className={`px-1.5 py-0.5 rounded transition-colors ${
                            speed === spd ? 'bg-sky-500 text-slate-950' : 'text-slate-400 hover:text-slate-200'
                        }`}
                    >
                        {spd}x
                    </button>
                ))}
            </div>
        </div>
    );
}

import React, { useState, useRef, useCallback } from 'react';
import {
  Upload,
  Sparkles,
  Box,
  Layers,
  Image as ImageIcon,
  Download,
  RotateCw,
  FlipHorizontal,
  FlipVertical,
  ZoomIn,
  ZoomOut,
  Scissors,
  Crosshair,
  Palette,
  Ruler,
  Clock,
  Hash,
  AlertCircle,
  Loader2,
  FileCode2,
} from 'lucide-react';
import EmbroideryViewer3D from './components/EmbroideryViewer3D.jsx';
import StitchSimulatorPlayer from './components/StitchSimulatorPlayer.jsx';

const EXPORT_FORMATS = ['dst', 'pes', 'jef', 'vp3', 'exp', 'xxx', 'u01', 'pec'];
const ACCEPT_EXTENSIONS = '.dst,.pes,.pec,.jef,.hus,.vp3,.vip,.exp,.xxx,.u01,.sew,.pcs,.tap';

function fileToBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const res = String(reader.result || '');
      const idx = res.indexOf(',');
      resolve(idx >= 0 ? res.slice(idx + 1) : res);
    };
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });
}

function downloadBase64File(base64, filename) {
  const bin = atob(base64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  const blob = new Blob([bytes], { type: 'application/octet-stream' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export default function App() {
  const [design, setDesign] = useState(null);
  const [fileInfo, setFileInfo] = useState({ filename: '', base64: '' });
  const [viewMode, setViewMode] = useState('3d'); // '3d' | 'svg' | 'png'
  const [stitchProgress, setStitchProgress] = useState(100);
  const [threadWidth, setThreadWidth] = useState(2.2);
  const [exportFormat, setExportFormat] = useState('pes');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef(null);

  const handleLoadFile = useCallback(async (file) => {
    if (!file) return;
    setLoading(true);
    setError('');
    try {
      const base64 = await fileToBase64(file);
      const res = await fetch('/api/parse', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ filename: file.name, dataBase64: base64 }),
      });
      const data = await res.json();
      if (!data.success) {
        throw new Error(data.error || 'Failed to parse embroidery file');
      }
      setDesign(data);
      setFileInfo({ filename: file.name, base64 });
      setStitchProgress(100);
    } catch (err) {
      setError(err.message || 'Error loading file');
    } finally {
      setLoading(false);
    }
  }, []);

  const handleLoadSample = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await fetch('/api/sample');
      const data = await res.json();
      if (!data.success) throw new Error(data.error || 'Failed to load sample');
      setDesign(data);
      setFileInfo({ filename: data.filename || 'sample_rosette.pes', base64: data.fileBase64 || '' });
      setStitchProgress(100);
    } catch (err) {
      setError(err.message || 'Error loading sample');
    } finally {
      setLoading(false);
    }
  };

  const handleEdit = async (operations) => {
    if (!fileInfo.base64) return;
    setLoading(true);
    setError('');
    try {
      const res = await fetch('/api/edit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          filename: fileInfo.filename,
          dataBase64: fileInfo.base64,
          operations,
        }),
      });
      const data = await res.json();
      if (!data.success) throw new Error(data.error || 'Failed to edit design');
      setDesign(data);
      if (data.fileBase64) {
        setFileInfo((prev) => ({ ...prev, base64: data.fileBase64 }));
      }
    } catch (err) {
      setError(err.message || 'Edit failed');
    } finally {
      setLoading(false);
    }
  };

  const handleExport = async () => {
    if (!fileInfo.base64) return;
    setLoading(true);
    setError('');
    try {
      const res = await fetch('/api/convert', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          filename: fileInfo.filename,
          dataBase64: fileInfo.base64,
          outputFormat: exportFormat,
        }),
      });
      const data = await res.json();
      if (!data.success) throw new Error(data.error || 'Conversion failed');
      downloadBase64File(data.dataBase64, data.filename);
    } catch (err) {
      setError(err.message || 'Export failed');
    } finally {
      setLoading(false);
    }
  };

  const onDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer?.files?.[0];
    if (file) handleLoadFile(file);
  };

  const metrics = design?.metrics || {};

  return (
    <div className="min-h-screen h-screen flex flex-col bg-slate-950 text-slate-100 overflow-hidden">
      {/* Top Studio Bar */}
      <header className="h-14 border-b border-slate-800/80 bg-slate-900/70 backdrop-blur-md px-4 flex items-center justify-between shrink-0 z-30">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-sky-400 to-indigo-500 flex items-center justify-center shadow-lg shadow-sky-500/20">
            <FileCode2 size={18} className="text-slate-950" />
          </div>
          <div>
            <h1 className="text-sm font-semibold tracking-tight text-slate-100">
              Open Embroidery Studio
            </h1>
            <p className="text-[11px] text-slate-400">
              {fileInfo.filename || 'DST · PES · JEF · HUS · VP3 · EXP · XXX'}
            </p>
          </div>
        </div>

        {/* Center View Switcher */}
        {design && (
          <div className="hidden md:flex items-center gap-1 bg-slate-950/80 p-1 rounded-lg border border-slate-800">
            {[
              { id: '3d', label: '3D Thread', icon: Box },
              { id: 'svg', label: '2D Vector', icon: Layers },
              { id: 'png', label: 'Preview', icon: ImageIcon },
            ].map(({ id, label, icon: Icon }) => (
              <button
                key={id}
                onClick={() => setViewMode(id)}
                className={`flex items-center gap-1.5 px-3 py-1 rounded-md text-xs font-medium transition-all ${
                  viewMode === id
                    ? 'bg-sky-500 text-slate-950 shadow-sm'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                <Icon size={13} />
                {label}
              </button>
            ))}
          </div>
        )}

        {/* Right Actions */}
        <div className="flex items-center gap-2">
          <input
            ref={fileInputRef}
            type="file"
            accept={ACCEPT_EXTENSIONS}
            className="hidden"
            onChange={(e) => handleLoadFile(e.target.files?.[0])}
          />
          <button
            onClick={handleLoadSample}
            disabled={loading}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition-colors disabled:opacity-50"
          >
            <Sparkles size={13} className="text-amber-400" />
            Load Sample
          </button>
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={loading}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-sky-500 hover:bg-sky-400 text-slate-950 transition-colors shadow-sm disabled:opacity-50"
          >
            <Upload size={13} />
            Open File
          </button>

          {design && (
            <div className="flex items-center gap-1 pl-2 border-l border-slate-800">
              <select
                value={exportFormat}
                onChange={(e) => setExportFormat(e.target.value)}
                className="bg-slate-900 border border-slate-700 rounded-lg px-2 py-1.5 text-xs uppercase font-mono text-slate-200 focus:outline-none focus:border-sky-500"
              >
                {EXPORT_FORMATS.map((fmt) => (
                  <option key={fmt} value={fmt}>
                    .{fmt}
                  </option>
                ))}
              </select>
              <button
                onClick={handleExport}
                disabled={loading}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-emerald-500 hover:bg-emerald-400 text-slate-950 transition-colors"
                title="Convert and download"
              >
                <Download size={13} />
                Export
              </button>
            </div>
          )}
        </div>
      </header>

      {/* Main Workspace */}
      <div className="flex-1 flex overflow-hidden relative">
        {/* Error Banner */}
        {error && (
          <div className="absolute top-4 left-1/2 -translate-x-1/2 z-40 flex items-center gap-2 bg-rose-950/90 border border-rose-500/50 text-rose-200 px-4 py-2 rounded-xl text-xs shadow-xl backdrop-blur-md">
            <AlertCircle size={14} className="text-rose-400 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {/* Loading Overlay */}
        {loading && (
          <div className="absolute inset-0 z-40 bg-slate-950/50 backdrop-blur-[2px] flex items-center justify-center">
            <div className="flex items-center gap-2.5 bg-slate-900 border border-slate-700 px-4 py-2.5 rounded-xl shadow-2xl text-xs text-slate-200">
              <Loader2 size={16} className="animate-spin text-sky-400" />
              Processing embroidery stitches...
            </div>
          </div>
        )}

        {/* Viewport Area */}
        <main
          className={`flex-1 relative cad-grid flex flex-col items-center justify-center overflow-hidden transition-colors ${
            isDragging ? 'ring-2 ring-inset ring-sky-400 bg-sky-950/20' : ''
          }`}
          onDragOver={(e) => {
            e.preventDefault();
            setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={onDrop}
        >
          {!design ? (
            <div className="max-w-md w-full mx-4 p-8 rounded-2xl border border-dashed border-slate-700/80 bg-slate-900/60 backdrop-blur-md text-center shadow-2xl">
              <div className="w-14 h-14 mx-auto mb-4 rounded-2xl bg-sky-500/10 border border-sky-500/30 flex items-center justify-center text-sky-400">
                <Upload size={26} />
              </div>
              <h2 className="text-lg font-semibold text-slate-100 mb-1">
                Drop your embroidery file here
              </h2>
              <p className="text-xs text-slate-400 mb-6 leading-relaxed">
                Inspect stitches in 3D, simulate sewing order, edit geometry, and convert between
                <span className="text-slate-300 font-mono"> .DST, .PES, .JEF, .HUS, .VP3, .EXP, .XXX</span>.
              </p>
              <div className="flex items-center justify-center gap-3">
                <button
                  onClick={() => fileInputRef.current?.click()}
                  className="px-4 py-2 rounded-xl text-xs font-semibold bg-sky-500 hover:bg-sky-400 text-slate-950 transition-colors"
                >
                  Choose File
                </button>
                <button
                  onClick={handleLoadSample}
                  className="px-4 py-2 rounded-xl text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition-colors"
                >
                  Try Sample Rosette
                </button>
              </div>
            </div>
          ) : (
            <>
              {/* 3D / SVG / PNG Canvas */}
              <div className="w-full h-full flex items-center justify-center p-6 pb-20">
                {viewMode === '3d' && (
                  <EmbroideryViewer3D
                    dadosMatriz={design}
                    threadWidth={threadWidth}
                    stitchProgress={stitchProgress}
                  />
                )}
                {viewMode === 'svg' && design.previewSVG && (
                  <div
                    className="w-full h-full max-w-3xl max-h-[75vh] bg-slate-900/40 border border-slate-800/70 rounded-2xl p-6 shadow-2xl flex items-center justify-center"
                    dangerouslySetInnerHTML={{ __html: design.previewSVG }}
                  />
                )}
                {viewMode === 'png' && design.previewBase64 && (
                  <div className="bg-slate-900/40 border border-slate-800/70 rounded-2xl p-6 shadow-2xl max-w-2xl max-h-[75vh] flex items-center justify-center">
                    <img
                      src={design.previewBase64}
                      alt="Embroidery Preview"
                      className="max-w-full max-h-[65vh] object-contain rounded-lg"
                    />
                  </div>
                )}
              </div>

              {/* Floating Stitch Simulator Bar */}
              {viewMode === '3d' && (
                <div className="absolute bottom-5 left-1/2 -translate-x-1/2 z-20">
                  <StitchSimulatorPlayer
                    totalStitches={metrics.stitch_count || design.stitches || 0}
                    progress={stitchProgress}
                    onProgressChange={setStitchProgress}
                  />
                </div>
              )}
            </>
          )}
        </main>

        {/* Right Inspector Sidebar */}
        {design && (
          <aside className="w-80 border-l border-slate-800/80 bg-slate-900/80 backdrop-blur-md flex flex-col overflow-y-auto shrink-0">
            {/* Metrics */}
            <div className="p-4 border-b border-slate-800/80">
              <h3 className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-3 flex items-center gap-1.5">
                <Ruler size={13} className="text-sky-400" />
                Design Metrics
              </h3>
              <div className="grid grid-cols-2 gap-2">
                <div className="bg-slate-950/70 border border-slate-800/80 rounded-xl p-2.5">
                  <div className="text-[11px] text-slate-400">Dimensions</div>
                  <div className="text-sm font-mono font-semibold text-slate-100 mt-0.5">
                    {design.widthMM} × {design.heightMM} mm
                  </div>
                </div>
                <div className="bg-slate-950/70 border border-slate-800/80 rounded-xl p-2.5">
                  <div className="text-[11px] text-slate-400 flex items-center gap-1">
                    <Hash size={11} /> Stitches
                  </div>
                  <div className="text-sm font-mono font-semibold text-sky-400 mt-0.5">
                    {(metrics.stitch_count || design.stitches || 0).toLocaleString()}
                  </div>
                </div>
                <div className="bg-slate-950/70 border border-slate-800/80 rounded-xl p-2.5">
                  <div className="text-[11px] text-slate-400">Jumps / Trims</div>
                  <div className="text-sm font-mono font-semibold text-slate-200 mt-0.5">
                    {design.jumps || 0} / {design.trims || 0}
                  </div>
                </div>
                <div className="bg-slate-950/70 border border-slate-800/80 rounded-xl p-2.5">
                  <div className="text-[11px] text-slate-400 flex items-center gap-1">
                    <Clock size={11} /> Est. Time
                  </div>
                  <div className="text-sm font-mono font-semibold text-emerald-400 mt-0.5">
                    ~{metrics.estimated_machine_time_min || 1} min
                  </div>
                </div>
              </div>
            </div>

            {/* 3D Thread Thickness */}
            {viewMode === '3d' && (
              <div className="p-4 border-b border-slate-800/80">
                <div className="flex items-center justify-between text-xs mb-2">
                  <span className="text-slate-400 font-medium">3D Thread Thickness</span>
                  <span className="font-mono text-sky-400">{threadWidth.toFixed(1)}</span>
                </div>
                <input
                  type="range"
                  min="1.0"
                  max="4.0"
                  step="0.2"
                  value={threadWidth}
                  onChange={(e) => setThreadWidth(parseFloat(e.target.value))}
                  className="w-full h-1.5 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-sky-400"
                />
              </div>
            )}

            {/* Quick Edit Tools */}
            <div className="p-4 border-b border-slate-800/80">
              <h3 className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-3">
                Quick Transform & Cleanup
              </h3>
              <div className="grid grid-cols-3 gap-2">
                <button
                  onClick={() => handleEdit([{ type: 'rotate', angle: 90 }])}
                  className="flex flex-col items-center gap-1 p-2 rounded-xl bg-slate-950/70 hover:bg-slate-800 border border-slate-800 text-[11px] text-slate-300 transition-colors"
                >
                  <RotateCw size={15} className="text-sky-400" />
                  Rotate 90°
                </button>
                <button
                  onClick={() => handleEdit([{ type: 'flip', axis: 'x' }])}
                  className="flex flex-col items-center gap-1 p-2 rounded-xl bg-slate-950/70 hover:bg-slate-800 border border-slate-800 text-[11px] text-slate-300 transition-colors"
                >
                  <FlipHorizontal size={15} className="text-sky-400" />
                  Flip H
                </button>
                <button
                  onClick={() => handleEdit([{ type: 'flip', axis: 'y' }])}
                  className="flex flex-col items-center gap-1 p-2 rounded-xl bg-slate-950/70 hover:bg-slate-800 border border-slate-800 text-[11px] text-slate-300 transition-colors"
                >
                  <FlipVertical size={15} className="text-sky-400" />
                  Flip V
                </button>
                <button
                  onClick={() => handleEdit([{ type: 'scale', scaleX: 1.1, scaleY: 1.1 }])}
                  className="flex flex-col items-center gap-1 p-2 rounded-xl bg-slate-950/70 hover:bg-slate-800 border border-slate-800 text-[11px] text-slate-300 transition-colors"
                >
                  <ZoomIn size={15} className="text-emerald-400" />
                  Scale +10%
                </button>
                <button
                  onClick={() => handleEdit([{ type: 'scale', scaleX: 0.9, scaleY: 0.9 }])}
                  className="flex flex-col items-center gap-1 p-2 rounded-xl bg-slate-950/70 hover:bg-slate-800 border border-slate-800 text-[11px] text-slate-300 transition-colors"
                >
                  <ZoomOut size={15} className="text-amber-400" />
                  Scale -10%
                </button>
                <button
                  onClick={() => handleEdit([{ type: 'clean_short_stitches', min_length_mm: 0.4 }])}
                  className="flex flex-col items-center gap-1 p-2 rounded-xl bg-slate-950/70 hover:bg-slate-800 border border-slate-800 text-[11px] text-slate-300 transition-colors"
                  title="Remove micro-stitches < 0.4mm"
                >
                  <Scissors size={15} className="text-rose-400" />
                  Clean &lt;0.4mm
                </button>
              </div>
              <button
                onClick={() => handleEdit([{ type: 'center' }])}
                className="mt-2 w-full flex items-center justify-center gap-1.5 py-2 rounded-xl bg-slate-950/70 hover:bg-slate-800 border border-slate-800 text-xs text-slate-300 transition-colors"
              >
                <Crosshair size={13} className="text-sky-400" />
                Center to Origin
              </button>
            </div>

            {/* Thread Palette */}
            <div className="p-4 flex-1">
              <h3 className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-3 flex items-center gap-1.5">
                <Palette size={13} className="text-sky-400" />
                Thread Palette ({design.colors?.length || 0})
              </h3>
              <div className="space-y-2">
                {(design.colors || []).map((c, idx) => (
                  <div
                    key={idx}
                    className="flex items-center justify-between bg-slate-950/70 border border-slate-800/80 rounded-xl px-3 py-2"
                  >
                    <div className="flex items-center gap-2.5 min-w-0">
                      <span
                        className="w-5 h-5 rounded-md border border-white/20 shrink-0 shadow-inner"
                        style={{ backgroundColor: c.hex }}
                      />
                      <div className="min-w-0">
                        <div className="text-xs font-medium text-slate-200 truncate">
                          {c.name || `Color ${idx + 1}`}
                        </div>
                        <div className="text-[10px] font-mono text-slate-500">
                          Needle #{c.needle || idx + 1} · {c.hex}
                        </div>
                      </div>
                    </div>
                    <span className="text-[10px] font-mono text-slate-400 bg-slate-900 px-1.5 py-0.5 rounded border border-slate-800">
                      {c.code || idx + 1}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </aside>
        )}
      </div>
    </div>
  );
}

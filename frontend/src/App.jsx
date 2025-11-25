import React, { useState, useEffect, useRef } from 'react';
import AudioRecorder from './components/AudioRecorder';
import { Languages, Sparkles } from 'lucide-react';

const generatePastelColor = () => {
    const hue = Math.floor(Math.random() * 360);
    return `hsl(${hue}, 70%, 80%)`;
};

function App() {
    const [historyGroups, setHistoryGroups] = useState([]);
    const [currentWords, setCurrentWords] = useState([]);
    const [currentColor, setCurrentColor] = useState(generatePastelColor());
    const bottomRef = useRef(null);

    const handleTranscription = React.useCallback((data) => {
        if (data.type === 'committed') {
            // Commit the current line to history
            if (data.word_pairs && data.word_pairs.length > 0) {
                setHistoryGroups(prev => [
                    ...prev,
                    { color: currentColor, words: data.word_pairs }
                ]);
                // Prepare for next line
                setCurrentWords([]);
                setCurrentColor(generatePastelColor());
            }
        } else if (data.type === 'partial_translation') {
            // Update the current line live
            setCurrentWords(data.word_pairs);
        }
    }, [currentColor]);

    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [historyGroups, currentWords]);

    return (
        <div className="min-h-screen bg-slate-950 text-slate-100 font-sans selection:bg-indigo-500/30">
            {/* Header */}
            <header className="fixed top-0 w-full bg-slate-950/80 backdrop-blur-md border-b border-slate-800 z-50">
                <div className="max-w-6xl mx-auto px-6 h-16 flex items-center justify-between">
                    <div className="flex items-center gap-2">
                        <div className="p-2 bg-indigo-500/10 rounded-lg">
                            <Languages className="w-6 h-6 text-indigo-400" />
                        </div>
                        <h1 className="text-xl font-bold bg-gradient-to-r from-indigo-400 to-purple-400 bg-clip-text text-transparent">
                            LinguaLive
                        </h1>
                    </div>
                    <div className="flex items-center gap-2 text-xs font-medium text-slate-500 px-3 py-1 rounded-full bg-slate-900 border border-slate-800">
                        <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
                        German → English
                    </div>
                </div>
            </header>

            {/* Main Content */}
            <main className="pt-24 pb-40 px-6 max-w-6xl mx-auto">
                {historyGroups.length === 0 && currentWords.length === 0 ? (
                    <div className="flex flex-col items-center justify-center py-20 text-center opacity-50">
                        <Sparkles className="w-12 h-12 text-slate-700 mb-4" />
                        <p className="text-lg text-slate-400">Start speaking to see live translations</p>
                    </div>
                ) : (
                    <div className="flex flex-col gap-6 items-start">
                        {/* History Groups */}
                        {historyGroups.map((group, groupIndex) => (
                            <div key={groupIndex} className="flex flex-wrap gap-4">
                                {group.words.map((pair, index) => (
                                    <div
                                        key={index}
                                        className="flex flex-col items-center justify-center p-4 rounded-xl transition-all duration-300 min-w-[120px] animate-in fade-in zoom-in-95 duration-300"
                                        style={{ backgroundColor: group.color, color: '#1e293b' }}
                                    >
                                        {/* English Translation (Big & Bold) */}
                                        <span className="text-2xl font-bold mb-1 text-center">
                                            {pair.translation}
                                        </span>

                                        {/* Original German (Small & Subtle) */}
                                        <span className="text-xs font-mono opacity-70 uppercase tracking-wider">
                                            {pair.original}
                                        </span>
                                    </div>
                                ))}
                            </div>
                        ))}

                        {/* Current Active Line */}
                        {currentWords.length > 0 && (
                            <div className="flex flex-wrap gap-4">
                                {currentWords.map((pair, index) => (
                                    <div
                                        key={index}
                                        className="flex flex-col items-center justify-center p-4 rounded-xl transition-all duration-300 min-w-[120px] animate-in fade-in zoom-in-95 duration-300 shadow-[0_0_15px_rgba(255,255,255,0.1)]"
                                        style={{ backgroundColor: currentColor, color: '#1e293b' }}
                                    >
                                        {/* English Translation (Big & Bold) */}
                                        <span className="text-2xl font-bold mb-1 text-center">
                                            {pair.translation}
                                        </span>

                                        {/* Original German (Small & Subtle) */}
                                        <span className="text-xs font-mono opacity-70 uppercase tracking-wider">
                                            {pair.original}
                                        </span>
                                    </div>
                                ))}
                            </div>
                        )}

                        <div ref={bottomRef} className="w-full h-px" />
                    </div>
                )}
            </main>

            {/* Footer / Controls */}
            <div className="fixed bottom-0 w-full bg-gradient-to-t from-slate-950 via-slate-950 to-transparent pt-20 pb-8">
                <AudioRecorder onTranscription={handleTranscription} />
            </div>
        </div>
    );
}

export default App;

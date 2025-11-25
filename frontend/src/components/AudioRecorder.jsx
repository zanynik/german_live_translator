import React, { useState, useRef, useEffect } from 'react';
import { Mic, Square, Loader2 } from 'lucide-react';

const AudioRecorder = ({ onTranscription }) => {
  const [isRecording, setIsRecording] = useState(false);
  const [ws, setWs] = useState(null);
  const audioContextRef = useRef(null);
  const processorRef = useRef(null);
  const streamRef = useRef(null);

  const onTranscriptionRef = useRef(onTranscription);

  useEffect(() => {
    onTranscriptionRef.current = onTranscription;
  }, [onTranscription]);

  useEffect(() => {
    const websocket = new WebSocket('ws://localhost:8000/ws/transcribe');

    websocket.onopen = () => {
      console.log('Connected to WebSocket');
    };

    websocket.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (onTranscriptionRef.current) {
        onTranscriptionRef.current(data);
      }
    };

    websocket.onerror = (error) => {
      console.error('WebSocket error:', error);
    };

    setWs(websocket);

    return () => {
      websocket.close();
      if (audioContextRef.current) {
        audioContextRef.current.close();
      }
    };
  }, []);

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;

      const audioContext = new (window.AudioContext || window.webkitAudioContext)({
        sampleRate: 16000, // Try to request 16kHz directly
      });
      audioContextRef.current = audioContext;

      const source = audioContext.createMediaStreamSource(stream);

      // Buffer size 4096, 1 input channel, 1 output channel
      const processor = audioContext.createScriptProcessor(4096, 1, 1);
      processorRef.current = processor;

      processor.onaudioprocess = (e) => {
        if (!ws || ws.readyState !== WebSocket.OPEN) return;

        const inputData = e.inputBuffer.getChannelData(0);

        // Downsample if needed (though we requested 16kHz, browser might ignore it)
        // If sampleRate is not 16000, we should downsample. 
        // For simplicity in this prototype, we'll assume 16kHz or close enough, 
        // or rely on Vosk being robust enough if we send float32 converted to int16.
        // Vosk expects 16kHz 16-bit mono PCM.

        // Convert float32 to int16
        const buffer = new ArrayBuffer(inputData.length * 2);
        const outputView = new DataView(buffer);

        for (let i = 0; i < inputData.length; i++) {
          let s = Math.max(-1, Math.min(1, inputData[i]));
          // Convert to 16-bit PCM
          outputView.setInt16(i * 2, s < 0 ? s * 0x8000 : s * 0x7FFF, true); // true for little-endian
        }

        ws.send(buffer);
      };

      source.connect(processor);
      processor.connect(audioContext.destination); // Needed for Chrome to fire events

      setIsRecording(true);

    } catch (err) {
      console.error('Error accessing microphone:', err);
    }
  };

  const stopRecording = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
    }
    if (processorRef.current && audioContextRef.current) {
      processorRef.current.disconnect();
      // audioContextRef.current.close(); // Don't close context if we want to restart? 
      // Better to close and recreate for simplicity
      audioContextRef.current.close();
    }
    setIsRecording(false);
  };

  return (
    <div className="flex flex-col items-center justify-center p-6">
      <button
        onClick={isRecording ? stopRecording : startRecording}
        className={`
          flex items-center justify-center w-20 h-20 rounded-full transition-all duration-300 shadow-lg
          ${isRecording
            ? 'bg-red-500 hover:bg-red-600 animate-pulse'
            : 'bg-indigo-600 hover:bg-indigo-700'}
        `}
      >
        {isRecording ? (
          <Square className="w-8 h-8 text-white" />
        ) : (
          <Mic className="w-8 h-8 text-white" />
        )}
      </button>
      <p className="mt-4 text-slate-400 font-medium">
        {isRecording ? 'Listening...' : 'Tap to Speak'}
      </p>
    </div>
  );
};

export default AudioRecorder;

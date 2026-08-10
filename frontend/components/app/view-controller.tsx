'use client';

import { useState, useEffect, useRef, useMemo } from 'react';
import { useSessionContext, useVoiceAssistant, useTrackVolume, useSessionMessages, useLocalParticipant } from '@livekit/components-react';
import { AnimatePresence, motion } from 'motion/react';
import { MicOff, Brain, Sparkles, History } from 'lucide-react';
import { AgentControlBar } from '@/components/agents-ui/agent-control-bar';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/shadcn/utils';
import type { AppConfig } from '@/app-config';

// Sanitizer to hide internal tool messages, JSON data, and function calls from user transcript
export function sanitizeTranscriptMessage(raw: string | undefined | null): string | null {
  if (!raw) return null;
  const trimmed = raw.trim();
  if (!trimmed) return null;

  // Hide JSON structures
  if (
    (trimmed.startsWith('{') && trimmed.endsWith('}')) ||
    (trimmed.startsWith('[') && trimmed.endsWith(']'))
  ) {
    return null;
  }

  // Internal keywords that indicate tool calls, parameters, or function payloads
  const internalKeywords = [
    'save_user_memory',
    'lookup_user_memory',
    'save_caller_info',
    'lookup_caller_info',
    'consent_given',
    'tool_call',
    'function_call',
    'tool_calls',
    'parameters',
    'caller details successfully saved',
    'no profile found for this caller',
    'save failed:',
  ];

  const lower = trimmed.toLowerCase();
  for (const kw of internalKeywords) {
    if (lower.includes(kw)) {
      return null;
    }
  }

  return trimmed;
}

// Premium Finance-Themed Logo/Avatar (for READY and ENDED states)
function FinanceAvatar({ pulsing }: { pulsing: boolean }) {
  return (
    <div className="relative size-36 md:size-44 rounded-full flex items-center justify-center bg-slate-900/60 border-2 border-emerald-500/30 shadow-[0_0_40px_rgba(16,185,129,0.2)] mx-auto mb-8 transition-all duration-500">
      {/* Background radial glow */}
      <div className="absolute inset-0 rounded-full bg-gradient-to-tr from-slate-950 via-slate-900 to-[#0c1630]" />
      
      {/* ₹ symbol floating / glowing */}
      <div className="relative z-10 text-[#fbbf24] text-5xl md:text-6xl font-black font-sans select-none drop-shadow-[0_0_20px_rgba(251,191,36,0.45)]">
        ₹
      </div>
      
      {/* Outer pulse borders */}
      <div className={cn(
        "absolute inset-0 rounded-full border border-emerald-500/20",
        pulsing ? "animate-pulse" : ""
      )} />
      <div className="absolute inset-2 rounded-full border border-emerald-500/10" />
    </div>
  );
}

// Red warning icon for microphone access blocked state
function MicBlockedAvatar() {
  return (
    <div className="relative size-36 md:size-44 rounded-full flex items-center justify-center bg-red-950/20 border-2 border-red-500/40 shadow-[0_0_40px_rgba(239,68,68,0.25)] mx-auto mb-8 transition-all duration-500">
      <div className="absolute inset-0 rounded-full bg-gradient-to-tr from-slate-950 via-slate-900 to-[#1c0808]" />
      
      {/* Slashed mic/warning visual */}
      <div className="relative z-10 text-red-500 text-5xl font-black font-sans select-none drop-shadow-[0_0_15px_rgba(239,68,68,0.45)]">
        !
      </div>
      
      {/* Outer pulsing ring */}
      <div className="absolute inset-0 rounded-full border border-red-500/30 animate-ping [animation-duration:3s]" />
      <div className="absolute inset-2 rounded-full border border-red-500/10" />
    </div>
  );
}

// ChatGPT-Style Voice Mode Orb (for ACTIVE call states)
interface VoiceOrbProps {
  volume: number;
  state: 'connecting' | 'listening' | 'speaking';
}

function VoiceOrb({ volume, state }: VoiceOrbProps) {
  return (
    <div className="relative size-44 md:size-52 flex items-center justify-center mx-auto mb-10 select-none">
      
      {/* Outer blurred glow layers using hardware-accelerated motion dynamics */}
      <motion.div 
        animate={{
          scale: 1 + volume * 0.7,
          x: state === 'connecting' ? 0 : [0, -3, 3, -2, 0],
          y: state === 'connecting' ? 0 : [0, 4, -4, 2, 0],
        }}
        transition={{
          x: { repeat: Infinity, duration: 8, ease: "easeInOut" },
          y: { repeat: Infinity, duration: 7, ease: "easeInOut" },
          scale: { type: "spring", stiffness: 300, damping: 20 }
        }}
        style={{
          boxShadow: `0 0 ${50 + volume * 120}px rgba(59, 130, 246, ${0.45 + volume * 0.4})`,
          filter: `blur(${25 + volume * 25}px)`,
        }}
        className="absolute inset-0 rounded-full bg-gradient-to-tr from-blue-600/30 via-cyan-500/20 to-white/40"
      />
      
      <motion.div 
        animate={{
          scale: 1 + volume * 0.5,
          x: state === 'connecting' ? 0 : [0, 2, -2, 3, 0],
          y: state === 'connecting' ? 0 : [0, -3, 3, -1, 0],
        }}
        transition={{
          x: { repeat: Infinity, duration: 9, ease: "easeInOut" },
          y: { repeat: Infinity, duration: 8, ease: "easeInOut" },
          scale: { type: "spring", stiffness: 300, damping: 22 }
        }}
        style={{
          filter: `blur(${16 + volume * 20}px)`,
        }}
        className="absolute inset-3 rounded-full bg-gradient-to-br from-blue-500/40 via-indigo-600/30 to-white/30"
      />

      {/* Main core orb (perfect circle with smooth blue/white gradient) */}
      <motion.div 
        animate={{
          scale: 1 + volume * 0.6,
        }}
        transition={{
          type: "spring",
          stiffness: 300,
          damping: 18
        }}
        style={{
          boxShadow: `0 0 45px rgba(255, 255, 255, 0.25), inset 0 0 25px rgba(255, 255, 255, 0.5)`
        }}
        className={cn(
          "relative z-10 w-full h-full rounded-full bg-gradient-to-tr from-blue-600 via-sky-400 to-white flex items-center justify-center overflow-hidden border border-white/25",
          state === 'connecting' ? "animate-pulse" : ""
        )}
      >
        {/* Internal core lighting for 3D depth reflection */}
        <div className="absolute inset-0 bg-radial-[circle_at_30%_30%] from-white/50 via-transparent to-black/40" />
      </motion.div>

    </div>
  );
}

interface ViewControllerProps {
  appConfig: AppConfig;
}

export function ViewController({ appConfig }: ViewControllerProps) {
  const session = useSessionContext();
  const { isConnected, start, end, connectionState, local: { microphoneTrack } } = session;
  const { state: agentVoiceState, audioTrack: agentAudioTrack, agent } = useVoiceAssistant();
  const { isMicrophoneEnabled } = useLocalParticipant();

  const [callEnded, setCallEnded] = useState(false);
  const [micDenied, setMicDenied] = useState(false);
  const [chatOpen, setChatOpen] = useState(false);
  const wasConnected = useRef(false);
  const scrollContainerRef = useRef<HTMLDivElement>(null);

  const [showSummary, setShowSummary] = useState(false);
  const [showSavedNotification, setShowSavedNotification] = useState(false);
  const lastSavedAtRef = useRef<number | null>(null);

  const [initialUserRecord, setInitialUserRecord] = useState<any>(null);
  const [isLoadingUser, setIsLoadingUser] = useState(true);

  const refreshUserStatus = () => {
    if (typeof window !== 'undefined') {
      const storedId = localStorage.getItem('voice_assistant_user_id');
      if (storedId) {
        fetch(`/api/user-status?userId=${storedId}`)
          .then(res => res.json())
          .then(data => {
            setInitialUserRecord(data);
            setIsLoadingUser(false);
          })
          .catch(err => {
            console.error("Failed to fetch user status:", err);
            setIsLoadingUser(false);
          });
      } else {
        setIsLoadingUser(false);
      }
    }
  };

  useEffect(() => {
    refreshUserStatus();
  }, []);

  const agentMetadata = useMemo(() => {
    if (!agent?.metadata) return null;
    try {
      return JSON.parse(agent.metadata);
    } catch (e) {
      console.warn("Failed to parse agent metadata:", e);
      return null;
    }
  }, [agent?.metadata]);

  const memoryCount = useMemo(() => {
    if (!agentMetadata?.facts) return 0;
    return Object.keys(agentMetadata.facts).length;
  }, [agentMetadata?.facts]);

  useEffect(() => {
    if (agentMetadata?.saved_at) {
      if (lastSavedAtRef.current !== null && agentMetadata.saved_at !== lastSavedAtRef.current) {
        setShowSavedNotification(true);
        const timer = setTimeout(() => {
          setShowSavedNotification(false);
        }, 4000);
        lastSavedAtRef.current = agentMetadata.saved_at;
        return () => clearTimeout(timer);
      } else {
        lastSavedAtRef.current = agentMetadata.saved_at;
      }
    }
  }, [agentMetadata?.saved_at]);

  const [callDuration, setCallDuration] = useState<number>(0);
  const startTimeRef = useRef<number | null>(null);

  // Track Call Duration
  useEffect(() => {
    let intervalId: NodeJS.Timeout;

    if (isConnected) {
      if (startTimeRef.current === null) {
        startTimeRef.current = Date.now();
      }
      intervalId = setInterval(() => {
        if (startTimeRef.current !== null) {
          setCallDuration(Math.floor((Date.now() - startTimeRef.current) / 1000));
        }
      }, 500);
    } else {
      startTimeRef.current = null;
    }

    return () => {
      if (intervalId) clearInterval(intervalId);
    };
  }, [isConnected]);

  const formatDuration = (totalSeconds: number) => {
    const hrs = Math.floor(totalSeconds / 3600);
    const mins = Math.floor((totalSeconds % 3600) / 60);
    const secs = totalSeconds % 60;
    
    if (hrs > 0) {
      return `${hrs.toString().padStart(2, '0')}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    }
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  // Retrieve real-time session messages
  const { messages } = useSessionMessages(session);

  // Track live volumes for participant & agent
  const userVolume = useTrackVolume(microphoneTrack, { fftSize: 256 });
  const agentVolume = useTrackVolume(agentVoiceState === 'speaking' ? agentAudioTrack : undefined, { fftSize: 256 });

  // Map state engine based on LiveKit connection variables
  const isConnecting = connectionState === 'connecting';
  const isAgentConnected = isConnected;

  // Determine substate within connection
  let voiceState: 'ready' | 'connecting' | 'listening' | 'speaking' | 'ended' | 'idle' = 'ready';
  if (micDenied) {
    // handled separately by error overlay
  } else if (callEnded && !isAgentConnected) {
    voiceState = 'ended';
  } else if (isConnecting) {
    voiceState = 'connecting';
  } else if (isAgentConnected) {
    if (agentVoiceState === 'speaking') {
      voiceState = 'speaking';
    } else if (agentVoiceState === 'listening') {
      voiceState = 'listening';
    } else {
      voiceState = 'idle';
    }
  }

  const activeVolume = voiceState === 'speaking' ? agentVolume : (voiceState === 'listening' ? userVolume : 0);

  // Reset transcript toggle on call disconnect
  useEffect(() => {
    if (!isConnected) {
      setChatOpen(false);
    }
  }, [isConnected]);

  // Auto-scroll messages container to the bottom
  useEffect(() => {
    if (scrollContainerRef.current) {
      scrollContainerRef.current.scrollTop = scrollContainerRef.current.scrollHeight;
    }
  }, [messages, chatOpen]);

  useEffect(() => {
    if (isConnected) {
      wasConnected.current = true;
      setCallEnded(false);
    } else if (connectionState === 'disconnected' && wasConnected.current) {
      setCallEnded(true);
      wasConnected.current = false;
    }
  }, [isConnected, connectionState]);

  const handleStartCall = async () => {
    setMicDenied(false);
    setCallEnded(false);
    setCallDuration(0);
    startTimeRef.current = null;
    setShowSavedNotification(false);
    lastSavedAtRef.current = null;
    setShowSummary(false);
    refreshUserStatus();

    if (typeof navigator !== 'undefined' && navigator.permissions) {
      try {
        const permissionStatus = await navigator.permissions.query({ name: 'microphone' as PermissionName });
        if (permissionStatus.state === 'denied') {
          setMicDenied(true);
          return;
        }
      } catch (e) {
        console.warn('Failed to query permission status:', e);
      }
    }

    try {
      // Prompt mic permissions explicitly
      await navigator.mediaDevices.getUserMedia({ audio: true });
      await start();
    } catch (err: any) {
      console.error('Call initialization failed:', err);
      if (
        err.name === 'NotAllowedError' ||
        err.name === 'PermissionDeniedError' ||
        err.message?.includes('Permission denied') ||
        err.message?.includes('Permission dismissed')
      ) {
        setMicDenied(true);
      }
    }
  };

  const handleStartAgain = () => {
    setCallEnded(false);
    setMicDenied(false);
    setCallDuration(0);
    startTimeRef.current = null;
    setShowSavedNotification(false);
    lastSavedAtRef.current = null;
    setShowSummary(false);
    refreshUserStatus();
  };

  return (
    <div className="min-h-screen w-full bg-[#030816] text-white flex flex-col justify-between font-sans overflow-x-hidden relative pb-28">
      
      {/* Minimal Header */}
      <header className="w-full max-w-6xl mx-auto px-6 py-5 flex justify-between items-center z-20 select-none">
        <div className="flex items-center gap-3">
          <div className="flex items-center justify-center bg-emerald-500/10 border border-emerald-500/25 rounded-xl p-2 text-emerald-400 size-10 shadow-inner">
            <span className="text-xl font-black relative">₹</span>
          </div>
          <div>
            <span className="text-base font-black tracking-tight text-white block leading-none">Paisa Mitra</span>
            <span className="text-[10px] text-emerald-400 font-bold uppercase tracking-wider">AI Finance Assistant</span>
          </div>
        </div>
        <span className="text-[10px] bg-slate-900 border border-white/5 text-slate-400 font-bold px-3 py-1 rounded-full uppercase tracking-wider">
          AI FINANCE ASSISTANT
        </span>
      </header>

      {/* Main Responsive Layout Container */}
      <main className="flex-1 w-full max-w-6xl mx-auto px-6 flex flex-col items-center justify-center z-10 relative">
        <div className={cn(
          "w-full transition-all duration-500",
          chatOpen ? "max-w-6xl grid grid-cols-1 lg:grid-cols-2 gap-14 items-center" : "max-w-2xl text-center flex flex-col items-center justify-center"
        )}>
          
          {/* Left Column (Visuals & Status Panel) */}
          <div className={cn("flex flex-col items-center", chatOpen ? "text-center lg:text-left lg:items-start w-full" : "w-full")}>
            
            {/* Visual element: Voice Orb when connected/connecting, otherwise Avatar */}
            {isAgentConnected || isConnecting ? (
              <div className={chatOpen ? "mx-auto lg:mx-0" : "mx-auto"}>
                <VoiceOrb volume={activeVolume} state={voiceState === 'connecting' ? 'connecting' : (voiceState === 'speaking' ? 'speaking' : 'listening')} />
              </div>
            ) : micDenied ? (
              <div className="mx-auto">
                <MicBlockedAvatar />
              </div>
            ) : (
              <div className="mx-auto">
                <FinanceAvatar pulsing={false} />
              </div>
            )}

            {/* Title & Description */}
            <h1 className={cn("text-4xl md:text-5xl font-black tracking-tight text-white mb-2", chatOpen ? "lg:text-5xl" : "")}>
              {micDenied ? "Microphone Access Blocked" : "PAISA MITRA"}
            </h1>
            <p className="text-xs md:text-sm text-emerald-400 font-extrabold uppercase tracking-widest mb-4">
              {micDenied ? "ACCESS DENIED" : "AI FINANCE ASSISTANT"}
            </p>
            <p className={cn("text-slate-350 text-sm md:text-base leading-relaxed max-w-sm mb-8", chatOpen ? "lg:max-w-md" : "mx-auto")}>
              {micDenied 
                ? "Please allow microphone access in your browser settings to talk with PaisaMitra."
                : "Your AI companion for smarter financial decisions."}
            </p>

            {/* Active voice status indicator */}
            <div className="min-h-[75px] flex items-center select-none">
              <AnimatePresence mode="wait">
                {micDenied ? (
                  <motion.p key="status-mic" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="text-sm font-black text-red-500 uppercase tracking-widest">
                    MICROPHONE ACCESS BLOCKED
                  </motion.p>
                ) : voiceState === 'ready' ? (
                  <motion.div 
                    key="status-ready" 
                    initial={{ opacity: 0, y: 5 }} 
                    animate={{ opacity: 1, y: 0 }} 
                    exit={{ opacity: 0, y: 5 }} 
                    className="flex flex-col items-center gap-1.5 text-center"
                  >
                    {initialUserRecord ? (
                      <div className="flex flex-col items-center gap-1.5">
                        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/25 text-[10px] font-black text-emerald-400 tracking-wider uppercase animate-pulse">
                          <Brain className="size-3 text-emerald-400 animate-pulse mr-0.5" />
                          MEMORY ACTIVE
                        </span>
                        <p className="text-sm font-bold text-white">
                          Welcome back{initialUserRecord.name ? `, ${initialUserRecord.name}` : ''}!
                        </p>
                        {initialUserRecord.facts && Object.keys(initialUserRecord.facts).length > 0 && (
                          <p className="text-[10px] text-slate-400 font-medium">
                            Continuing from your previous conversation.
                          </p>
                        )}
                      </div>
                    ) : (
                      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-blue-500/10 border border-blue-500/25 text-[10px] font-black text-blue-400 tracking-wider uppercase">
                        🆕 NEW CONVERSATION
                      </span>
                    )}
                  </motion.div>
                ) : voiceState === 'connecting' ? (
                  <motion.p key="status-conn" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="text-sm font-black text-emerald-400 uppercase tracking-widest flex items-center gap-1.5 animate-pulse">
                    <span className="size-2 rounded-full bg-emerald-400 animate-ping" />
                    CONNECTING...
                  </motion.p>
                ) : (voiceState === 'listening' || voiceState === 'speaking' || voiceState === 'idle') ? (
                  <motion.div 
                    key="status-active"
                    initial={{ opacity: 0, y: 5 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: 5 }}
                    className="flex flex-col items-center lg:items-start gap-2.5 text-center lg:text-left"
                  >
                    {/* Dynamic Voice State Indicator */}
                    {voiceState === 'idle' ? (
                      <p className="text-sm font-black text-slate-400 uppercase tracking-widest">
                        READY
                      </p>
                    ) : (
                      <p className="text-sm font-black text-emerald-400 uppercase tracking-widest flex items-center gap-2">
                        <span className={cn(
                          "size-2.5 rounded-full bg-emerald-500",
                          voiceState === 'speaking' ? "animate-pulse shadow-[0_0_8px_rgba(52,211,153,0.6)]" : "animate-ping"
                        )} />
                        {voiceState === 'speaking' ? "PAISA MITRA IS SPEAKING" : "LISTENING TO YOU"}
                      </p>
                    )}

                    {/* Active call indicator */}
                    <p className="text-xs font-bold text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
                      <span className="size-1.5 rounded-full bg-emerald-500 animate-pulse" />
                      CALL IN PROGRESS
                    </p>
                  </motion.div>
                ) : (
                  <motion.div 
                    key="status-ended" 
                    initial={{ opacity: 0, y: 5 }} 
                    animate={{ opacity: 1, y: 0 }} 
                    exit={{ opacity: 0, y: 5 }} 
                    className="flex flex-col items-center gap-1.5 text-center"
                  >
                    <p className="text-sm font-black text-red-400 uppercase tracking-widest flex items-center gap-2">
                      <span className="size-2.5 rounded-full bg-red-500 shadow-[0_0_8px_rgba(239,68,68,0.5)]" />
                      CALL ENDED
                    </p>
                    <p className="text-xs text-slate-400 font-medium tracking-wide">
                      Call duration: <span className="font-mono text-slate-200 font-bold text-sm ml-0.5">{formatDuration(callDuration)}</span>
                    </p>
                    
                    {/* View Call Summary Button */}
                    <button 
                      onClick={() => setShowSummary(prev => !prev)}
                      className="mt-1 text-[10px] font-bold text-emerald-400 hover:text-emerald-300 uppercase tracking-wider transition-colors cursor-pointer border border-emerald-500/20 hover:border-emerald-500/40 bg-emerald-500/5 px-2.5 py-1 rounded-full flex items-center gap-1"
                    >
                      <History className="size-3 text-emerald-400" />
                      {showSummary ? "Hide Call Summary" : "View Call Summary"}
                    </button>

                    {/* Summary Card */}
                    <AnimatePresence>
                      {showSummary && (
                        <motion.div
                          initial={{ opacity: 0, height: 0, scale: 0.95 }}
                          animate={{ opacity: 1, height: 'auto', scale: 1 }}
                          exit={{ opacity: 0, height: 0, scale: 0.95 }}
                          transition={{ duration: 0.2, ease: "easeOut" }}
                          className="mt-3 w-full max-w-md bg-slate-950/70 border border-white/5 rounded-2xl p-5 text-left shadow-2xl backdrop-blur-md overflow-hidden"
                        >
                          <div className="mb-3.5 border-b border-white/5 pb-2.5 flex justify-between items-center select-none">
                            <h4 className="text-[11px] font-black uppercase tracking-widest text-white flex items-center gap-1.5">
                              <Brain className="size-3.5 text-indigo-400" />
                              CONVERSATION SUMMARY
                            </h4>
                          </div>

                          {/* Memory Visibility Status Badge inside Summary Card */}
                          {initialUserRecord ? (
                            <div className="flex flex-col gap-1 bg-emerald-500/5 border border-emerald-500/10 rounded-xl px-3 py-2.5 mb-3.5">
                              <div className="flex items-center gap-1.5">
                                <Brain className="size-4 text-emerald-400 animate-pulse" />
                                <span className="text-[10px] font-black uppercase tracking-wider text-emerald-400 font-bold">Memory Active</span>
                              </div>
                              <span className="text-[10.5px] text-slate-350 font-medium">
                                Welcome back{initialUserRecord.name ? `, ${initialUserRecord.name}` : ''}!
                              </span>
                            </div>
                          ) : (
                            <div className="flex items-center gap-1.5 bg-blue-500/5 border border-blue-500/10 rounded-xl px-3 py-2 mb-3.5">
                              <span className="text-sm leading-none">🆕</span>
                              <span className="text-[10px] font-black uppercase tracking-wider text-blue-400 font-bold">New Conversation</span>
                            </div>
                          )}

                          <div className="space-y-3 text-[11.5px] leading-relaxed">
                            <p className="text-slate-400 flex justify-between">
                              <span>⏱ Call Duration:</span>
                              <span className="text-white font-bold font-mono">{formatDuration(callDuration)}</span>
                            </p>
                            
                            <p className="text-slate-400 flex justify-between">
                              <span>👤 Caller Status:</span>
                              <span className="text-white font-bold">{initialUserRecord ? "Returning Caller" : "New Caller"}</span>
                            </p>

                            {memoryCount > 0 && (
                              <p className="text-slate-400 flex justify-between">
                                <span>🧠 Memories Saved:</span>
                                <span className="text-emerald-400 font-bold">{memoryCount}</span>
                              </p>
                            )}

                            {agentMetadata?.facts?.topic_discussed && (
                              <p className="text-slate-450 flex flex-col gap-1 pt-1.5 border-t border-white/5">
                                <span className="flex items-center gap-1 font-bold text-slate-400">
                                  💬 Topics Discussed:
                                </span>
                                <span className="text-emerald-350 font-medium pl-2.5 border-l-2 border-emerald-500/30 bg-emerald-500/5 py-1.5 rounded-r">
                                  {agentMetadata.facts.topic_discussed}
                                </span>
                              </p>
                            )}
                            
                            {agentMetadata?.facts && Object.keys(agentMetadata.facts).filter(k => k !== 'topic_discussed').length > 0 && (
                              <div className="pt-2 border-t border-white/5 mt-2">
                                <p className="text-slate-400 mb-1.5 flex items-center gap-1 font-bold">
                                  <Sparkles className="size-3 text-indigo-400 animate-pulse" />
                                  Saved Details:
                                </p>
                                <ul className="list-disc list-inside pl-1.5 space-y-1 text-slate-350">
                                  {Object.entries(agentMetadata.facts)
                                    .filter(([k]) => k !== 'topic_discussed')
                                    .map(([k, v]) => (
                                      <li key={k}>
                                        <span className="font-bold text-slate-400 uppercase text-[9px] mr-1">{k.replace(/_/g, ' ')}:</span>
                                        <span>{String(v)}</span>
                                      </li>
                                    ))
                                  }
                                </ul>
                              </div>
                            )}
                          </div>
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>

            {/* Action buttons (when NOT in call view) */}
            {!isConnected && !isConnecting && (
              <div className="mt-4 select-none">
                {micDenied ? (
                  <Button onClick={handleStartCall} className="py-6 px-10 rounded-full bg-emerald-500 text-slate-950 font-sans text-sm font-black tracking-wider uppercase hover:bg-emerald-400 cursor-pointer shadow-md transition-transform hover:scale-[1.02]">
                    Try Again
                  </Button>
                ) : voiceState === 'ready' ? (
                  <Button onClick={handleStartCall} className="py-7 px-12 rounded-full bg-emerald-500 text-slate-950 font-sans text-sm font-black tracking-wider uppercase hover:bg-emerald-400 shadow-[0_4px_25px_rgba(16,185,129,0.4)] transition-transform hover:scale-[1.02] cursor-pointer">
                    ▶ START CONVERSATION
                  </Button>
                ) : (
                  <Button onClick={handleStartAgain} className="py-6 px-10 rounded-full bg-slate-800 text-white font-sans text-sm font-black tracking-wider uppercase hover:bg-slate-700 cursor-pointer transition-transform hover:scale-[1.02] shadow-lg">
                    ▶ START NEW CONVERSATION
                  </Button>
                )}
              </div>
            )}

          </div>

          {/* Right Column: Live Transcript Card */}
          <AnimatePresence>
            {chatOpen && (
              <motion.div
                key="transcript-column"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: 20 }}
                className="w-full bg-slate-900/40 border border-white/5 rounded-3xl p-6 shadow-2xl backdrop-blur-md flex flex-col h-[320px] md:h-[400px] lg:h-[480px]"
              >
                <div className="flex justify-between items-center border-b border-white/5 pb-2.5 mb-3 select-none">
                  <div className="flex items-center gap-3">
                    <span className="text-[10px] font-black uppercase tracking-widest text-emerald-400">Live Transcript</span>
                    {callDuration > 0 && (
                      <span className="text-[10px] font-mono font-bold text-slate-300 bg-slate-900 border border-white/5 px-2 py-0.5 rounded flex items-center gap-1 select-none">
                        ⏱ {formatDuration(callDuration)}
                      </span>
                    )}
                  </div>
                  <button 
                    onClick={() => setChatOpen(false)}
                    className="text-[9px] font-bold text-slate-500 hover:text-white uppercase tracking-wider transition-colors cursor-pointer"
                  >
                    Hide
                  </button>
                </div>
                
                <div 
                  ref={scrollContainerRef}
                  className="flex-1 overflow-y-auto pr-2 flex flex-col gap-4 text-left [scrollbar-width:thin] mt-2"
                >
                  {messages.length === 0 ? (
                    initialUserRecord ? (
                      <div className="my-auto flex flex-col items-center justify-center p-6 text-center select-none">
                        <div className="text-3xl mb-3 animate-bounce">👋</div>
                        <h3 className="text-sm font-bold text-white mb-1">
                          Welcome back{initialUserRecord.name ? `, ${initialUserRecord.name}` : ''}!
                        </h3>
                        <p className="text-xs text-slate-400 max-w-[240px] leading-relaxed mb-2">
                          Let's continue from where we left off.
                        </p>
                        {initialUserRecord.facts && Object.keys(initialUserRecord.facts).length > 0 && (
                          <span className="text-[10px] text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-3 py-1 rounded-full font-bold uppercase tracking-wider">
                            Continuing from your previous conversation
                          </span>
                        )}
                      </div>
                    ) : (
                      <p className="text-[10px] text-slate-500 font-medium text-center my-auto italic">
                        No messages yet. Speak to start.
                      </p>
                    )
                  ) : (
                    messages
                      .map((msg) => {
                        const cleanText = sanitizeTranscriptMessage(msg.message);
                        if (!cleanText) return null;
                        const isUser = msg.from?.isLocal === true;
                        return (
                          <div 
                            key={msg.id}
                            className={cn(
                              "flex flex-col max-w-[85%] rounded-2xl px-4 py-2.5 text-xs md:text-sm leading-relaxed shadow-sm",
                              isUser 
                                ? "bg-emerald-500/10 border border-emerald-500/15 text-emerald-300 self-end rounded-tr-none" 
                                : "bg-white/5 border border-white/5 text-slate-200 self-start rounded-tl-none"
                            )}
                          >
                            <span className="text-[9px] md:text-[10px] text-slate-500 font-bold uppercase tracking-wider mb-1">
                              {isUser ? "You" : "Paisa Mitra"}
                            </span>
                            <span className="whitespace-pre-wrap">{cleanText}</span>
                          </div>
                        );
                      })
                      .filter(Boolean)
                  )}
                </div>
              </motion.div>
            )}
          </AnimatePresence>

        </div>
      </main>

      {/* Memory Saved Notification */}
      <AnimatePresence>
        {showSavedNotification && (
          <motion.div
            initial={{ opacity: 0, y: -20, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -20, scale: 0.95 }}
            transition={{ duration: 0.2 }}
            className="fixed top-6 left-1/2 -translate-x-1/2 z-50 bg-emerald-950/90 border border-emerald-500/40 backdrop-blur-md px-5 py-2.5 rounded-full flex items-center gap-2 shadow-[0_10px_30px_rgba(16,185,129,0.3)] select-none pointer-events-none"
          >
            <span className="text-emerald-400 text-xs font-black">✓</span>
            <span className="text-[11px] text-emerald-200 font-bold uppercase tracking-wider">
              Memory saved with your permission
            </span>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Mic Muted Popup Banner */}
      <AnimatePresence>
        {isAgentConnected && !isMicrophoneEnabled && (
          <motion.div
            initial={{ opacity: 0, y: -20, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -20, scale: 0.95 }}
            transition={{ duration: 0.2 }}
            className="fixed top-24 left-1/2 -translate-x-1/2 z-50 bg-red-950/95 border border-red-500/40 backdrop-blur-md px-6 py-3.5 rounded-full flex items-center gap-3.5 shadow-[0_10px_45px_rgba(239,68,68,0.35)] select-none pointer-events-none min-w-[280px] justify-center"
          >
            <span className="relative flex h-2.5 w-2.5">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-red-500"></span>
            </span>
            <MicOff className="size-5 text-red-500 animate-pulse" />
            <span className="text-xs md:text-sm text-red-100 font-extrabold uppercase tracking-widest">
              Microphone is Muted
            </span>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Floating Active Voice Call Control Bar positioned at the bottom */}
      {isAgentConnected && (
        <div className="fixed bottom-8 left-1/2 -translate-x-1/2 z-50 w-full max-w-xl px-4 flex justify-center">
          <AgentControlBar
            variant="livekit"
            isConnected={isConnected}
            onDisconnect={end}
            isChatOpen={chatOpen}
            onIsChatOpenChange={setChatOpen}
            controls={{
              microphone: true,
              camera: false,
              screenShare: false,
              chat: true,
              leave: true,
            }}
          />
        </div>
      )}
      
    </div>
  );
}
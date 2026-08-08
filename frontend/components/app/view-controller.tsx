'use client';

import { useState, useEffect, useRef } from 'react';
import { useSessionContext, useVoiceAssistant, useTrackVolume, useSessionMessages } from '@livekit/components-react';
import { AnimatePresence, motion } from 'motion/react';
import { AgentControlBar } from '@/components/agents-ui/agent-control-bar';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/shadcn/utils';
import type { AppConfig } from '@/app-config';

// Premium Finance-Themed Logo/Avatar (for READY and ENDED states)
function FinanceAvatar({ pulsing }: { pulsing: boolean }) {
  return (
    <div className="relative size-28 md:size-32 rounded-full flex items-center justify-center bg-slate-900/60 border-2 border-emerald-500/30 shadow-[0_0_30px_rgba(16,185,129,0.15)] mx-auto mb-6 transition-all duration-500">
      {/* Background radial glow */}
      <div className="absolute inset-0 rounded-full bg-gradient-to-tr from-slate-950 via-slate-900 to-[#0c1630]" />
      
      {/* ₹ symbol floating / glowing */}
      <div className="relative z-10 text-[#fbbf24] text-4xl font-black font-sans select-none drop-shadow-[0_0_15px_rgba(251,191,36,0.4)]">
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
    <div className="relative size-28 md:size-32 rounded-full flex items-center justify-center bg-red-950/20 border-2 border-red-500/40 shadow-[0_0_30px_rgba(239,68,68,0.2)] mx-auto mb-6 transition-all duration-500">
      <div className="absolute inset-0 rounded-full bg-gradient-to-tr from-slate-950 via-slate-900 to-[#1c0808]" />
      
      {/* Slashed mic/warning visual */}
      <div className="relative z-10 text-red-500 text-3xl font-black font-sans select-none drop-shadow-[0_0_10px_rgba(239,68,68,0.4)]">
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
    <div className="relative size-36 md:size-44 flex items-center justify-center mx-auto mb-8 select-none">
      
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
          boxShadow: `0 0 ${40 + volume * 100}px rgba(59, 130, 246, ${0.45 + volume * 0.4})`,
          filter: `blur(${20 + volume * 20}px)`,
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
          filter: `blur(${12 + volume * 15}px)`,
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
          boxShadow: `0 0 35px rgba(255, 255, 255, 0.2), inset 0 0 20px rgba(255, 255, 255, 0.5)`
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
  const { state: agentVoiceState, audioTrack: agentAudioTrack } = useVoiceAssistant();

  const [callEnded, setCallEnded] = useState(false);
  const [micDenied, setMicDenied] = useState(false);
  const [chatOpen, setChatOpen] = useState(false);
  const wasConnected = useRef(false);
  const scrollContainerRef = useRef<HTMLDivElement>(null);

  // Retrieve real-time session messages
  const { messages } = useSessionMessages(session);

  // Track live volumes for participant & agent
  const userVolume = useTrackVolume(microphoneTrack, { fftSize: 256 });
  const agentVolume = useTrackVolume(agentVoiceState === 'speaking' ? agentAudioTrack : undefined, { fftSize: 256 });

  // Map state engine based on LiveKit connection variables
  const isConnecting = connectionState === 'connecting';
  const isAgentConnected = isConnected;

  // Determine substate within connection
  let voiceState: 'ready' | 'connecting' | 'listening' | 'speaking' | 'ended' = 'ready';
  if (micDenied) {
    // handled separately by error overlay
  } else if (callEnded && !isAgentConnected) {
    voiceState = 'ended';
  } else if (isConnecting) {
    voiceState = 'connecting';
  } else if (isAgentConnected) {
    voiceState = agentVoiceState === 'speaking' ? 'speaking' : 'listening';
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
  }, [messages.length, chatOpen]);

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
          chatOpen ? "max-w-5xl grid grid-cols-1 lg:grid-cols-2 gap-10 items-center" : "max-w-md text-center flex flex-col items-center justify-center"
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
            <h1 className={cn("text-3xl font-black tracking-tight text-white mb-1", chatOpen ? "lg:text-4xl" : "")}>
              {micDenied ? "Microphone Access Blocked" : "PAISA MITRA"}
            </h1>
            <p className="text-[11px] text-emerald-400 font-bold uppercase tracking-widest mb-3">
              {micDenied ? "ACCESS DENIED" : "AI FINANCE ASSISTANT"}
            </p>
            <p className={cn("text-slate-400 text-xs leading-relaxed max-w-xs mb-8", chatOpen ? "lg:max-w-sm" : "mx-auto")}>
              {micDenied 
                ? "Please allow microphone access in your browser settings to talk with PaisaMitra."
                : "Your AI companion for smarter financial decisions."}
            </p>

            {/* Active voice status indicator */}
            <div className="min-h-[60px] flex items-center select-none">
              <AnimatePresence mode="wait">
                {micDenied ? (
                  <motion.p key="status-mic" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="text-xs font-black text-red-500 uppercase tracking-widest">
                    MICROPHONE ACCESS BLOCKED
                  </motion.p>
                ) : voiceState === 'ready' ? (
                  <motion.p key="status-ready" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="text-xs font-black text-slate-400 uppercase tracking-widest">
                    READY
                  </motion.p>
                ) : voiceState === 'connecting' ? (
                  <motion.p key="status-conn" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="text-xs font-black text-emerald-400 uppercase tracking-widest flex items-center gap-1.5 animate-pulse">
                    <span className="size-2 rounded-full bg-emerald-400 animate-ping" />
                    ● CONNECTING...
                  </motion.p>
                ) : voiceState === 'listening' ? (
                  <motion.p key="status-list" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="text-xs font-black text-emerald-400 uppercase tracking-widest flex items-center gap-1.5">
                    <span className="size-2 rounded-full bg-emerald-400 animate-ping" />
                    ● LISTENING TO YOU
                  </motion.p>
                ) : voiceState === 'speaking' ? (
                  <motion.p key="status-speak" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="text-xs font-black text-emerald-400 uppercase tracking-widest flex items-center gap-1.5">
                    <span className="size-2 rounded-full bg-emerald-400 animate-pulse" />
                    ● PAISA MITRA IS SPEAKING
                  </motion.p>
                ) : (
                  <motion.p key="status-ended" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="text-xs font-black text-slate-400 uppercase tracking-widest">
                    ● CALL ENDED
                  </motion.p>
                )}
              </AnimatePresence>
            </div>

            {/* Action buttons (when NOT in call view) */}
            {!isConnected && !isConnecting && (
              <div className="mt-4 select-none">
                {micDenied ? (
                  <Button onClick={handleStartCall} className="py-5 px-8 rounded-full bg-emerald-500 text-slate-950 font-sans text-xs font-black tracking-wider uppercase hover:bg-emerald-400 cursor-pointer shadow-md">
                    Try Again
                  </Button>
                ) : voiceState === 'ready' ? (
                  <Button onClick={handleStartCall} className="py-6 px-10 rounded-full bg-emerald-500 text-slate-950 font-sans text-xs font-black tracking-wider uppercase hover:bg-emerald-400 shadow-[0_4px_25px_rgba(16,185,129,0.3)] transition-transform hover:scale-[1.02] cursor-pointer">
                    ▶ START CONVERSATION
                  </Button>
                ) : (
                  <Button onClick={handleStartAgain} className="py-5 px-8 rounded-full bg-slate-800 text-white font-sans text-xs font-black tracking-wider uppercase hover:bg-slate-700 cursor-pointer">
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
                className="w-full bg-slate-900/40 border border-white/5 rounded-3xl p-5 shadow-2xl backdrop-blur-md flex flex-col h-[380px] lg:h-[420px]"
              >
                <div className="flex justify-between items-center border-b border-white/5 pb-2.5 mb-3 select-none">
                  <span className="text-[10px] font-black uppercase tracking-widest text-emerald-400">Live Transcript</span>
                  <button 
                    onClick={() => setChatOpen(false)}
                    className="text-[9px] font-bold text-slate-500 hover:text-white uppercase tracking-wider transition-colors cursor-pointer"
                  >
                    Hide
                  </button>
                </div>
                
                <div 
                  ref={scrollContainerRef}
                  className="flex-1 overflow-y-auto pr-1.5 flex flex-col gap-3 text-left [scrollbar-width:thin]"
                >
                  {messages.length === 0 ? (
                    <p className="text-[10px] text-slate-500 font-medium text-center my-auto italic">
                      No messages yet. Speak to start.
                    </p>
                  ) : (
                    messages.map((msg) => {
                      const isUser = msg.from?.isLocal === true;
                      return (
                        <div 
                          key={msg.id}
                          className={cn(
                            "flex flex-col max-w-[85%] rounded-2xl px-3.5 py-2 text-[11px] leading-relaxed shadow-sm",
                            isUser 
                              ? "bg-emerald-500/10 border border-emerald-500/15 text-emerald-300 self-end rounded-tr-none" 
                              : "bg-white/5 border border-white/5 text-slate-200 self-start rounded-tl-none"
                          )}
                        >
                          <span className="text-[8px] text-slate-500 font-bold uppercase tracking-wider mb-0.5">
                            {isUser ? "You" : "Paisa Mitra"}
                          </span>
                          <span className="whitespace-pre-wrap">{msg.message}</span>
                        </div>
                      );
                    })
                  )}
                </div>
              </motion.div>
            )}
          </AnimatePresence>

        </div>
      </main>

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

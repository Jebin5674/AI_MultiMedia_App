import React, { useState, useRef } from 'react';
import axios from 'axios';
import ReactPlayer from 'react-player';
import { Upload, MessageSquare, Play, Send, FileText, CheckCircle } from 'lucide-react';

const API_BASE = "http://localhost:8000/api";

function App() {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [videoUrl, setVideoUrl] = useState(null);
  const [isProcessed, setIsProcessed] = useState(false);
  const [summary, setSummary] = useState("");
  const [topics, setTopics] = useState("");
  const [fileName, setFileName] = useState(""); 
  const playerRef = useRef(null);

  // 1. Handle File Upload
  const handleUpload = async () => {
    if (!file) return;
    setLoading(true);
    setIsProcessed(false); 
    setFileName(file.name);
    
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await axios.post(`${API_BASE}/upload`, formData);
      
      // Only create local URL for multimedia files (Video/Audio)
      const isMultimedia = file.type.startsWith('video/') || file.type.startsWith('audio/');
      if (isMultimedia) {
        setVideoUrl(URL.createObjectURL(file));
      } else {
        setVideoUrl(null); 
      }

      setIsProcessed(true);
      alert("Success! File indexed.");
    } catch (error) {
      console.error(error);
      alert("Upload failed. Make sure the Python Backend is running.");
    }
    setLoading(false);
  };

  // 2. Handle Chatbot Logic
  const handleChat = async () => {
    if (!input) return;
    const userMsg = { role: 'user', text: input };
    setMessages(prev => [...prev, userMsg]);
    const currentInput = input;
    setInput("");

    try {
      const res = await axios.post(`${API_BASE}/chat`, { question: currentInput });
      const aiMsg = { role: 'ai', text: res.data.answer };
      setMessages(prev => [...prev, aiMsg]);
    } catch (error) {
      setMessages(prev => [...prev, { role: 'ai', text: "Error: Could not reach the backend." }]);
    }
  };

  const fetchSummary = async () => {
    try {
        const res = await axios.post(`${API_BASE}/summarize?file_name=${fileName}`);
        setSummary(res.data.summary);
        setTopics(""); 
    } catch (e) { alert("Error fetching summary"); }
  };

  const fetchTopics = async () => {
      try {
          const res = await axios.post(`${API_BASE}/extract-topics?file_name=${fileName}`);
          setTopics(res.data.topics);
          setSummary(""); 
      } catch (e) { alert("Error fetching topics"); }
  };

  const jumpToTime = (text) => {
    const timeMatch = text.match(/\[(\d{1,2}):(\d{2})\]/);
    if (timeMatch && playerRef.current) {
      const minutes = parseInt(timeMatch[1]);
      const seconds = parseInt(timeMatch[2]);
      const totalSeconds = (minutes * 60) + seconds;
      playerRef.current.seekTo(totalSeconds, 'seconds');
    }
  };

  return (
    <div className="min-h-screen bg-[#0f172a] text-slate-100 p-4 md:p-8 font-sans">
      <div className="max-w-6xl mx-auto grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        {/* Left Section: File Management & Player */}
        <div className="lg:col-span-2 space-y-6">
          <header>
            <h1 className="text-3xl font-extrabold text-blue-400">Multimedia AI Engine</h1>
            <p className="text-slate-400 text-sm">Upload Video, Audio or PDF to start chatting.</p>
          </header>

          <div className="bg-slate-800 p-6 rounded-2xl border border-slate-700 shadow-xl">
            <div className="flex flex-col gap-4">
              <input 
                type="file" 
                onChange={(e) => {
                    setFile(e.target.files[0]);
                    setIsProcessed(false);
                    setVideoUrl(null);
                    setSummary("");
                    setTopics("");
                }} 
                className="block w-full text-sm text-slate-400 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-slate-700 file:text-blue-400 hover:file:bg-slate-600 cursor-pointer"
              />
              
              <div className="flex flex-wrap gap-3 mt-2">
                <button onClick={handleUpload} disabled={loading || !file} className="bg-blue-600 hover:bg-blue-500 disabled:bg-slate-700 px-6 py-2 rounded-full font-bold flex items-center gap-2">
                  {loading ? "..." : <Upload size={18} />} {loading ? "Processing" : "Process File"}
                </button>

                {isProcessed && (
                  <>
                    <button onClick={fetchSummary} className="bg-slate-700 hover:bg-slate-600 px-4 py-2 rounded-full text-sm font-medium border border-slate-600 flex items-center gap-2">
                      <FileText size={16} className="text-blue-400"/> Summarize
                    </button>
                    <button onClick={fetchTopics} className="bg-slate-700 hover:bg-slate-600 px-4 py-2 rounded-full text-sm font-medium border border-slate-600 flex items-center gap-2">
                      <Play size={16} className="text-blue-400"/> Topics
                    </button>
                  </>
                )}
              </div>
            </div>
            {isProcessed && <div className="mt-4 flex items-center gap-2 text-green-400 text-sm font-medium"><CheckCircle size={16}/> File Ready</div>}
          </div>

          {/* Multimedia Player Logic */}
          {videoUrl && file && !file.name.toLowerCase().endsWith('.pdf') && (
            <div className={`rounded-2xl overflow-hidden shadow-2xl border border-slate-700 bg-black ${file.type?.startsWith('audio/') ? 'h-24' : 'aspect-video'}`}>
              <ReactPlayer ref={playerRef} url={videoUrl} controls width="100%" height="100%" />
            </div>
          )}

          {/* Results Area */}
          {(summary || topics) && (
            <div className="bg-slate-800/50 p-6 rounded-2xl border border-blue-500/30 mt-6 shadow-lg">
              <h3 className="text-blue-400 font-bold mb-3 flex items-center gap-2">
                  {summary ? <FileText size={18}/> : <Play size={18}/>} 
                  {summary ? "Summary" : "Topics & Timestamps"}
              </h3>
              <div className="text-slate-200 text-sm whitespace-pre-line leading-relaxed">
                  {summary || topics}
              </div>
            </div>
          )}
        </div>

        {/* Right Section: Chatbot */}
        <div className="bg-slate-800 rounded-2xl border border-slate-700 flex flex-col h-[600px] lg:h-[80vh] shadow-xl">
          <div className="p-4 border-b border-slate-700 font-bold flex items-center gap-2">
            <MessageSquare size={18} className="text-blue-400"/> Assistant
          </div>

          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {messages.map((m, i) => (
              <div key={i} className={`flex flex-col ${m.role === 'user' ? 'items-end' : 'items-start'}`}>
                <div className={`max-w-[85%] p-3 rounded-2xl text-sm ${m.role === 'user' ? 'bg-blue-600 text-white rounded-tr-none' : 'bg-slate-700 text-slate-200 rounded-tl-none border border-slate-600'}`}>
                  {m.text}
                </div>
                {m.role === 'ai' && m.text.includes(':') && (
                  <button onClick={() => jumpToTime(m.text)} className="mt-1 text-xs text-blue-400 flex items-center gap-1 ml-1 hover:underline">
                    <Play size={10} fill="currentColor"/> Sync Player
                  </button>
                )}
              </div>
            ))}
          </div>

          <div className="p-4 border-t border-slate-700">
            <div className="relative flex items-center">
              <input value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && handleChat()} placeholder="Ask something..." className="w-full bg-slate-900 border border-slate-700 rounded-xl py-3 px-4 text-sm focus:outline-none focus:border-blue-500 pr-12" />
              <button onClick={handleChat} className="absolute right-2 p-2 text-blue-400"><Send size={20} /></button>
            </div>
          </div>
        </div>

      </div>
    </div>
  );
}

export default App;
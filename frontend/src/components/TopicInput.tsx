import { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import {
  Upload, X, FileText, Zap, Search, TrendingUp,
  DollarSign, Globe, Building2, Microscope, BarChart3, ChevronRight
} from 'lucide-react';
import { cn, getPersonalityColor, getPersonalityIcon } from '@/lib/utils';
import { documentsApi } from '@/utils/api';
import type { AgentPersonality, Document } from '@/types';

interface TopicInputProps {
  personalities: AgentPersonality[];
  onStart: (data: {
    topic: string;
    agentCount: number;
    selectedPersonalities: string[];
    documentIds: string[];
    useProductionModel: boolean;
  }) => void;
  isLoading: boolean;
}

const RESEARCH_CATEGORIES = [
  {
    label: 'Investment & Finance',
    icon: DollarSign,
    color: 'text-emerald-400',
    questions: [
      'Should I invest in Bitcoin and crypto in 2026?',
      'Is the US stock market overvalued right now?',
      'Gold vs S&P 500 — which is the better hedge in 2026?',
    ],
  },
  {
    label: 'Technology & AI',
    icon: Microscope,
    color: 'text-blue-400',
    questions: [
      'Will AI replace software developers by 2030?',
      'Is quantum computing a real near-term threat to cybersecurity?',
      'Should companies adopt AI agents for enterprise workflows now?',
    ],
  },
  {
    label: 'Business Strategy',
    icon: Building2,
    color: 'text-purple-400',
    questions: [
      'Should startups raise VC funding or stay bootstrapped in 2026?',
      'Is remote-first still the right strategy for tech companies?',
      'What markets offer the best e-commerce growth opportunity in 2026?',
    ],
  },
  {
    label: 'Global & Macro',
    icon: Globe,
    color: 'text-cyan-400',
    questions: [
      'What is the biggest economic risk to the global economy in 2026?',
      'Will the US dollar remain the world\'s reserve currency long-term?',
      'How will deglobalization reshape supply chains in the next decade?',
    ],
  },
  {
    label: 'Markets & Trends',
    icon: TrendingUp,
    color: 'text-orange-400',
    questions: [
      'Is commercial real estate heading for a major correction?',
      'Which emerging markets are the most compelling for 2026?',
      'Is the electric vehicle transition ahead of or behind schedule?',
    ],
  },
  {
    label: 'Data & Research',
    icon: BarChart3,
    color: 'text-pink-400',
    questions: [
      'What does the research say about four-day work weeks?',
      'Is intermittent fasting backed by strong scientific evidence?',
      'What are the actual data-driven effects of social media on mental health?',
    ],
  },
];

export function TopicInput({ personalities, onStart, isLoading }: TopicInputProps) {
  const [topic, setTopic] = useState('');
  const [agentCount, setAgentCount] = useState(5);
  const [selectedPersonalities, setSelectedPersonalities] = useState<string[]>([]);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [uploadingFile, setUploadingFile] = useState(false);
  const [useProductionModel, setUseProductionModel] = useState(false);
  const [activeCategory, setActiveCategory] = useState(0);
  const [showAdvanced, setShowAdvanced] = useState(false);

  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    for (const file of acceptedFiles) {
      if (!file.name.toLowerCase().endsWith('.pdf')) continue;
      setUploadingFile(true);
      try {
        const result = await documentsApi.upload(file) as { document_id: string; filename: string; chunk_count: number };
        setDocuments((prev) => [
          ...prev,
          {
            document_id: result.document_id,
            filename: result.filename,
            chunk_count: result.chunk_count,
            status: 'ready',
          },
        ]);
      } catch (error) {
        console.error('Upload failed:', error);
      } finally {
        setUploadingFile(false);
      }
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'] },
    maxFiles: 5,
  });

  const removeDocument = (docId: string) => {
    setDocuments((prev) => prev.filter((d) => d.document_id !== docId));
    documentsApi.delete(docId).catch(console.error);
  };

  const togglePersonality = (id: string) => {
    setSelectedPersonalities((prev) => {
      if (prev.includes(id)) return prev.filter((p) => p !== id);
      if (prev.length >= agentCount) return [...prev.slice(1), id];
      return [...prev, id];
    });
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!topic.trim()) return;
    onStart({
      topic: topic.trim(),
      agentCount,
      selectedPersonalities,
      documentIds: documents.map((d) => d.document_id),
      useProductionModel,
    });
  };

  return (
    <form onSubmit={handleSubmit} className="max-w-4xl mx-auto px-4 pb-12 space-y-8">

      {/* Main Search Box */}
      <div className="relative">
        <div className="relative flex items-start gap-3 bg-gray-900 border border-gray-700 rounded-2xl p-4 focus-within:border-blue-500 transition-colors shadow-xl shadow-black/20">
          <Search size={20} className="text-blue-400 mt-1 shrink-0" />
          <textarea
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="Ask a complex research question — e.g. 'Should I invest in Bitcoin in 2026?' or 'What are the real risks of AI in healthcare?'"
            className="flex-1 bg-transparent text-white placeholder-gray-500 focus:outline-none resize-none text-base leading-relaxed"
            rows={3}
          />
        </div>
        <p className="text-xs text-gray-500 mt-2 ml-1">
          {agentCount} expert AI researchers will investigate this from different angles with live web data
        </p>
      </div>

      {/* Suggested Questions */}
      <div>
        <p className="text-xs text-gray-500 uppercase tracking-wider mb-3 font-medium">Example Research Questions</p>

        {/* Category tabs */}
        <div className="flex flex-wrap gap-2 mb-4">
          {RESEARCH_CATEGORIES.map((cat, idx) => {
            const Icon = cat.icon;
            return (
              <button
                key={cat.label}
                type="button"
                onClick={() => setActiveCategory(idx)}
                className={cn(
                  'flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium transition-all',
                  activeCategory === idx
                    ? 'bg-gray-700 text-white'
                    : 'bg-gray-800/60 text-gray-400 hover:text-gray-300 hover:bg-gray-800'
                )}
              >
                <Icon size={12} className={activeCategory === idx ? cat.color : ''} />
                {cat.label}
              </button>
            );
          })}
        </div>

        {/* Questions for active category */}
        <div className="grid grid-cols-1 gap-2">
          {RESEARCH_CATEGORIES[activeCategory].questions.map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => setTopic(q)}
              className="flex items-center justify-between group text-left px-4 py-3 bg-gray-800/50 border border-gray-700/50 rounded-xl hover:border-blue-500/40 hover:bg-gray-800 transition-all"
            >
              <span className="text-sm text-gray-300 group-hover:text-white transition-colors">{q}</span>
              <ChevronRight size={14} className="text-gray-600 group-hover:text-blue-400 shrink-0 ml-3 transition-colors" />
            </button>
          ))}
        </div>
      </div>

      {/* Expert Panel Config */}
      <div className="bg-gray-900 border border-gray-800 rounded-2xl p-5 space-y-5">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm font-semibold text-white">Expert Research Panel</p>
            <p className="text-xs text-gray-500 mt-0.5">Choose how many AI experts analyze your question</p>
          </div>
          <div className="bg-blue-500/10 border border-blue-500/20 rounded-lg px-3 py-1.5 text-center">
            <span className="text-2xl font-bold text-blue-400">{agentCount}</span>
            <p className="text-xs text-gray-500">experts</p>
          </div>
        </div>

        <div>
          <input
            type="range"
            min={3}
            max={7}
            value={agentCount}
            onChange={(e) => setAgentCount(Number(e.target.value))}
            className="w-full h-2 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-blue-500"
          />
          <div className="flex justify-between text-xs text-gray-600 mt-1">
            <span>3 — Fast</span>
            <span>5 — Balanced</span>
            <span>7 — Comprehensive</span>
          </div>
        </div>

        {/* Expert/Personality Selection */}
        <div>
          <p className="text-xs text-gray-500 mb-3">
            Select specific expert roles <span className="text-gray-600">(optional — auto-assigned if blank)</span>
          </p>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
            {personalities.map((p) => (
              <button
                key={p.id}
                type="button"
                onClick={() => togglePersonality(p.id)}
                className={cn(
                  'p-3 rounded-xl border text-left transition-all',
                  selectedPersonalities.includes(p.id)
                    ? 'border-2 shadow-sm'
                    : 'border-gray-700 hover:border-gray-600 hover:bg-gray-800/50'
                )}
                style={{
                  borderColor: selectedPersonalities.includes(p.id)
                    ? getPersonalityColor(p.id)
                    : undefined,
                  backgroundColor: selectedPersonalities.includes(p.id)
                    ? `${getPersonalityColor(p.id)}15`
                    : undefined,
                }}
              >
                <span className="text-lg">{getPersonalityIcon(p.id)}</span>
                <div className="text-xs font-semibold text-white mt-1.5 leading-tight">{p.name}</div>
                <div className="text-xs text-gray-500 line-clamp-1 mt-0.5">{p.description}</div>
              </button>
            ))}
          </div>
          {selectedPersonalities.length > 0 && (
            <button
              type="button"
              onClick={() => setSelectedPersonalities([])}
              className="mt-2 text-xs text-gray-500 hover:text-gray-400 underline"
            >
              Clear selection
            </button>
          )}
        </div>
      </div>

      {/* Advanced Options (collapsible) */}
      <div>
        <button
          type="button"
          onClick={() => setShowAdvanced(!showAdvanced)}
          className="flex items-center gap-2 text-sm text-gray-500 hover:text-gray-300 transition-colors"
        >
          <ChevronRight
            size={14}
            className={cn('transition-transform', showAdvanced && 'rotate-90')}
          />
          Advanced Options
        </button>

        {showAdvanced && (
          <div className="mt-4 space-y-4 pl-5 border-l border-gray-800">
            {/* Document Upload */}
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                <FileText size={14} className="inline mr-2 text-gray-400" />
                Upload Context Documents
                <span className="text-xs text-gray-500 font-normal ml-2">(optional — agents will search these PDFs)</span>
              </label>
              <div
                {...getRootProps()}
                className={cn(
                  'border-2 border-dashed rounded-xl p-5 text-center cursor-pointer transition-colors',
                  isDragActive
                    ? 'border-blue-500 bg-blue-500/10'
                    : 'border-gray-700 hover:border-gray-600 hover:bg-gray-800/30'
                )}
              >
                <input {...getInputProps()} />
                <Upload size={20} className="mx-auto text-gray-500 mb-2" />
                <p className="text-sm text-gray-400">
                  {isDragActive ? 'Drop PDFs here...' : 'Drag & drop PDFs, or click to browse'}
                </p>
                <p className="text-xs text-gray-600 mt-1">Max 5 files · 10MB each</p>
              </div>

              {documents.length > 0 && (
                <div className="mt-3 space-y-2">
                  {documents.map((doc) => (
                    <div
                      key={doc.document_id}
                      className="flex items-center justify-between bg-gray-800 rounded-lg px-3 py-2"
                    >
                      <div className="flex items-center gap-2">
                        <FileText size={14} className="text-blue-400" />
                        <span className="text-sm text-gray-300">{doc.filename}</span>
                        <span className="text-xs text-gray-500">({doc.chunk_count} chunks)</span>
                      </div>
                      <button
                        type="button"
                        onClick={() => removeDocument(doc.document_id)}
                        className="text-gray-500 hover:text-red-400 transition-colors"
                      >
                        <X size={14} />
                      </button>
                    </div>
                  ))}
                </div>
              )}
              {uploadingFile && <p className="mt-2 text-xs text-gray-400">Uploading...</p>}
            </div>

            {/* Model Selection */}
            <div>
              <label className="flex items-center gap-3 cursor-pointer group">
                <div className="relative">
                  <input
                    type="checkbox"
                    checked={useProductionModel}
                    onChange={(e) => setUseProductionModel(e.target.checked)}
                    className="sr-only"
                  />
                  <div className={cn(
                    'w-10 h-5 rounded-full transition-colors',
                    useProductionModel ? 'bg-blue-500' : 'bg-gray-700'
                  )} />
                  <div className={cn(
                    'absolute top-0.5 left-0.5 w-4 h-4 bg-white rounded-full shadow transition-transform',
                    useProductionModel && 'translate-x-5'
                  )} />
                </div>
                <div>
                  <span className="text-sm text-gray-300 group-hover:text-white transition-colors">
                    <Zap size={13} className="inline mr-1 text-yellow-400" />
                    Use Production Model
                  </span>
                  <p className="text-xs text-gray-600">OpenAI GPT-4 — higher quality, slower</p>
                </div>
              </label>
            </div>
          </div>
        )}
      </div>

      {/* Launch Button */}
      <button
        type="submit"
        disabled={!topic.trim() || isLoading}
        className={cn(
          'w-full py-4 rounded-2xl font-bold text-base transition-all duration-200',
          topic.trim() && !isLoading
            ? 'bg-gradient-to-r from-blue-500 to-cyan-400 text-white hover:from-blue-600 hover:to-cyan-500 shadow-lg shadow-blue-500/20 hover:shadow-blue-500/40 hover:scale-[1.01]'
            : 'bg-gray-800 text-gray-600 cursor-not-allowed'
        )}
      >
        {isLoading ? (
          <span className="flex items-center justify-center gap-2">
            <span className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
            Assembling Expert Panel...
          </span>
        ) : (
          <span className="flex items-center justify-center gap-2">
            <Search size={18} />
            Launch Deep Research
          </span>
        )}
      </button>

      {!topic.trim() && (
        <p className="text-center text-xs text-gray-600">
          Enter a research question above to begin
        </p>
      )}
    </form>
  );
}

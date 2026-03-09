import { useState } from 'react';
import { ThumbsUp, ThumbsDown, Star, Send, CheckCircle } from 'lucide-react';
import { feedbackApi } from '../utils/api';

interface FeedbackWidgetProps {
  debateId: string;
  agentId?: string;
  agentName?: string;
  compact?: boolean;
}

export default function FeedbackWidget({
  debateId,
  agentId,
  agentName,
  compact = false,
}: FeedbackWidgetProps) {
  const [helpful, setHelpful] = useState<boolean | null>(null);
  const [rating, setRating] = useState<number>(0);
  const [hoverRating, setHoverRating] = useState<number>(0);
  const [comment, setComment] = useState('');
  const [submitted, setSubmitted] = useState(false);
  const [loading, setLoading] = useState(false);
  const [showComment, setShowComment] = useState(false);

  const handleSubmit = async () => {
    if (helpful === null && rating === 0) return;
    setLoading(true);
    try {
      await feedbackApi.submit(debateId, {
        agent_id: agentId,
        rating: rating || undefined,
        helpful: helpful ?? undefined,
        comment: comment.trim() || undefined,
        aspect: agentId ? 'agent_response' : 'overall_research',
      });
      setSubmitted(true);
    } catch (err) {
      console.error('Feedback submit failed:', err);
    } finally {
      setLoading(false);
    }
  };

  if (submitted) {
    return (
      <div className="flex items-center gap-2 text-green-400 text-xs py-2">
        <CheckCircle className="w-4 h-4" />
        <span>Thank you for your feedback!</span>
      </div>
    );
  }

  if (compact) {
    return (
      <div className="flex items-center gap-2">
        <span className="text-xs text-gray-500">Helpful?</span>
        <button
          onClick={() => { setHelpful(true); setTimeout(handleSubmit, 100); }}
          className={`p-1 rounded transition-colors ${helpful === true ? 'text-green-400' : 'text-gray-500 hover:text-green-400'}`}
        >
          <ThumbsUp className="w-3.5 h-3.5" />
        </button>
        <button
          onClick={() => { setHelpful(false); setTimeout(handleSubmit, 100); }}
          className={`p-1 rounded transition-colors ${helpful === false ? 'text-red-400' : 'text-gray-500 hover:text-red-400'}`}
        >
          <ThumbsDown className="w-3.5 h-3.5" />
        </button>
      </div>
    );
  }

  return (
    <div className="bg-gray-900/40 border border-gray-700/40 rounded-xl p-4">
      <h4 className="text-sm font-medium text-gray-300 mb-3">
        {agentName ? `Rate ${agentName}'s research` : 'Rate this research session'}
      </h4>

      {/* Star rating */}
      <div className="flex items-center gap-1 mb-3">
        {[1, 2, 3, 4, 5].map((star) => (
          <button
            key={star}
            onClick={() => setRating(star)}
            onMouseEnter={() => setHoverRating(star)}
            onMouseLeave={() => setHoverRating(0)}
            className="transition-transform hover:scale-110"
          >
            <Star
              className={`w-5 h-5 ${
                star <= (hoverRating || rating)
                  ? 'text-yellow-400 fill-yellow-400'
                  : 'text-gray-600'
              }`}
            />
          </button>
        ))}
        {rating > 0 && (
          <span className="text-xs text-gray-400 ml-2">
            {['', 'Poor', 'Fair', 'Good', 'Very Good', 'Excellent'][rating]}
          </span>
        )}
      </div>

      {/* Helpful thumbs */}
      <div className="flex items-center gap-3 mb-3">
        <span className="text-xs text-gray-400">Was this helpful?</span>
        <button
          onClick={() => setHelpful(true)}
          className={`flex items-center gap-1.5 text-xs px-2.5 py-1 rounded-lg border transition-colors ${
            helpful === true
              ? 'bg-green-500/20 text-green-400 border-green-500/30'
              : 'bg-gray-800 text-gray-400 border-gray-600 hover:border-green-500/50'
          }`}
        >
          <ThumbsUp className="w-3 h-3" />
          Yes
        </button>
        <button
          onClick={() => setHelpful(false)}
          className={`flex items-center gap-1.5 text-xs px-2.5 py-1 rounded-lg border transition-colors ${
            helpful === false
              ? 'bg-red-500/20 text-red-400 border-red-500/30'
              : 'bg-gray-800 text-gray-400 border-gray-600 hover:border-red-500/50'
          }`}
        >
          <ThumbsDown className="w-3 h-3" />
          No
        </button>
      </div>

      {/* Optional comment */}
      {!showComment ? (
        <button
          onClick={() => setShowComment(true)}
          className="text-xs text-gray-500 hover:text-gray-300 underline"
        >
          Add a comment (optional)
        </button>
      ) : (
        <textarea
          value={comment}
          onChange={(e) => setComment(e.target.value)}
          placeholder="What could be improved?"
          rows={2}
          className="w-full text-xs bg-gray-800 border border-gray-600 rounded-lg p-2 text-gray-300 placeholder-gray-500 resize-none focus:outline-none focus:border-purple-500/50 mb-2"
        />
      )}

      {/* Submit */}
      <button
        onClick={handleSubmit}
        disabled={loading || (helpful === null && rating === 0)}
        className="mt-3 flex items-center gap-2 px-4 py-1.5 bg-purple-600/20 hover:bg-purple-600/30 text-purple-300 text-xs border border-purple-500/30 rounded-lg transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
      >
        <Send className="w-3 h-3" />
        {loading ? 'Submitting...' : 'Submit Feedback'}
      </button>
    </div>
  );
}

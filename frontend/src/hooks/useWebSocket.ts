import { useEffect, useRef, useCallback, useState } from 'react';
import { useDebateStore } from '@/stores/debateStore';
import type { WebSocketEvent } from '@/types';

const WS_BASE = import.meta.env.VITE_WS_URL || 'ws://localhost:8000';

interface UseWebSocketOptions {
  debateId: string;
  onConnect?: () => void;
  onDisconnect?: () => void;
  onError?: (error: Event) => void;
  onMessage?: (event: any) => void;  // Gap 5/7/2: additional raw message handler
}

export function useWebSocket({ debateId, onConnect, onDisconnect, onError, onMessage }: UseWebSocketOptions) {
  const wsRef = useRef<WebSocket | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const reconnectTimeoutRef = useRef<ReturnType<typeof setTimeout>>();
  const reconnectAttemptsRef = useRef(0);
  const maxReconnectAttempts = 3;
  const mountedRef = useRef(true);

  // Store callbacks in refs to avoid dependency issues
  const onConnectRef = useRef(onConnect);
  const onDisconnectRef = useRef(onDisconnect);
  const onErrorRef = useRef(onError);
  const onMessageRef = useRef(onMessage);

  useEffect(() => {
    onConnectRef.current = onConnect;
    onDisconnectRef.current = onDisconnect;
    onErrorRef.current = onError;
    onMessageRef.current = onMessage;
  }, [onConnect, onDisconnect, onError, onMessage]);

  const {
    updateAgentStatus,
    updateDebateStatus,
    addThinking,
    addToolCall,
    updateToolResult,
    setRankings,
    setError,
  } = useDebateStore();

  // Store store functions in refs
  const storeRef = useRef({
    updateAgentStatus,
    updateDebateStatus,
    addThinking,
    addToolCall,
    updateToolResult,
    setRankings,
    setError,
  });

  useEffect(() => {
    storeRef.current = {
      updateAgentStatus,
      updateDebateStatus,
      addThinking,
      addToolCall,
      updateToolResult,
      setRankings,
      setError,
    };
  }, [updateAgentStatus, updateDebateStatus, addThinking, addToolCall, updateToolResult, setRankings, setError]);

  const handleMessage = useCallback((event: MessageEvent) => {
    try {
      const data: WebSocketEvent = JSON.parse(event.data);
      const store = storeRef.current;

      switch (data.type) {
        case 'agent_thinking':
          store.addThinking(
            data.data.agent_id as string,
            data.data.thought as string
          );
          break;

        case 'tool_call':
          store.addToolCall(data.data.agent_id as string, {
            tool_name: data.data.tool as string,
            input: data.data.input as Record<string, unknown>,
            timestamp: data.timestamp,
          });
          break;

        case 'tool_result':
          store.updateToolResult(
            data.data.agent_id as string,
            data.data.tool as string,
            data.data.result as string
          );
          break;

        case 'agent_status':
          store.updateAgentStatus(
            data.data.agent_id as string,
            data.data.status as 'idle' | 'researching' | 'thinking' | 'responding' | 'paused' | 'stopped'
          );
          break;

        case 'agent_response':
          // Response is handled via round completion
          break;

        case 'round_complete':
          // Round data will be fetched via API
          break;

        case 'debate_complete':
          store.setRankings(data.data.rankings as any[]);
          store.updateDebateStatus('completed');
          break;

        case 'error':
          store.setError(data.data.message as string);
          break;

        case 'ping':
          // Ignore ping messages from server
          break;

        // New event types forwarded to onMessage callback
        case 'stream_token':
        case 'agent_challenge':
        case 'consensus_report':
        case 'feedback_ack':
          break;

        default:
          console.log('Unknown event type:', data.type);
      }

      // Always forward ALL events to the optional onMessage callback
      onMessageRef.current?.(data);

    } catch (error) {
      console.error('Error parsing WebSocket message:', error);
    }
  }, []);

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = undefined;
    }

    if (wsRef.current) {
      // Remove handlers before closing to prevent onclose from firing
      wsRef.current.onclose = null;
      wsRef.current.onerror = null;
      wsRef.current.onmessage = null;
      wsRef.current.onopen = null;
      wsRef.current.close();
      wsRef.current = null;
    }

    setIsConnected(false);
  }, []);

  const connect = useCallback((targetDebateId: string) => {
    // Don't connect if no debate ID
    if (!targetDebateId) {
      return;
    }

    // Don't connect if already have an active connection
    if (wsRef.current &&
        (wsRef.current.readyState === WebSocket.OPEN ||
         wsRef.current.readyState === WebSocket.CONNECTING)) {
      return;
    }

    console.log(`Connecting to WebSocket for debate: ${targetDebateId}`);
    const ws = new WebSocket(`${WS_BASE}/ws/debate/${targetDebateId}`);

    ws.onopen = () => {
      if (!mountedRef.current) return;
      console.log('WebSocket connected successfully');
      reconnectAttemptsRef.current = 0;
      setIsConnected(true);
      onConnectRef.current?.();
    };

    ws.onclose = (event) => {
      if (!mountedRef.current) return;
      console.log(`WebSocket closed: code=${event.code}, reason=${event.reason}`);
      wsRef.current = null;
      setIsConnected(false);
      onDisconnectRef.current?.();

      // Only attempt reconnect if:
      // 1. Component is still mounted
      // 2. Not a clean close (1000) or going away (1001)
      // 3. Haven't exceeded max attempts
      // 4. No pending reconnect
      if (mountedRef.current &&
          event.code !== 1000 &&
          event.code !== 1001 &&
          reconnectAttemptsRef.current < maxReconnectAttempts &&
          !reconnectTimeoutRef.current) {
        reconnectAttemptsRef.current++;
        const delay = Math.min(5000 * reconnectAttemptsRef.current, 15000);
        console.log(`Scheduling reconnect attempt ${reconnectAttemptsRef.current} in ${delay}ms`);
        reconnectTimeoutRef.current = setTimeout(() => {
          reconnectTimeoutRef.current = undefined;
          if (mountedRef.current && targetDebateId) {
            connect(targetDebateId);
          }
        }, delay);
      }
    };

    ws.onerror = (error) => {
      if (!mountedRef.current) return;
      console.error('WebSocket error:', error);
      onErrorRef.current?.(error);
    };

    ws.onmessage = handleMessage;

    wsRef.current = ws;
  }, [handleMessage]);

  const send = useCallback((message: object) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(message));
    }
  }, []);

  // Commands
  const startRound = useCallback(() => {
    send({ type: 'start_round' });
  }, [send]);

  const pauseAgent = useCallback(
    (agentId: string) => {
      send({ type: 'pause_agent', agent_id: agentId });
    },
    [send]
  );

  const resumeAgent = useCallback(
    (agentId: string) => {
      send({ type: 'resume_agent', agent_id: agentId });
    },
    [send]
  );

  const stopAgent = useCallback(
    (agentId: string) => {
      send({ type: 'stop_agent', agent_id: agentId });
    },
    [send]
  );

  const endDebate = useCallback(() => {
    send({ type: 'end_debate' });
  }, [send]);

  // Main effect - only depends on debateId
  useEffect(() => {
    mountedRef.current = true;
    reconnectAttemptsRef.current = 0;

    if (debateId) {
      connect(debateId);
    }

    return () => {
      mountedRef.current = false;
      disconnect();
    };
  }, [debateId]); // Only re-run when debateId changes

  return {
    isConnected,
    connect: () => connect(debateId),
    disconnect,
    send,
    sendMessage: send,  // alias for App.tsx compatibility
    startRound,
    pauseAgent,
    resumeAgent,
    stopAgent,
    endDebate,
  };
}

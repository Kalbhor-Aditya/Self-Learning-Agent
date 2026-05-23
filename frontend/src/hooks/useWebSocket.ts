import { wsClient } from '../lib/websocket';
import { useAgentStore } from '../stores/agentStore';

// Event handling is in lib/wsEvents.ts (module-level, not React lifecycle).
// This hook only exposes sendMessage so components can send chat messages.
export function useWebSocket() {
  const setSuggestions = useAgentStore((s) => s.setSuggestions);

  const sendMessage = (content: string) => {
    const store = useAgentStore.getState();
    setSuggestions([]);
    store.clearMcpSuggestions();
    wsClient.send({
      type: 'chat',
      content,
      model: store.model,
      personality: store.personality,
      autonomy: store.autonomyLevel,
    });
  };

  return { sendMessage };
}

/**
 * Module-level WebSocket event handler — initialized ONCE at import time.
 * Never put this logic in a React hook/useEffect: React StrictMode double-mounts
 * components, which would create two listeners and duplicate every event.
 */
import { wsClient } from './websocket';
import { useAgentStore } from '../stores/agentStore';

// Keep connection status in sync
setInterval(() => {
  useAgentStore.getState().setConnected(wsClient.isConnected);
}, 2000);

wsClient.on((event) => {
  const store = useAgentStore.getState();

  switch (event.type) {
    case 'task_started':
      store.setRunning(true);
      store.setCurrentTaskId(event.task_id);
      break;

    case 'memory_loaded':
      store.setMemoryInfo({ shortTerm: event.short_term_count, longTerm: event.long_term_count });
      if (event.short_term_count > 0 || event.long_term_count > 0) {
        store.addThought(`Memory loaded: ${event.short_term_count} recent turns, ${event.long_term_count} long-term facts`);
      }
      break;

    case 'plan':
      break;

    case 'thought':
      store.addThought(event.content);
      break;

    case 'step_result':
      store.addExecutedStep({
        step_index: event.step_index,
        description: event.description,
        skill: event.skill,
        mcp_tool: event.mcp_tool,
        success: event.success,
        result: event.result,
      });
      break;

    case 'token':
      store.appendStream(event.content);
      break;

    case 'task_done': {
      const tid = useAgentStore.getState().currentTaskId ?? undefined;
      store.finalizeStream(tid ?? undefined);
      store.setRunning(false);
      break;
    }

    case 'error':
      store.appendStream(`\n\n**Error:** ${event.content}`);
      store.finalizeStream(undefined);
      store.setRunning(false);
      break;

    case 'model_suggestion':
      store.setModelSuggestion({ model: event.model, reason: event.reason });
      break;

    case 'skill_proposal':
      store.addSkillProposal(event.skill);
      break;

    case 'suggestions':
      store.setSuggestions(event.items);
      break;

    case 'mcp_suggestion':
      store.addMcpSuggestion({
        server_name: event.server_name,
        display_name: event.display_name,
        tool: event.tool,
      });
      break;

    case 'pong':
      store.setConnected(true);
      break;
  }
});
